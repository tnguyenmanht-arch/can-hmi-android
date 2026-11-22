package vn.edu.hust.canhmi

import java.io.BufferedWriter
import java.io.File
import java.io.IOException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

// ===== Ghi log hiệu năng đường truyền (tiêu chí Q9) =====
// App chỉ GHI SỐ LIỆU THÔ ra file CSV; tính toán (mất gói, dao động trễ, p95…) làm sau trên laptop
// bằng simulator/analyze_perf.py. Lấy file về máy tính:
//   adb pull /sdcard/Android/data/vn.edu.hust.canhmi/files/perf/

// Bật/tắt ghi log. Tắt khi không đo để đỡ ghi file (khoảng 1–2 kB/s khi bật)
const val PERF_LOG_ENABLED = true

// Cứ 50 dòng thì đẩy xuống file một lần (khoảng 2,5 s ở 20 gói/s)
private const val FLUSH_EVERY_LINES = 50

// Dòng tiêu đề của file CSV. Mỗi dòng sau là một sự kiện:
//   PKT       : nhận một gói từ gateway        (seq, t_gw_ms, bytes)
//   LINK_UP   : có lại kết nối / LINK_DOWN: mất kết nối (theo SignalTable, ngưỡng 500 ms)
//   LOCK_SENT : gửi lệnh khoá                  (cmd_seq)
//   LOCK_END  : lệnh khoá kết thúc             (cmd_seq, result, dt_ms = từ lúc bấm tới lúc kết thúc)
// t_mono_ms = đồng hồ đơn điệu của điện thoại (đo khoảng thời gian)
// t_wall_ms = giờ hệ thống của điện thoại (chỉ để so với t_gw_ms khi đo trễ một chiều)
const val PERF_CSV_HEADER = "kind,t_mono_ms,t_wall_ms,seq,t_gw_ms,bytes,cmd_seq,result,dt_ms"

// Phần THUẦN: dựng từng dòng CSV — không đụng file, không đụng Android → unit test được
object PerfCsv {

    // Tìm nhanh "seq":123 và "t_gw_ms":456 trong chuỗi, không cần mở cả JSON lần nữa
    private val seqRegex = Regex("\"seq\"\\s*:\\s*(-?\\d+)")
    private val gwRegex = Regex("\"t_gw_ms\"\\s*:\\s*(-?\\d+)")
    private val cmdSeqRegex = Regex("\"cmd_seq\"\\s*:\\s*(-?\\d+)")

    // Một gói nhận từ gateway
    fun packet(text: String, monoMs: Long, wallMs: Long): String = row(
        kind = "PKT", mono = monoMs, wall = wallMs,
        seq = find(seqRegex, text),
        tGw = find(gwRegex, text),
        bytes = text.toByteArray(Charsets.UTF_8).size
    )

    // Kết nối đổi trạng thái (true = có lại, false = mất)
    fun link(up: Boolean, monoMs: Long, wallMs: Long): String =
        row(kind = if (up) "LINK_UP" else "LINK_DOWN", mono = monoMs, wall = wallMs)

    // Vừa gửi một lệnh khoá; cmd_seq lấy từ chính gói lệnh
    fun lockSent(packet: String, monoMs: Long, wallMs: Long): String =
        row(kind = "LOCK_SENT", mono = monoMs, wall = wallMs, cmdSeq = find(cmdSeqRegex, packet))

    // Một lệnh khoá kết thúc (thành công, bị từ chối, không phản hồi…)
    fun lockEnd(o: LockOutcome, wallMs: Long): String = row(
        kind = "LOCK_END", mono = o.endAtMs, wall = wallMs,
        cmdSeq = o.cmdSeq, result = o.end.name, dt = o.endAtMs - o.sentAtMs
    )

    // Lấy số đầu tiên khớp mẫu; không có thì null (ô CSV để trống)
    private fun find(regex: Regex, text: String): Long? =
        regex.find(text)?.groupValues?.get(1)?.toLongOrNull()

    // Ghép các cột theo đúng thứ tự tiêu đề; cột không có giá trị để trống
    private fun row(
        kind: String, mono: Long, wall: Long,
        seq: Long? = null, tGw: Long? = null, bytes: Int? = null,
        cmdSeq: Long? = null, result: String? = null, dt: Long? = null
    ): String = listOf(kind, mono, wall, seq, tGw, bytes, cmdSeq, result, dt)
        .joinToString(",") { it?.toString() ?: "" }
}

// Phần GHI FILE: một hàng đợi + một luồng riêng ghi xuống bộ nhớ (giống task ghi flash có hàng đợi),
// để việc ghi file không bao giờ làm chậm luồng chính vẽ màn hình.
class PerfLog private constructor(
    private val writer: BufferedWriter?,   // null = không ghi (tắt hoặc mở file lỗi)
    val file: File?                        // đường dẫn file đang ghi, để in ra Logcat
) {
    private val io: ExecutorService? = if (writer != null) Executors.newSingleThreadExecutor() else null
    private var pendingLines = 0           // chỉ luồng io đụng tới biến này

    // Đưa một dòng vào hàng đợi; luồng io sẽ ghi
    fun write(line: String) {
        val w = writer ?: return
        io?.execute {
            try {
                w.write(line)
                w.newLine()
                if (++pendingLines >= FLUSH_EVERY_LINES) {
                    w.flush()
                    pendingLines = 0
                }
            } catch (e: IOException) {
                // Hết bộ nhớ / file bị xoá: bỏ dòng này, không làm sập app
            }
        }
    }

    // Gọi khi ViewModel bị huỷ: ghi nốt phần còn trong bộ đệm rồi đóng file
    fun close() {
        val w = writer ?: return
        io?.execute {
            try {
                w.flush()
                w.close()
            } catch (e: IOException) {
            }
        }
        io?.shutdown()
    }

    companion object {
        // Mở file mới perf/perf_yyyyMMdd_HHmmss.csv trong thư mục dir; lỗi hoặc đang tắt thì trả bản "không ghi"
        fun open(dir: File?, wallMs: Long = System.currentTimeMillis()): PerfLog {
            if (!PERF_LOG_ENABLED || dir == null) return PerfLog(null, null)
            return try {
                val folder = File(dir, "perf").apply { mkdirs() }
                val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date(wallMs))
                val file = File(folder, "perf_$stamp.csv")
                val writer = file.bufferedWriter(Charsets.UTF_8)
                writer.write(PERF_CSV_HEADER)
                writer.newLine()
                PerfLog(writer, file)
            } catch (e: IOException) {
                PerfLog(null, null)
            }
        }
    }
}

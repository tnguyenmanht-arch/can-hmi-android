package vn.edu.hust.canhmi

import kotlin.math.roundToInt

// ===== Dải cảnh báo (A5, F6) =====
// Hai phần, cùng kiểu với DashMapper / LockController:
//   warningsOf(...)  — HÀM THUẦN: trạng thái xe → những cảnh báo đang bật (không nhớ gì)
//   WarningRotator   — MÁY TRẠNG THÁI: chọn MỘT cảnh báo để hiện theo 4 quy tắc, luân phiên 3 s
// Thời gian luôn được truyền vào (nowMs), không tự đọc đồng hồ → unit test không phải chờ thật.
//
// 4 quy tắc (nguồn: docs/dacn-co-so-thong-so.md, mục "Quy tắc xếp ưu tiên cảnh báo"):
//   QT1  Đỏ luôn thắng vàng; cùng mức thì cái mới nhất đứng đầu hàng chờ   (ESoP §4.3.3.4)
//   QT2  Đỏ mới ngắt ngay thông điệp đang hiện                           (ESoP §4.3.3.4; R121 §5.5.1.4)
//   QT3  Nhiều vàng thì luân phiên mỗi cái 3 s, kèm số đếm "1/2"          (R121 §5.5.1.2.1; 3 s suy ra từ NHTSA)
//   QT4  Hết điều kiện thì rời dải ngay, không chờ hết lượt              (R121 §5.3.5)
// Vàng mới KHÔNG ngắt vàng đang hiện (chỉ đỏ được ngắt) — nó vào lượt kế tiếp.

// Thời gian mỗi cảnh báo vàng được hiện trước khi sang cái kế (QT3)
const val ROTATE_MS = 3000L

// Mức cảnh báo. Theo quyết định A5 ngày 22/11: chỉ "cửa mở khi xe chạy" là đỏ;
// "mất kết nối gateway" là vàng vì mất app không làm xe kém an toàn (buzzer ECU1 vẫn chạy).
enum class WarnLevel { RED, AMBER }

// Một cảnh báo đang bật. id cố định (vd. "door", "ecu:ECU3_Body") để máy trạng thái nhận ra
// "vẫn là cái cũ" giữa hai lần cập nhật, kể cả khi chữ đổi (thêm một cửa mở).
data class Warning(val id: String, val level: WarnLevel, val text: String)

// Những gì dải cảnh báo vẽ
data class StripUi(
    val text: String? = null,        // null = không có cảnh báo
    val level: WarnLevel? = null,
    val counter: String? = null      // "1/2" khi luân phiên vàng; "+2" khi đỏ đang che vàng; null = không cần
)

// Tên cửa và tên ECU để ghép chữ trên dải
private val DOOR_NAMES = listOf(
    "DoorFL" to "trước trái", "DoorFR" to "trước phải", "DoorRL" to "sau trái", "DoorRR" to "sau phải"
)
private val ECU_NAMES = mapOf(
    "ECU1_VCU" to "ECU1 (VCU)", "ECU2_Pedal" to "ECU2 (bàn đạp)", "ECU3_Body" to "ECU3 (thân xe)"
)

// ---------- Phần 1: trạng thái xe → những cảnh báo đang bật ----------
fun warningsOf(v: VehicleState, lockUi: LockUi): List<Warning> {
    val list = mutableListOf<Warning>()

    if (!v.connected) {
        // Mất kết nối: mọi tín hiệu đã thành "không có dữ liệu", nên các cảnh báo dựa trên tín hiệu
        // cũng không còn tin được → chỉ báo mất kết nối
        list += Warning("link", WarnLevel.AMBER, "Mất kết nối gateway — không có dữ liệu")
    } else {
        // Cửa mở khi xe chạy: lấy ĐÚNG mức ECU1 quyết định (F6), app không tự tính từ cửa + tốc độ.
        // Reminder (xe đứng) chỉ hiện ở đèn báo + hình xe; Unknown / SNA / null → không hiện đỏ.
        if (v.text("DoorWarnLevel") == "Warning") {
            val open = DOOR_NAMES.filter { v.number(it.first) == 1.0 }.map { it.second }
            // Cả 4 cửa: không kể tên từng cửa, vì dài quá một dòng của dải (chữ 25 sp)
            val text = when (open.size) {
                0 -> "Cửa đang mở khi xe chạy"
                DOOR_NAMES.size -> "Cả 4 cửa đang mở"
                else -> "Cửa ${open.joinToString(", ")} đang mở"
            }
            list += Warning("door", WarnLevel.RED, text)
        }
        // Pin yếu (F4): kèm % pin nếu có
        if (v.number("LowBattWarn") == 1.0) {
            val soc = v.number("Soc_pct")?.roundToInt()
            list += Warning("battery", WarnLevel.AMBER, if (soc != null) "Pin yếu — $soc %" else "Pin yếu")
        }
        // Mất một ECU (gateway báo "timeout"): mỗi ECU một cảnh báo, sắp theo tên cho thứ tự ổn định
        for ((name, status) in v.ecu.toSortedMap()) {
            if (status == "timeout") {
                list += Warning("ecu:$name", WarnLevel.AMBER, "Mất tín hiệu ${ECU_NAMES[name] ?: name}")
            }
        }
    }

    // Khoá cửa lỗi (QĐ 3: hiện cả dưới nút khoá lẫn trên dải). LockController chỉ đặt message khi có lỗi
    // và tự xoá sau 3 s, nên cảnh báo này cũng tự rời dải (QT4).
    lockUi.message?.let { list += Warning("lock", WarnLevel.AMBER, it) }

    return list
}

// ---------- Phần 2: chọn MỘT cảnh báo để hiện ----------
// Gọi mỗi khi trạng thái đổi và mỗi 50 ms (tick của HmiViewModel).
class WarningRotator(private val rotateMs: Long = ROTATE_MS) {

    private val order = mutableListOf<String>()   // hàng luân phiên các cảnh báo VÀNG (theo id)
    private var shownId: String? = null           // vàng đang hiện (hoặc đang bị đỏ che tạm)
    private var shownSinceMs = 0L                 // lúc vàng đó bắt đầu hiện
    private var redShowing = false                // lần trước có đang hiện đỏ không

    fun onUpdate(active: List<Warning>, nowMs: Long): StripUi {
        val ambers = active.filter { it.level == WarnLevel.AMBER }
        val amberById = ambers.associateBy { it.id }

        // (1) Vàng mới xuất hiện → chèn ngay SAU cái đang hiện = lượt kế tiếp (QT1 "mới nhất trước",
        //     nhưng không ngắt cái đang hiện)
        var insertAt = order.indexOf(shownId) + 1          // shownId null / không có → 0 = đầu hàng
        for (w in ambers) {
            if (w.id !in order) order.add(insertAt++, w.id)
        }

        // (2) Vàng đã tắt → bỏ khỏi hàng. Nếu chính cái đang hiện tắt → sang cái kế NGAY (QT4)
        if (shownId != null && shownId !in amberById) {
            shownId = nextActive(shownId!!, amberById.keys)
            shownSinceMs = nowMs
        }
        order.retainAll(amberById.keys)

        // (3) Có đỏ → hiện đỏ ngay, che mọi vàng (QT1, QT2). Hàng vàng đứng yên, không đếm giờ.
        val red = active.firstOrNull { it.level == WarnLevel.RED }
        if (red != null) {
            redShowing = true
            return StripUi(red.text, WarnLevel.RED, if (ambers.isNotEmpty()) "+${ambers.size}" else null)
        }
        // Đỏ vừa tắt → hiện lại vàng đang bị che, đếm lại 3 s từ đầu (vì có thể người lái chưa kịp đọc)
        if (redShowing) {
            redShowing = false
            shownSinceMs = nowMs
        }

        // (4) Không có vàng → dải trống
        if (order.isEmpty()) {
            shownId = null
            return StripUi()
        }

        // (5) Chưa hiện gì (dải vừa trống) → hiện cái đầu hàng
        if (shownId == null) {
            shownId = order.first()
            shownSinceMs = nowMs
        }

        // (6) Đủ 3 s và còn cái khác → sang cái kế (QT3). Chỉ một vàng thì giữ nguyên.
        if (order.size > 1 && nowMs - shownSinceMs >= rotateMs) {
            shownId = order[(order.indexOf(shownId) + 1) % order.size]
            shownSinceMs = nowMs
        }

        val w = amberById.getValue(shownId!!)
        val counter = if (order.size > 1) "${order.indexOf(shownId) + 1}/${order.size}" else null
        return StripUi(w.text, WarnLevel.AMBER, counter)
    }

    // Cái kế sau `id` trong hàng (vòng tròn) mà vẫn còn bật; không còn cái nào → null
    private fun nextActive(id: String, stillOn: Set<String>): String? {
        val start = order.indexOf(id)
        for (k in 1..order.size) {
            val candidate = order[(start + k) % order.size]
            if (candidate in stillOn) return candidate
        }
        return null
    }
}

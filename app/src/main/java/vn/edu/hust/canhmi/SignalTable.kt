package vn.edu.hust.canhmi

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.doubleOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.longOrNull

// Phiên bản giao thức app hiểu được (spec gói tin, mục 3.1)
private const val PROTOCOL_VERSION = 1L

// Ảnh trạng thái xe mà các tầng trên đọc. Không sửa tại chỗ: mỗi lần đổi tạo một bản mới.
data class VehicleState(
    val connected: Boolean = false,               // còn nhận gói trong LINK_TIMEOUT_MS không
    val signals: Map<String, Any?> = emptyMap(),  // tên tín hiệu → Double (số) / String (tên) / null
    val ecu: Map<String, String> = emptyMap(),    // tên ECU → "ok" / "timeout"
    val lastSeq: Long = 0,                        // seq của gói gần nhất
    val lostPackets: Int = 0,                     // số lần seq nhảy cóc (thống kê, spec 3.4)
    val badPackets: Int = 0                       // số gói hỏng / sai version (thống kê)
) {
    // Đọc tín hiệu số. Trả null ("—") khi: mất kết nối, gateway gửi null, ECU gửi "SNA", hoặc không phải số
    fun number(name: String): Double? =
        if (!connected) null else signals[name] as? Double

    // Đọc tín hiệu dạng tên ("D", "Locked", "Warning"…). "SNA" cũng coi là không có dữ liệu
    fun text(name: String): String? =
        if (!connected) null else (signals[name] as? String)?.takeIf { it != "SNA" }
}

// Bảng tín hiệu — phần LOGIC THUẦN của Repository (giống tầng COM):
//   onPacket ≈ Com_RxIndication   : có gói mới → tách tín hiệu theo tên, ghi thời điểm nhận
//   onTick   ≈ Com_MainFunctionRx : gọi định kỳ → kiểm timeout (deadline monitoring)
// Không dùng coroutine, không đọc đồng hồ thật (thời gian truyền vào) → unit test được trên máy tính.
class SignalTable(private val timeoutMs: Long = LINK_TIMEOUT_MS) {

    var state = VehicleState()
        private set

    private var lastRxMs: Long? = null   // thời điểm nhận gói hợp lệ gần nhất (ms, đồng hồ đơn điệu)

    // Có một gói chữ từ Transport
    fun onPacket(text: String, nowMs: Long) {
        val obj = parseObject(text)
        val version = (obj?.get("version") as? JsonPrimitive)?.longOrNull
        if (obj == null || version != PROTOCOL_VERSION) {
            state = state.copy(badPackets = state.badPackets + 1)   // bỏ gói, chỉ đếm
            return
        }

        // seq: nhảy cóc → đếm mất gói; nhỏ hơn hoặc bằng → gateway khởi động lại, không tính mất (spec 3.4)
        val seq = (obj["seq"] as? JsonPrimitive)?.longOrNull ?: 0L
        val lost = if (state.lastSeq > 0 && seq > state.lastSeq + 1) state.lostPackets + 1 else state.lostPackets

        lastRxMs = nowMs
        state = state.copy(
            connected = true,signals = readSignals(obj["signals"] as? JsonObject),
            ecu = readEcu(obj["ecu"] as? JsonObject),
            lastSeq = seq,
            lostPackets = lost
        )
    }

    // Gọi định kỳ: quá timeoutMs không có gói hợp lệ → mất kết nối (spec mục 9)
    fun onTick(nowMs: Long) {
        val last = lastRxMs ?: return                 // chưa từng nhận gói: vẫn "chưa kết nối"
        if (state.connected && nowMs - last > timeoutMs) {
            state = state.copy(connected = false)
        }
    }

    // Chuỗi → object JSON; chuỗi hỏng hoặc không phải object thì trả null
    private fun parseObject(text: String): JsonObject? =
        try {
            Json.parseToJsonElement(text).jsonObject
        } catch (e: IllegalArgumentException) {
            null
        }

    // "signals": số → Double, chuỗi → String, null → null (spec mục 5)
    private fun readSignals(obj: JsonObject?): Map<String, Any?> =
        obj?.mapValues { (_, v) ->
            when {
                v is JsonNull -> null
                v is JsonPrimitive && v.isString -> v.content
                v is JsonPrimitive -> v.doubleOrNull
                else -> null
            }
        } ?: emptyMap()

    // "ecu": tên ECU → "ok" / "timeout"
    private fun readEcu(obj: JsonObject?): Map<String, String> =
        obj?.mapValues { (_, v) -> v.jsonPrimitive.content } ?: emptyMap()
}

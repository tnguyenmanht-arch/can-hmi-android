package vn.edu.hust.canhmi

import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

// Thời gian chờ ECU3 xác nhận lệnh khoá; quá thì báo "Khoá không phản hồi" (spec mục 8, Q8b)
private const val LOCK_RESPONSE_TIMEOUT_MS = 1000L
// Thông báo kết quả hiện bao lâu rồi tự tắt
private const val MESSAGE_SHOW_MS = 3000L
// LockCmdCounter 4 bit: đếm 0–14, 15 = SNA, nên bộ đếm gửi xuống bus = cmd_seq % 15 (spec 7.2)
private const val COUNTER_MODULO = 15L
// Phiên bản giao thức của gói lệnh (spec 7.1)
private const val LOCK_CMD_VERSION = 1

// Những gì UI cần biết về lệnh khoá
data class LockUi(
    val pending: Boolean = false,   // đang chờ ECU3 xác nhận → hiện "Đang xử lý…"
    val message: String? = null     // thông báo kết quả; null = không có gì để báo
)

// Logic lệnh khoá cửa — phần LOGIC THUẦN, giống SignalTable:
//   onPress  : người lái bấm → tạo gói lệnh, bắt đầu chờ
//   onUpdate : có trạng thái xe mới hoặc tới nhịp 50 ms → kiểm echo / hết giờ
// App chỉ GỬI YÊU CẦU; ECU3 quyết định. Biểu tượng khoá trên UI luôn vẽ theo LockState, không theo file này.
// Không đọc đồng hồ thật (thời gian truyền vào) → unit test được trên máy tính.
class LockController(
    private val timeoutMs: Long = LOCK_RESPONSE_TIMEOUT_MS,
    private val messageMs: Long = MESSAGE_SHOW_MS
) {
    var ui = LockUi()
        private set

    private var cmdSeq = 0L                 // số thứ tự lệnh, tăng mỗi lần bấm
    private var waitCounter: Long? = null   // bộ đếm đang chờ ECU3 trả lại; null = không chờ lệnh nào
    private var sentAtMs = 0L               // lúc gửi lệnh đang chờ
    private var messageAtMs = 0L            // lúc bắt đầu hiện thông báo

    // Người lái bấm nút. wantLocked = true: muốn khoá; false: muốn mở khoá.
    // Trả về gói JSON cần gửi, hoặc null nếu không gửi (mất kết nối gateway).
    fun onPress(wantLocked: Boolean, vehicle: VehicleState, nowMs: Long): String? {
        if (!vehicle.connected) return null

        // Bộ đếm mới không được trùng số ECU3 đang báo, vì:
        //  - trùng thì app tưởng echo cũ là kết quả của lệnh mới;
        //  - ECU3 bỏ qua lệnh có bộ đếm trùng lần trước (coi là cùng một lần bấm).
        val echo = vehicle.number("LockCmdCounterEcho")?.toLong()
        var next = cmdSeq + 1
        if (echo != null && next % COUNTER_MODULO == echo) next++

        cmdSeq = next
        waitCounter = next % COUNTER_MODULO     // bấm tiếp khi đang chờ → chỉ chờ lệnh mới nhất (spec 8.5)
        sentAtMs = nowMs
        ui = LockUi(pending = true)             // phản hồi tại chỗ ngay lúc bấm (Q8a ≤ 100 ms)

        // Gói lệnh đúng spec 7.1: {"version":1,"cmd":"LockCommand","value":"lock","cmd_seq":n}
        return buildJsonObject {
            put("version", LOCK_CMD_VERSION)
            put("cmd", "LockCommand")
            put("value", if (wantLocked) "lock" else "unlock")
            put("cmd_seq", next)
        }.toString()
    }

    // Transport không gửi được (chưa có kết nối WebSocket)
    fun onSendFailed(nowMs: Long) = finish("Không gửi được lệnh: chưa kết nối gateway", nowMs)

    // Gọi mỗi khi có trạng thái xe mới và mỗi 50 ms
    fun onUpdate(vehicle: VehicleState, nowMs: Long) {
        val counter = waitCounter
        if (counter == null) {
            // Không chờ lệnh nào: chỉ việc tắt thông báo cũ khi hết giờ hiện
            if (ui.message != null && nowMs - messageAtMs > messageMs) ui = LockUi()
            return
        }
        // Mất kết nối khi đang chờ → huỷ lệnh (spec mục 9)
        if (!vehicle.connected) {
            finish("Khoá không phản hồi", nowMs)
            return
        }
        // ECU3 trả đúng bộ đếm của lệnh này → đọc kết quả của CHÍNH lệnh này
        if (vehicle.number("LockCmdCounterEcho")?.toLong() == counter) {
            // Done và AlreadyInState: không báo gì, biểu tượng tự theo LockState (spec QĐ 3)
            val msg = if (vehicle.text("LockCmdResult") == "Rejected") "Không mở được khi xe đang chạy" else null
            finish(msg, nowMs)
            return
        }
        // Quá 1,0 s chưa có echo khớp
        if (nowMs - sentAtMs > timeoutMs) finish("Khoá không phản hồi", nowMs)
    }

    // Kết thúc lệnh đang chờ, hiện thông báo (nếu có)
    private fun finish(message: String?, nowMs: Long) {
        waitCounter = null
        messageAtMs = nowMs
        ui = LockUi(pending = false, message = message)
    }
}

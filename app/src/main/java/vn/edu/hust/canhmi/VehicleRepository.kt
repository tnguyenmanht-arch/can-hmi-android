package vn.edu.hust.canhmi

import android.os.SystemClock
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

// Chu kỳ kiểm timeout (ms) — giống chu kỳ gọi Com_MainFunctionRx
private const val MONITOR_PERIOD_MS = 50L

// Tầng Repository: nghe Transport, cập nhật bảng tín hiệu, đưa VehicleState lên các tầng trên.
// Phần logic nằm trong SignalTable (test được); file này chỉ nối "nguồn gói" và "nhịp thời gian" vào bảng.
class VehicleRepository(
    private val transport: WsTransport,   // tự giữ danh sách địa chỉ gateway và tự chọn mạng
    // Gọi với mỗi gói thô + thời điểm nhận (ms); null = không ghi log. Repository không tự ghi file.
    private val onRawPacket: ((text: String, nowMs: Long) -> Unit)? = null
) {
    private val table = SignalTable()

    private val _state = MutableStateFlow(VehicleState())
    val state: StateFlow<VehicleState> = _state.asStateFlow()   // tầng trên chỉ đọc

    // Bắt đầu chạy trong phạm vi (scope) của người gọi — thường là viewModelScope,
    // nên ViewModel bị huỷ thì cả hai vòng dưới tự dừng.
    // Hai vòng cùng chạy trên luồng chính nên không tranh nhau ghi vào bảng.
    fun start(scope: CoroutineScope) {
        // Vòng 1: mỗi gói đến → ghi vào bảng (giống Com_RxIndication)
        scope.launch {
            transport.messages().collect { text ->
                val now = nowMs()
                table.onPacket(text, now)
                onRawPacket?.invoke(text, now)   // cho log hiệu năng (Q9): cùng mốc thời gian với bảng
                _state.value = table.state
            }
        }
        // Vòng 2: mỗi 50 ms kiểm timeout (giống Com_MainFunctionRx)
        scope.launch {
            while (isActive) {
                delay(MONITOR_PERIOD_MS)
                table.onTick(nowMs())
                _state.value = table.state
            }
        }
    }

    // Gửi một gói chữ xuống gateway (lệnh khoá). false = chưa có kết nối, không gửi được
    fun send(text: String): Boolean = transport.send(text)

    // Đồng hồ đơn điệu (không nhảy khi đổi giờ hệ thống) — dùng để đo khoảng thời gian
    private fun nowMs(): Long = SystemClock.elapsedRealtime()
}

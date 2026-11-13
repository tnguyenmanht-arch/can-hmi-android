package vn.edu.hust.canhmi

import android.os.SystemClock
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

// ===== Mô hình tốc độ của A1 (không còn dùng trên màn hình) =====
// Giữ lại vì là phần Thắng tự viết ở A1 và có 6 unit test (SpeedModelTest) làm bằng chứng.
private const val MAX_SPEED = 120f       // tốc độ tối đa (km/h)
private const val ACCEL_PER_TICK = 0.5f  // đạp ga: +0,5 km/h mỗi 50 ms = +10 km/h mỗi giây
private const val COAST_PER_TICK = 0.1f  // thả trôi: -0,1 km/h mỗi 50 ms = -2 km/h mỗi giây
private const val BRAKE_PER_TICK = 1.5f  // phanh: -1,5 km/h mỗi 50 ms = -30 km/h mỗi giây

// Hàm thuần: tính tốc độ sau 1 tick (50 ms) — chỉ phụ thuộc tham số vào, test được trên máy tính
fun nextSpeed(current: Float, throttle: Boolean, braking: Boolean): Float {
    // Phanh ưu tiên nhất, rồi đến ga, còn lại là thả trôi
    val delta = when {
        braking  -> -BRAKE_PER_TICK
        throttle -> ACCEL_PER_TICK
        else     -> -COAST_PER_TICK
    }
    // Kẹp kết quả trong khoảng [0, MAX_SPEED]
    return (current + delta).coerceIn(0f, MAX_SPEED)
}

// Chu kỳ kiểm lệnh khoá đang chờ (hết giờ 1,0 s)
private const val LOCK_CHECK_PERIOD_MS = 50L

// ===== ViewModel của màn hình HMI =====
// Chiều lên: gateway → WsTransport → VehicleRepository → đây → UI.
// Chiều xuống (từ A5-sớm): nút trên UI → requestLock → LockController → Repository → Transport → gateway.
// Sống qua các lần Activity bị tạo lại, nên kết nối không bị mở lại khi xoay màn hình / đổi cỡ chữ.
class HmiViewModel : ViewModel() {

    // Repository: nghe gateway, giữ bảng tín hiệu, theo dõi timeout, gửi lệnh
    private val repository = VehicleRepository(WsTransport())

    // Ảnh trạng thái xe cho UI đọc (state xuống)
    val vehicle: StateFlow<VehicleState> = repository.state

    // Logic lệnh khoá (thuần, có unit test) và trạng thái nút cho UI đọc
    private val lock = LockController()
    private val _lockUi = MutableStateFlow(LockUi())
    val lockUi: StateFlow<LockUi> = _lockUi.asStateFlow()

    init {
        // Chạy trong viewModelScope: ViewModel bị huỷ thì mọi vòng dưới đây tự dừng
        repository.start(viewModelScope)

        // Vòng 1: có trạng thái xe mới (vd. ECU3 vừa trả echo) → kiểm ngay lệnh đang chờ
        viewModelScope.launch {
            repository.state.collect { updateLock(it) }
        }
        // Vòng 2: mỗi 50 ms kiểm hết giờ 1,0 s — cần vòng riêng vì không có gói mới thì vòng 1 không chạy
        viewModelScope.launch {
            while (isActive) {
                delay(LOCK_CHECK_PERIOD_MS)
                updateLock(repository.state.value)
            }
        }
    }

    // UI gọi khi người lái bấm nút. wantLocked = true: muốn khoá; false: muốn mở khoá
    fun requestLock(wantLocked: Boolean) {
        val now = nowMs()
        val packet = lock.onPress(wantLocked, repository.state.value, now) ?: return   // mất kết nối: không gửi
        if (!repository.send(packet)) lock.onSendFailed(now)
        _lockUi.value = lock.ui
    }

    // Đưa trạng thái xe mới cho LockController rồi cập nhật trạng thái nút cho UI
    private fun updateLock(v: VehicleState) {
        lock.onUpdate(v, nowMs())
        _lockUi.value = lock.ui
    }

    // Đồng hồ đơn điệu, cùng loại với Repository
    private fun nowMs(): Long = SystemClock.elapsedRealtime()
}

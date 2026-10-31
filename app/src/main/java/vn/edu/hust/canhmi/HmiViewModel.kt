package vn.edu.hust.canhmi

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.isActive
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

// ===== Hằng cấu hình mô phỏng (giống #define trong C) =====
private const val TICK_MS = 50L          // chu kỳ mô phỏng 50 ms
private const val MAX_SPEED = 120f       // tốc độ tối đa (km/h)
private const val ACCEL_PER_TICK = 0.5f  // đạp ga: +0,5 km/h mỗi 50 ms = +10 km/h mỗi giây
private const val COAST_PER_TICK = 0.1f  // thả trôi: -0,1 km/h mỗi 50 ms = -2 km/h mỗi giây
private const val BRAKE_PER_TICK = 1.5f  // phanh: -1,5 km/h mỗi 50 ms = -30 km/h mỗi giây

// Hàm thuần: tính tốc độ sau 1 tick (50 ms)
// Chỉ phụ thuộc tham số vào (và các hằng), không chờ thời gian, không ghi biến ngoài → test được trên máy tính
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
// ViewModel: giữ state + chạy vòng mô phỏng xe, sống qua các lần Activity bị tạo lại
class HmiViewModel : ViewModel() {

    // Tốc độ (km/h): _speed chỉ ViewModel ghi; speed cho bên ngoài chỉ đọc
    private val _speed = MutableStateFlow(0f)          // giá trị đầu: 0 km/h, kiểu Float
    val speed: StateFlow<Float> = _speed.asStateFlow()          // bản chỉ-đọc của _speed

    // Trạng thái bàn đạp do người dùng bấm — chỉ dùng bên trong ViewModel
    private var throttle = false   // đang đạp ga?
    private var braking = false    // đang phanh?

    init {
        // Khởi chạy vòng mô phỏng; tự dừng khi ViewModel bị huỷ
        viewModelScope.launch {
            while (isActive) {
                delay(TICK_MS)
                _speed.value = nextSpeed(_speed.value, throttle, braking)
            }
        }
    }
    // ===== Sự kiện từ UI: nhấn giữ = true, thả tay = false =====
    // Ga: nhấn giữ thì đạp ga; đạp ga thì nhả phanh
    fun setThrottle(pressed: Boolean) {
        throttle = pressed
        if (pressed) braking = false
    }

    // Phanh: nhấn giữ thì phanh; phanh thì nhả ga
    fun setBrake(pressed: Boolean) {
        braking = pressed
        if (pressed) throttle = false
    }
}
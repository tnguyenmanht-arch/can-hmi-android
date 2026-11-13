package vn.edu.hust.canhmi

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.StateFlow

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

// ===== ViewModel của màn hình HMI (từ A3) =====
// Lấy dữ liệu thật: gateway (giả lập hoặc Jetson) → WsTransport → VehicleRepository → đây → UI.
// Sống qua các lần Activity bị tạo lại, nên kết nối không bị mở lại khi xoay màn hình / đổi cỡ chữ.
class HmiViewModel : ViewModel() {

    // Repository: nghe gateway, giữ bảng tín hiệu, theo dõi timeout
    private val repository = VehicleRepository(WsTransport())

    // Ảnh trạng thái xe cho UI đọc (state xuống)
    val vehicle: StateFlow<VehicleState> = repository.state

    init {
        // Chạy trong viewModelScope: ViewModel bị huỷ thì kết nối và vòng kiểm timeout tự dừng
        repository.start(viewModelScope)
    }
}

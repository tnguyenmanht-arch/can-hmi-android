package vn.edu.hust.canhmi

import android.app.Application
import android.os.SystemClock
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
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

// Chu kỳ tick: kiểm lệnh khoá đang chờ (hết giờ 1,0 s) và đếm giờ luân phiên dải cảnh báo (3 s)
private const val LOCK_CHECK_PERIOD_MS = 50L

// ===== ViewModel của màn hình HMI =====
// Chiều lên: gateway → WsTransport → VehicleRepository → đây → UI.
// Chiều xuống (từ A5-sớm): nút trên UI → requestLock → LockController → Repository → Transport → gateway.
// Sống qua các lần Activity bị tạo lại, nên kết nối không bị mở lại khi xoay màn hình / đổi cỡ chữ.
// AndroidViewModel (thay vì ViewModel) để lấy được thư mục ghi file log hiệu năng (Q9).
class HmiViewModel(app: Application) : AndroidViewModel(app) {

    // Log hiệu năng đường truyền (Q9): mỗi lần mở app là một file CSV mới
    private val perf = PerfLog.open(app.getExternalFilesDir(null))

    // Repository: nghe gateway, giữ bảng tín hiệu, theo dõi timeout, gửi lệnh.
    // Mỗi gói nhận được cũng ghi một dòng PKT vào log hiệu năng.
    private val repository = VehicleRepository(
        transport = WsTransport(app),   // cần Context để xin mạng Wi-Fi (ConnectivityManager)
        onRawPacket = { text, now -> perf.write(PerfCsv.packet(text, now, wallMs())) }
    )

    // Để ghi LINK_UP / LINK_DOWN đúng một lần mỗi khi kết nối đổi trạng thái
    private var wasConnected = false
    // Lệnh khoá gần nhất đã ghi LOCK_END, để không ghi trùng
    private var loggedOutcome: LockOutcome? = null

    // Ảnh trạng thái xe (tên tín hiệu + giá trị thô)
    val vehicle: StateFlow<VehicleState> = repository.state

    // Những gì màn hình hiện (A4): mỗi lần trạng thái xe đổi thì DashMapper quyết định lại.
    // stateIn(Eagerly): bắt đầu tính ngay khi ViewModel tạo, giá trị đầu là màn hình "chưa có dữ liệu"
    val dash: StateFlow<DashUi> = repository.state
        .map { toDashUi(it) }
        .stateIn(viewModelScope, SharingStarted.Eagerly, toDashUi(VehicleState()))

    // Logic lệnh khoá (thuần, có unit test) và trạng thái nút cho UI đọc
    private val lock = LockController()
    private val _lockUi = MutableStateFlow(LockUi())
    val lockUi: StateFlow<LockUi> = _lockUi.asStateFlow()

    // Dải cảnh báo (A5): warningsOf chọn cảnh báo đang bật, WarningRotator chọn MỘT cái để hiện.
    // StateFlow chỉ phát khi StripUi thật sự đổi → tick 50 ms không làm màn hình vẽ lại thừa.
    private val rotator = WarningRotator()
    private val _strip = MutableStateFlow(StripUi())
    val strip: StateFlow<StripUi> = _strip.asStateFlow()

    init {
        // In đường dẫn file log ra Logcat (lọc tag "PerfLog") để biết lấy file ở đâu
        perf.file?.let { Log.i("PerfLog", "Ghi log hiệu năng: ${it.absolutePath}") }

        // Chạy trong viewModelScope: ViewModel bị huỷ thì mọi vòng dưới đây tự dừng
        repository.start(viewModelScope)

        // Vòng 1: có trạng thái xe mới (vd. ECU3 vừa trả echo) → kiểm ngay lệnh đang chờ
        viewModelScope.launch {
            repository.state.collect { updateLock(it) }
        }
        // Vòng 2: mỗi 50 ms kiểm hết giờ 1,0 s và đếm giờ luân phiên 3 s —
        // cần vòng riêng vì không có gói mới thì vòng 1 không chạy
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
        if (repository.send(packet)) {
            perf.write(PerfCsv.lockSent(packet, now, wallMs()))
        } else {
            lock.onSendFailed(now)
        }
        logLockOutcome()
        _lockUi.value = lock.ui
        updateStrip(repository.state.value, now)
    }

    // Đưa trạng thái xe mới cho LockController rồi cập nhật trạng thái nút + dải cảnh báo cho UI
    private fun updateLock(v: VehicleState) {
        val now = nowMs()
        // Kết nối vừa đổi trạng thái → ghi LINK_UP / LINK_DOWN (đo thời gian kết nối lại, Q9e)
        if (v.connected != wasConnected) {
            perf.write(PerfCsv.link(v.connected, now, wallMs()))
            wasConnected = v.connected
        }
        lock.onUpdate(v, now)
        logLockOutcome()
        _lockUi.value = lock.ui
        updateStrip(v, now)
    }

    // Tính lại dải cảnh báo. Gọi SAU khi LockController cập nhật, để cảnh báo "khoá lỗi" dùng thông báo mới nhất
    private fun updateStrip(v: VehicleState, now: Long) {
        _strip.value = rotator.onUpdate(warningsOf(v, lock.ui), now)
    }

    // Có lệnh khoá vừa kết thúc mà chưa ghi → ghi một dòng LOCK_END (đo trễ khứ hồi, Q9d)
    private fun logLockOutcome() {
        val o = lock.lastOutcome ?: return
        if (o === loggedOutcome) return
        perf.write(PerfCsv.lockEnd(o, wallMs()))
        loggedOutcome = o
    }

    // ViewModel bị huỷ (thoát app): ghi nốt log rồi đóng file
    override fun onCleared() {
        perf.close()
        super.onCleared()
    }

    // Đồng hồ đơn điệu, cùng loại với Repository
    private fun nowMs(): Long = SystemClock.elapsedRealtime()

    // Giờ hệ thống của điện thoại — chỉ dùng trong log để so với t_gw_ms của gateway
    private fun wallMs(): Long = System.currentTimeMillis()
}

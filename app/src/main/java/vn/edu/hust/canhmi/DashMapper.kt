package vn.edu.hust.canhmi

import java.util.Locale
import kotlin.math.abs
import kotlin.math.roundToInt

// ===== Tầng "quyết định hiển thị" của màn hình (A4) =====
// VehicleState (tên tín hiệu + giá trị thô) → DashUi (mỗi ô trên màn hình hiện gì).
// Mọi quy tắc hiển thị nằm ở đây: null/SNA → "—", làm tròn, đổi đơn vị, đèn nào sáng…
// UI chỉ đọc DashUi để vẽ, không tự tính gì. File này là logic thuần → unit test được.

// Ký hiệu "không có dữ liệu" dùng chung toàn màn hình (spec gói tin mục 5)
const val NO_DATA = "—"

// Thang đo của hai đồng hồ (km/h và vòng/phút). Mô hình xe trong giả lập: 150 km/h ↔ 12000 rpm
const val SPEED_GAUGE_MAX = 160f
const val RPM_GAUGE_MAX = 12000f

// Định dạng số kiểu Việt Nam: dấu phẩy thập phân (371,8 V)
private val VI = Locale.forLanguageTag("vi-VN")

// Trạng thái khoá cửa theo ECU3 báo về
enum class LockShown { LOCKED, UNLOCKED, FAULT, UNKNOWN }

// Cửa: true = mở, false = đóng, null = không có dữ liệu (không đoán là đóng — spec mục 5)
data class DoorsUi(val fl: Boolean?, val fr: Boolean?, val rl: Boolean?, val rr: Boolean?) {
    val anyOpen: Boolean get() = listOf(fl, fr, rl, rr).any { it == true }
}

// Mọi thứ màn hình cần, đã quyết định xong
data class DashUi(
    val connected: Boolean = false,
    // Ô tốc độ
    val speedText: String = NO_DATA,        // "42"
    val speedFraction: Float? = null,       // 0..1 cho cung đồng hồ; null = cung xám
    // Ô vòng quay + pin
    val rpmText: String = NO_DATA,          // "3360" (trị tuyệt đối, lùi cũng dương)
    val rpmFraction: Float? = null,
    val socText: String = NO_DATA,          // "78" — dấu % do màn hình vẽ riêng, cỡ nhỏ
    val socFraction: Float? = null,
    val voltageText: String = NO_DATA,      // "371,8 V"
    // Số P R N D: số VCU thực sự vào (GearActual), null = không có dữ liệu
    val gear: String? = null,
    // Đèn báo: true = sáng; mất dữ liệu thì tắt (không đoán)
    val ready: Boolean = false,
    val lowBeam: Boolean = false,
    val highBeam: Boolean = false,
    val turnLeft: Boolean = false,          // trạng thái cần gạt; UI tự nháy 1,5 Hz
    val turnRight: Boolean = false,
    val lowBattery: Boolean = false,
    // Hình xe
    val bodyDataOk: Boolean = false,        // có dữ liệu thân xe (ECU3) → vẽ hình xe sáng; không thì mờ
    val doors: DoorsUi = DoorsUi(null, null, null, null),
    val braking: Boolean = false,
    val lock: LockShown = LockShown.UNKNOWN,
    val lockSourceText: String? = null      // "tự khoá theo tốc độ"…
)

// Hàm chính: trạng thái xe → những gì màn hình hiện
fun toDashUi(v: VehicleState): DashUi {
    val speed = v.number("VehicleSpeed")
    val rpm = v.number("MotorRpm")?.let { abs(it) }     // MotorRpm âm khi lùi → hiện trị tuyệt đối
    val soc = v.number("Soc_pct")
    val volt = v.number("BattVoltage")
    val headlight = v.text("Headlight")

    return DashUi(
        connected = v.connected,
        speedText = speed?.let { it.roundToInt().toString() } ?: NO_DATA,
        speedFraction = speed?.let { fraction(it, SPEED_GAUGE_MAX) },
        rpmText = rpm?.let { it.roundToInt().toString() } ?: NO_DATA,
        rpmFraction = rpm?.let { fraction(it, RPM_GAUGE_MAX) },
        socText = soc?.let { it.roundToInt().toString() } ?: NO_DATA,
        socFraction = soc?.let { fraction(it, 100f) },
        voltageText = volt?.let { String.format(VI, "%.1f V", it) } ?: NO_DATA,
        gear = v.text("GearActual")?.takeIf { it in setOf("P", "R", "N", "D") },
        ready = isOn(v, "ReadyState"),
        lowBeam = headlight == "LowBeam",
        highBeam = headlight == "HighBeam",
        turnLeft = isOn(v, "TurnLeft"),
        turnRight = isOn(v, "TurnRight"),
        lowBattery = isOn(v, "LowBattWarn"),
        bodyDataOk = v.connected && v.ecu["ECU3_Body"] != "timeout" && v.number("DoorFL") != null,
        doors = DoorsUi(door(v, "DoorFL"), door(v, "DoorFR"), door(v, "DoorRL"), door(v, "DoorRR")),
        braking = isOn(v, "Brake"),
        lock = when (v.text("LockState")) {
            "Locked" -> LockShown.LOCKED
            "Unlocked" -> LockShown.UNLOCKED
            "Fault" -> LockShown.FAULT
            else -> LockShown.UNKNOWN
        },
        lockSourceText = when (v.text("LockSource")) {
            "App" -> "từ app"
            "AutoSpeed" -> "tự khoá theo tốc độ"
            "Ecu3Button" -> "nút trên xe"
            else -> null
        }
    )
}

// Tín hiệu 1 bit: chỉ "sáng" khi chắc chắn = 1; null (mất dữ liệu) coi như tắt
private fun isOn(v: VehicleState, name: String): Boolean = v.number(name) == 1.0

// Cửa: 1 → mở, 0 → đóng, không có dữ liệu → null
private fun door(v: VehicleState, name: String): Boolean? = v.number(name)?.let { it == 1.0 }

// Tỉ lệ 0..1 cho cung đồng hồ, kẹp hai đầu
private fun fraction(value: Double, max: Float): Float = (value.toFloat() / max).coerceIn(0f, 1f)

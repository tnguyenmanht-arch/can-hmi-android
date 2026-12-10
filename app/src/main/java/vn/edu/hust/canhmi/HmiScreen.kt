package vn.edu.hust.canhmi

import androidx.activity.compose.LocalActivity
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import androidx.lifecycle.viewmodel.compose.viewModel

// ===== Màn hình HMI (A4) =====
// Chỉ VẼ theo DashUi (do DashMapper quyết định) và LockUi; không tự tính toán dữ liệu.
// Bố cục ngang: hàng đèn báo │ [tốc độ] [hình xe + khoá + số] [vòng quay + pin] │ dải cảnh báo.
// Các khối vẽ: ArcGauge, TellTaleIcon, rememberBlink (DashWidgets.kt), CarView (CarView.kt).

// Nhãn số trên hai đồng hồ cung: hằng số, tạo một lần (không tạo list mới mỗi lần vẽ lại)
private val SpeedLabels = listOf("0", "40", "80", "120", "160")
private val SocLabels = listOf("0", "25", "50", "75", "100")

// Nguyên tắc tối ưu Q6 (22/11): mỗi khối chỉ nhận ĐÚNG những giá trị nó dùng, không nhận cả DashUi.
// Gói mới mỗi 50 ms thường chỉ đổi tốc độ/pin → Compose so tham số, khối nào không đổi thì bỏ qua
// (giống chỉ sửa một dòng trên bảng điện tử thay vì sơn lại cả bảng).

// Chữ số có độ rộng bằng nhau ("tabular"): số đổi liên tục mà chữ không bị giật ngang
private val Tabular = TextStyle(fontFeatureSettings = "tnum")

@Composable
fun HmiScreen(modifier: Modifier = Modifier, vm: HmiViewModel = viewModel()) {
    // Ba nguồn trạng thái từ ViewModel; đổi là Compose tự vẽ lại phần liên quan
    val dash by vm.dash.collectAsState()
    val lockUi by vm.lockUi.collectAsState()
    val strip by vm.strip.collectAsState()

    // Ngày/đêm (F8): mặc định theo chế độ tối của điện thoại; người dùng bấm nút để đổi tay.
    // rememberSaveable: giữ lựa chọn khi xoay màn hình / Activity tạo lại
    val systemNight = isSystemInDarkTheme()
    var nightOverride by rememberSaveable { mutableStateOf<Boolean?>(null) }
    val night = nightOverride ?: systemNight
    val c = if (night) NightColors else DayColors

    // Màu đồng hồ + biểu tượng trên thanh trạng thái của Android: ban ngày nền sáng → biểu tượng tối, ban đêm ngược lại.
    // Phải tự đặt, vì Android chỉ biết chế độ tối của cả máy, không biết nút ngày/đêm riêng của app.
    val activity = LocalActivity.current
    LaunchedEffect(activity, night) {
        val window = activity?.window ?: return@LaunchedEffect
        WindowCompat.getInsetsController(window, window.decorView).isAppearanceLightStatusBars = !night
    }

    // Nhịp nháy xi-nhan (1,5 Hz) tính MỘT lần ở đây rồi truyền xuống, để mũi tên trên hàng đèn báo
    // và đèn xi-nhan trên hình xe luôn nháy cùng nhịp
    val blinkLeft = rememberBlink(dash.turnLeft)
    val blinkRight = rememberBlink(dash.turnRight)

    CompositionLocalProvider(LocalDash provides c) {
        Box(
            modifier = modifier
                .fillMaxSize()
                // Nền: quầng sáng ở giữa-trên, tối dần ra mép
                .drawBehind {
                    drawRect(
                        Brush.radialGradient(
                            colors = listOf(c.bgTop, c.bgBottom),
                            center = Offset(size.width / 2f, size.height * 0.35f),
                            radius = size.maxDimension * 0.65f
                        )
                    )
                }
        ) {
            // Nội dung tránh vùng thanh trạng thái / thanh điều hướng / tai thỏ
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .windowInsetsPadding(WindowInsets.safeDrawing)
                    .padding(horizontal = 10.dp, vertical = 6.dp)
            ) {
                TopBar(
                    ready = dash.ready, lowBeam = dash.lowBeam, highBeam = dash.highBeam,
                    doorOpen = dash.doors.anyOpen, lowBattery = dash.lowBattery, connected = dash.connected,
                    blinkLeft = blinkLeft, blinkRight = blinkRight,
                    night = night, onToggleNight = { nightOverride = !night }
                )
                Row(
                    modifier = Modifier.weight(1f).fillMaxWidth().padding(vertical = 6.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    GlassCard(Modifier.weight(1f).fillMaxHeight()) { SpeedPanel(dash.speedText, dash.speedFraction) }
                    GlassCard(Modifier.weight(1f).fillMaxHeight()) { CenterPanel(dash, blinkLeft, blinkRight, lockUi, vm::requestLock) }
                    GlassCard(Modifier.weight(1f).fillMaxHeight()) {
                        PowerPanel(dash.socText, dash.socFraction, dash.lowBattery, dash.voltageText, dash.rpmText)
                    }
                }
                WarningStrip(strip)
            }
        }
    }
}

// Khối "kính": nền trong suốt nhẹ + viền sáng mảnh, bo góc (không làm nhoè nền — quyết định A4 #6)
@Composable
private fun GlassCard(modifier: Modifier, content: @Composable () -> Unit) {
    val c = LocalDash.current
    val shape = RoundedCornerShape(18.dp)
    Box(
        modifier = modifier.clip(shape).background(c.card).border(1.dp, c.cardEdge, shape),
        contentAlignment = Alignment.Center
    ) { content() }
}

// Hàng đèn báo trên cùng (F5, F11): xi-nhan trái ở mép trái, xi-nhan phải ở mép phải,
// giữa là READY, đèn cốt, đèn pha, cửa mở, pin yếu, trạng thái gateway; nút ngày/đêm ở góc phải.
// Màu theo R121 Table 1: xanh lá = đang hoạt động, xanh dương = đèn pha, đỏ = cửa mở, hổ phách = pin yếu.
@Composable
private fun TopBar(
    ready: Boolean, lowBeam: Boolean, highBeam: Boolean, doorOpen: Boolean, lowBattery: Boolean, connected: Boolean,
    blinkLeft: Boolean, blinkRight: Boolean, night: Boolean, onToggleNight: () -> Unit
) {
    val c = LocalDash.current
    Row(
        modifier = Modifier.fillMaxWidth().height(40.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        TellTaleIcon(TellTale.TURN_LEFT, on = blinkLeft, color = c.green)
        Spacer(Modifier.weight(1f))
        // READY (F11): khung xanh lá khi xe sẵn sàng chạy; tắt thì mờ
        Text(
            text = "READY",
            color = if (ready) c.green else c.faint,
            fontSize = 15.sp, fontWeight = FontWeight.Bold,
            modifier = Modifier
                .border(1.5.dp, if (ready) c.green else c.faint, RoundedCornerShape(6.dp))
                .padding(horizontal = 8.dp, vertical = 1.dp)
        )
        TellTaleIcon(TellTale.LOW_BEAM, on = lowBeam, color = c.green)
        TellTaleIcon(TellTale.HIGH_BEAM, on = highBeam, color = c.blue)
        TellTaleIcon(TellTale.DOOR_OPEN, on = doorOpen, color = c.red)
        TellTaleIcon(TellTale.LOW_BATTERY, on = lowBattery, color = c.amber)
        // Trạng thái kết nối gateway: chấm xanh = đang nhận gói; đỏ = mất kết nối
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(9.dp).clip(CircleShape).background(if (connected) c.green else c.red))
            Spacer(Modifier.width(6.dp))
            Text(if (connected) "Gateway" else "Mất kết nối", color = c.dim, fontSize = 14.sp)
        }
        Spacer(Modifier.weight(1f))
        // Nút đổi ngày/đêm
        TextButton(onClick = onToggleNight) {
            Text(if (night) "Ban ngày" else "Ban đêm", color = c.dim, fontSize = 14.sp)
        }
        TellTaleIcon(TellTale.TURN_RIGHT, on = blinkRight, color = c.green)
    }
}

// Ô trái: đồng hồ tốc độ (F1) — cung 0–160 km/h, số lớn ở giữa
@Composable
private fun SpeedPanel(speedText: String, speedFraction: Float?) {
    val c = LocalDash.current
    ArcGauge(
        fraction = speedFraction,
        color = c.speedArc,
        strokeWidth = 14.dp,
        labels = SpeedLabels,
        modifier = Modifier.padding(14.dp)
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(speedText, color = c.text, fontSize = 64.sp, fontWeight = FontWeight.Bold, style = Tabular)
            Text("km/h", color = c.dim, fontSize = 18.sp)
        }
    }
}

// Ô phải: đồng hồ PIN (F4) — cung = mức pin 0–100 %, xanh lá; pin yếu chuyển hổ phách.
// Điện áp và vòng quay mô-tơ (F2) hiện dạng số phụ bên dưới: trên xe điện một cấp số, vòng quay
// tỉ lệ với tốc độ nên ít giá trị cho người lái (quyết định A4, 21/11).
@Composable
private fun PowerPanel(socText: String, socFraction: Float?, lowBattery: Boolean, voltageText: String, rpmText: String) {
    val c = LocalDash.current
    Column(
        modifier = Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        ArcGauge(
            fraction = socFraction,
            color = if (lowBattery) c.amber else c.green,
            strokeWidth = 12.dp,
            labels = SocLabels,
            modifier = Modifier.weight(1f)
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                // Dấu % cỡ nhỏ: nếu cùng cỡ 48 sp thì "100 %" đè lên nhãn 25 và 75 của cung (thấy ở A6, 10/12)
                Row {
                    Text(socText, color = c.text, fontSize = 48.sp, fontWeight = FontWeight.Bold, style = Tabular,
                        modifier = Modifier.alignByBaseline())
                    if (socText != NO_DATA) {
                        Text("%", color = c.text, fontSize = 20.sp, fontWeight = FontWeight.Bold,
                            modifier = Modifier.alignByBaseline())
                    }
                }
                Text("pin", color = c.dim, fontSize = 16.sp)
            }
        }
        Spacer(Modifier.height(4.dp))
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Bottom) {
            Text(voltageText, color = c.dim, fontSize = 15.sp, style = Tabular)
            Spacer(Modifier.weight(1f))
            Text("$rpmText vòng/phút", color = c.dim, fontSize = 15.sp, style = Tabular)
        }
    }
}

// Ô giữa: hình xe sedan (F9) + hàng khoá cửa (F10) + số P R N D (F3)
@Composable
private fun CenterPanel(
    dash: DashUi, blinkLeft: Boolean, blinkRight: Boolean,
    lockUi: LockUi, onLockPress: (Boolean) -> Unit
) {
    Column(
        modifier = Modifier.fillMaxSize().padding(vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        CarView(
            bodyDataOk = dash.bodyDataOk, lowBeam = dash.lowBeam, highBeam = dash.highBeam,
            braking = dash.braking, doors = dash.doors, lock = dash.lock,
            blinkLeft = blinkLeft, blinkRight = blinkRight,
            modifier = Modifier.weight(1f).fillMaxWidth()
        )
        LockRow(dash.lock, dash.lockSourceText, lockUi, onLockPress)
        Spacer(Modifier.height(8.dp))
        GearRow(dash.gear)
    }
}

// Hàng khoá cửa: chữ trạng thái LUÔN theo LockState ECU3 báo (spec 8.4) + nút đổi chữ theo trạng thái thật
@Composable
private fun LockRow(lock: LockShown, lockSourceText: String?, lockUi: LockUi, onLockPress: (Boolean) -> Unit) {
    val c = LocalDash.current
    val stateText = when (lock) {
        LockShown.LOCKED -> "Đã khoá"
        LockShown.UNLOCKED -> "Đã mở khoá"
        LockShown.FAULT -> "Lỗi khoá"
        LockShown.UNKNOWN -> NO_DATA
    }
    val canPress = lock == LockShown.LOCKED || lock == LockShown.UNLOCKED
    val wantLocked = lock == LockShown.UNLOCKED
    // Dòng phụ: đang xử lý / thông báo lỗi / ai đổi trạng thái gần nhất
    val sub = when {
        lockUi.pending -> "Đang xử lý…"
        lockUi.message != null -> lockUi.message
        else -> lockSourceText
    }
    // Hai dòng tách riêng: dòng trên = trạng thái + nút (nút luôn đủ chỗ, không bị chữ dài ép hẹp),
    // dòng dưới = thông báo, luôn giữ chỗ một dòng để bố cục không nhảy khi thông báo hiện/tắt
    Column(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(stateText, color = c.text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
            LockButton(lock, canPress) { onLockPress(wantLocked) }
        }
        Text(
            text = sub ?: " ",
            color = if (lockUi.message != null) c.amber else c.dim,
            fontSize = 13.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth()
        )
    }
}

// Nút khoá/mở khoá: chữ đổi theo trạng thái thật; không rõ trạng thái thì mờ, không bấm được
@Composable
private fun LockButton(lock: LockShown, canPress: Boolean, onClick: () -> Unit) {
    val c = LocalDash.current
    OutlinedButton(
        onClick = onClick,
        enabled = canPress,
        border = BorderStroke(1.dp, if (canPress) c.blue else c.faint),
        colors = ButtonDefaults.outlinedButtonColors(contentColor = c.text, disabledContentColor = c.faint)
    ) {
        Text(
            when (lock) {
                LockShown.LOCKED -> "Mở khoá"
                LockShown.UNLOCKED -> "Khoá"
                else -> NO_DATA
            },
            fontSize = 15.sp,
            maxLines = 1,          // chữ trên nút không bao giờ xuống dòng
            softWrap = false
        )
    }
}

// Hàng số P R N D: số đang vào sáng + gạch dưới; các số khác mờ; không có dữ liệu thì tất cả mờ
@Composable
private fun GearRow(gear: String?) {
    val c = LocalDash.current
    Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) {
        for (g in listOf("P", "R", "N", "D")) {
            val on = g == gear
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(g, color = if (on) c.text else c.faint, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                Box(Modifier.width(18.dp).height(3.dp).background(if (on) c.blue else Color.Transparent))
            }
        }
    }
}

// Dải cảnh báo dưới cùng (A5, F6): chỉ VẼ theo StripUi; chọn cái nào, luân phiên ra sao do WarningRotator quyết định.
// Đỏ = cửa mở khi xe chạy (theo DoorWarnLevel của ECU1); hổ phách = các cảnh báo khác; không có thì nền thường, chữ mờ.
// Góc phải: "1/2" khi luân phiên vàng, "+2" khi đỏ đang che các vàng khác (người lái biết còn cảnh báo).
// Chữ 25 sp: thông tin quan trọng phải cao ≥ 16 phút góc khi nhìn từ 70 cm (FAA HFDS §5.1.8.10).
// heightIn (không phải height): người dùng phóng to chữ hệ thống thì dải cao lên theo, chữ không bị cắt.
@Composable
private fun WarningStrip(strip: StripUi) {
    val c = LocalDash.current
    val shape = RoundedCornerShape(12.dp)
    val accent = when (strip.level) {
        WarnLevel.RED -> c.red
        WarnLevel.AMBER -> c.amber
        null -> null
    }
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 44.dp)
            .clip(shape)
            .background(accent?.copy(alpha = 0.16f) ?: c.card)
            .border(if (strip.level == WarnLevel.RED) 1.5.dp else 1.dp, accent ?: c.cardEdge, shape)
            .padding(horizontal = 14.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(
            text = strip.text ?: "Không có cảnh báo",
            color = if (accent != null) c.text else c.dim,
            fontSize = 25.sp,
            fontWeight = if (strip.level == WarnLevel.RED) FontWeight.Bold else FontWeight.Normal,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f)
        )
        strip.counter?.let {
            Text(it, color = c.dim, fontSize = 18.sp, style = Tabular, modifier = Modifier.padding(start = 12.dp))
        }
    }
}

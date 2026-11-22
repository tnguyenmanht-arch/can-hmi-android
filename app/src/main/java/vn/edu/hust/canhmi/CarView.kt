package vn.edu.hust.canhmi

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import kotlin.math.min

// ===== Hình xe sedan nhìn từ trên (A4 bước 3, F9) =====
// Tự vẽ hoàn toàn (không dùng ảnh/asset của hãng nào). Vẽ trên lưới 220 × 430 đơn vị
// (x 0..220, y -30..400; đầu xe ở trên), rồi co giãn cho vừa ô giữa màn hình.
// Chỉ ĐỌC trạng thái được truyền vào + nhịp nháy; không tự tính trạng thái.
// Chỉ nhận ĐÚNG các trạng thái thân xe (không nhận cả DashUi): tốc độ/pin đổi mỗi 50 ms
// thì tham số ở đây không đổi → Compose bỏ qua, giữ nguyên hình xe đã vẽ (tối ưu Q6, 22/11).

private const val GRID_W = 220f
private const val GRID_H = 430f
private const val GRID_TOP = -30f   // phần trên thân xe để vẽ vệt đèn chiếu

// Màu cố định của thân xe (sơn kim loại xanh xám, giống nhau cả ngày lẫn đêm)
private val PaintStops = arrayOf(
    0f to Color(0xFF121A29), 0.15f to Color(0xFF33456A), 0.42f to Color(0xFF8A9FC2), 0.5f to Color(0xFFAEC1DF),
    0.58f to Color(0xFF8A9FC2), 0.85f to Color(0xFF33456A), 1f to Color(0xFF121A29)
)
private val GlassTop = Color(0xFF1F2E4D)
private val GlassBottom = Color(0xFF060A14)
private val TireColor = Color(0xFF07090F)
private val TailOff = Color(0xFF8E2430)
private val TailOn = Color(0xFFFF3B3B)
private val LampOn = Color(0xFFEAF5FF)
private val LampOff = Color(0x809FB0C8)
private val Amber = Color(0xFFFFB020)

@Composable
fun CarView(
    bodyDataOk: Boolean,      // có dữ liệu thân xe từ ECU3 không
    lowBeam: Boolean,
    highBeam: Boolean,
    braking: Boolean,
    doors: DoorsUi,
    lock: LockShown,
    blinkLeft: Boolean,
    blinkRight: Boolean,
    modifier: Modifier = Modifier
) {
    val c = LocalDash.current
    val ok = bodyDataOk
    // Mất dữ liệu thân xe (ECU3) → cả hình mờ đi, không vẽ đèn / cửa (spec mục 5: không đoán)
    Canvas(modifier.alpha(if (ok) 1f else 0.35f)) {
        val s = min(size.width / GRID_W, size.height / GRID_H)
        val dx = (size.width - GRID_W * s) / 2f
        val dy = (size.height - GRID_H * s) / 2f
        withTransform({
            translate(dx, dy)
            scale(s, s, pivot = Offset.Zero)
            translate(0f, -GRID_TOP)
        }) {
            drawFloorGlow(c.blue)
            if (ok && (lowBeam || highBeam)) drawBeams(highBeam)
            drawShadow()
            drawTires()
            drawBody()
            drawGlass()
            drawMirrorsAndSeams()
            if (ok) {
                drawDoors(doors, c.red)
                drawHeadlamps(on = lowBeam || highBeam)
                drawTailLights(braking = braking)
                if (blinkLeft) drawIndicators(left = true)
                if (blinkRight) drawIndicators(left = false)
                drawLock(lock, c)
            } else {
                drawHeadlamps(on = false)
                drawTailLights(braking = false)
            }
        }
    }
}

// ---------- Hình dạng (tính một lần, dùng lại mỗi khung hình) ----------

private object Sedan {
    // Thân xe: đầu thon, capo dài, đuôi vuốt
    val body = Path().apply {
        moveTo(110f, 20f)
        cubicTo(152f, 20f, 172f, 30f, 177f, 62f); lineTo(183f, 128f)
        cubicTo(186f, 160f, 186f, 250f, 184f, 300f)
        cubicTo(182f, 336f, 176f, 362f, 150f, 370f)
        cubicTo(134f, 374f, 86f, 374f, 70f, 370f)
        cubicTo(44f, 362f, 38f, 336f, 36f, 300f)
        cubicTo(34f, 250f, 34f, 160f, 37f, 128f); lineTo(43f, 62f)
        cubicTo(48f, 30f, 68f, 20f, 110f, 20f); close()
    }
    // Kính lái
    val windshield = Path().apply {
        moveTo(56f, 126f); cubicTo(80f, 113f, 140f, 113f, 164f, 126f)
        lineTo(158f, 158f); cubicTo(130f, 152f, 90f, 152f, 62f, 158f); close()
    }
    val windshieldGlint = Path().apply {
        moveTo(70f, 130f); lineTo(104f, 118f); lineTo(96f, 122f); lineTo(66f, 138f); close()
    }
    // Mui kính liền kính sau (fastback)
    val roof = Path().apply {
        moveTo(62f, 160f); cubicTo(90f, 154f, 130f, 154f, 158f, 160f)
        lineTo(156f, 300f); cubicTo(140f, 318f, 80f, 318f, 64f, 300f); close()
    }
    val roofGlint = Path().apply {
        moveTo(72f, 168f); lineTo(92f, 166f); lineTo(80f, 292f); lineTo(70f, 290f); close()
    }
    // Gương trái (gương phải vẽ bằng cách lật ngang)
    val mirror = Path().apply {
        moveTo(40f, 130f); lineTo(26f, 124f); lineTo(28f, 136f); lineTo(40f, 140f); close()
    }
    // Đường gân capo
    val hoodLine = Path().apply { moveTo(76f, 38f); cubicTo(95f, 32f, 125f, 32f, 144f, 38f) }
    // Đèn trước trái / đèn sau
    val headlampLeft = Path().apply { moveTo(50f, 46f); cubicTo(58f, 36f, 72f, 30f, 86f, 29f) }
    val tailBar = Path().apply { moveTo(56f, 362f); cubicTo(82f, 368f, 138f, 368f, 164f, 362f) }
    // Vệt đèn chiếu phía trước
    val beam = Path().apply { moveTo(58f, 24f); lineTo(30f, -30f); lineTo(190f, -30f); lineTo(162f, 24f); close() }
}

// Cửa bên trái: (bản lề y, chiều dài cửa). Cửa bên phải vẽ bằng cách lật ngang quanh trục giữa xe.
private const val FRONT_DOOR_Y = 162f
private const val FRONT_DOOR_LEN = 60f
private const val REAR_DOOR_Y = 222f
private const val REAR_DOOR_LEN = 56f
private const val DOOR_EDGE_X = 37f
private const val DOOR_OPEN_DEG = 38f

// ---------- Các lớp vẽ ----------

// Quầng sáng trên mặt đường dưới xe
private fun DrawScope.drawFloorGlow(blue: Color) {
    ellipseGlow(Offset(110f, 200f), 120f, 215f, blue.copy(alpha = 0.22f))
}

// Vệt đèn chiếu: đèn cốt trắng mờ, đèn pha sáng hơn và hơi xanh
private fun DrawScope.drawBeams(high: Boolean) {
    val tint = if (high) Color(0xFFBFDBFF) else Color(0xFFCFE6FF)
    drawPath(Sedan.beam, Brush.verticalGradient(
        0f to tint.copy(alpha = 0f), 1f to tint.copy(alpha = if (high) 0.55f else 0.38f),
        startY = -30f, endY = 24f
    ))
}

// Bóng đổ mờ dưới gầm: tạo chiều sâu như xe "nổi" trên mặt đường
private fun DrawScope.drawShadow() {
    ellipseGlow(Offset(110f, 205f), 92f, 190f, Color.Black.copy(alpha = 0.6f))
}

private fun DrawScope.drawTires() {
    for (x in listOf(28f, 180f)) for (y in listOf(76f, 282f)) {
        drawRoundRect(TireColor, Offset(x, y), Size(12f, 50f), CornerRadius(5f))
    }
}

// Thân xe: sơn kim loại sáng ở giữa tối ra mép + lớp bóng trên-dưới + viền sáng mảnh
private fun DrawScope.drawBody() {
    drawPath(Sedan.body, Brush.horizontalGradient(*PaintStops, startX = 34f, endX = 186f))
    drawPath(Sedan.body, Brush.verticalGradient(
        0f to Color.White.copy(alpha = 0.12f), 0.35f to Color.Transparent,
        0.85f to Color.Black.copy(alpha = 0.2f), 1f to Color.Black.copy(alpha = 0.38f),
        startY = 20f, endY = 374f
    ))
    drawPath(Sedan.body, Color(0xFFC9D6EE).copy(alpha = 0.35f), style = Stroke(1.2f))
    // Đường gân capo
    drawPath(Sedan.hoodLine, Color(0xFFE6EEFA).copy(alpha = 0.35f), style = Stroke(1.5f))
    drawLine(Color(0x590E1524), Offset(70f, 52f), Offset(80f, 116f), 1.2f)
    drawLine(Color(0x590E1524), Offset(150f, 52f), Offset(140f, 116f), 1.2f)
}

// Kính: tối dần, có vệt phản chiếu
private fun DrawScope.drawGlass() {
    drawPath(Sedan.windshield, Brush.verticalGradient(0f to GlassTop, 1f to GlassBottom, startY = 113f, endY = 158f))
    drawPath(Sedan.windshieldGlint, Color.White.copy(alpha = 0.12f))
    drawPath(Sedan.roof, Brush.horizontalGradient(
        0f to Color(0xFF050912), 0.5f to Color(0xFF1A2640), 1f to Color(0xFF050912), startX = 62f, endX = 158f
    ))
    drawPath(Sedan.roofGlint, Color.White.copy(alpha = 0.06f))
}

// Gương hai bên + đường ranh cửa
private fun DrawScope.drawMirrorsAndSeams() {
    mirrored {
        drawPath(Sedan.mirror, Color(0xFF26344F))
        drawPath(Sedan.mirror, Color(0x669AB0D3), style = Stroke(1f))
        for (y in listOf(FRONT_DOOR_Y, REAR_DOOR_Y, REAR_DOOR_Y + REAR_DOOR_LEN)) {
            drawLine(Color(0x8C0E1524), Offset(38f, y), Offset(61f, y), 1.4f)
        }
    }
}

// Cửa mở: khe tối dọc thân + cánh cửa bung ra ngoài có viền đỏ phát sáng
private fun DrawScope.drawDoors(d: DoorsUi, red: Color) {
    if (d.fl == true) openDoor(FRONT_DOOR_Y, FRONT_DOOR_LEN, red)
    if (d.rl == true) openDoor(REAR_DOOR_Y, REAR_DOOR_LEN, red)
    if (d.fr == true) mirroredOnly { openDoor(FRONT_DOOR_Y, FRONT_DOOR_LEN, red) }
    if (d.rr == true) mirroredOnly { openDoor(REAR_DOOR_Y, REAR_DOOR_LEN, red) }
}

private fun DrawScope.openDoor(hingeY: Float, len: Float, red: Color) {
    // Khe hở trên thân xe chỗ cánh cửa đã mở ra
    drawLine(Color(0xFF05070D), Offset(DOOR_EDGE_X, hingeY), Offset(DOOR_EDGE_X + 2f, hingeY + len), 5f)
    // Cánh cửa: xoay quanh bản lề (đầu trước của cửa) bung ra phía ngoài
    val panel = Path().apply {
        moveTo(DOOR_EDGE_X, hingeY); lineTo(DOOR_EDGE_X, hingeY + len)
        lineTo(DOOR_EDGE_X - 8f, hingeY + len); lineTo(DOOR_EDGE_X - 10f, hingeY + 4f); close()
    }
    withTransform({ rotate(DOOR_OPEN_DEG, pivot = Offset(DOOR_EDGE_X, hingeY)) }) {
        drawPath(panel, Brush.horizontalGradient(0f to Color(0xFF33456A), 1f to Color(0xFF8A9FC2),
            startX = DOOR_EDGE_X - 10f, endX = DOOR_EDGE_X))
        drawPath(panel, red.copy(alpha = 0.35f), style = Stroke(6f))   // quầng đỏ
        drawPath(panel, red, style = Stroke(2f))                       // viền đỏ
    }
}

// Đèn trước: bật thì trắng sáng có quầng, tắt thì xám mờ
private fun DrawScope.drawHeadlamps(on: Boolean) {
    mirrored {
        if (on) drawPath(Sedan.headlampLeft, LampOn.copy(alpha = 0.35f), style = Stroke(8f, cap = StrokeCap.Round))
        drawPath(Sedan.headlampLeft, if (on) LampOn else LampOff, style = Stroke(3f, cap = StrokeCap.Round))
    }
}

// Dải đèn sau: thường đỏ sẫm; đang phanh thì đỏ rực + hắt sáng xuống mặt đường
private fun DrawScope.drawTailLights(braking: Boolean) {
    if (braking) {
        ellipseGlow(Offset(110f, 374f), 64f, 14f, TailOn.copy(alpha = 0.35f))
        drawPath(Sedan.tailBar, TailOn.copy(alpha = 0.35f), style = Stroke(9f, cap = StrokeCap.Round))
    }
    drawPath(Sedan.tailBar, if (braking) TailOn else TailOff, style = Stroke(4f, cap = StrokeCap.Round))
}

// Xi-nhan ở góc trước và góc sau của một bên
private fun DrawScope.drawIndicators(left: Boolean) {
    val xs = if (left) 46f else 174f
    for (y in listOf(44f, 356f)) {
        drawCircle(Amber.copy(alpha = 0.35f), 10f, Offset(xs, y))
        drawCircle(Amber, 5f, Offset(xs, y))
    }
}

// Ổ khoá trên nóc: khoá = thân đặc xanh lá, quai đóng; mở = viền xám, quai hở; lỗi = hổ phách; không rõ = không vẽ
private fun DrawScope.drawLock(lock: LockShown, c: DashColors) {
    val color = when (lock) {
        LockShown.LOCKED -> c.green
        LockShown.UNLOCKED -> Color(0xFF9AA7BD)
        LockShown.FAULT -> c.amber
        LockShown.UNKNOWN -> return
    }
    val x = 100f
    val y = 222f
    val shackle = Path().apply {
        moveTo(x + 4f, y)
        lineTo(x + 4f, y - 5f)
        cubicTo(x + 4f, y - 13f, x + 16f, y - 13f, x + 16f, y - 5f)
        lineTo(x + 16f, if (lock == LockShown.UNLOCKED) y - 3f else y)   // mở khoá: quai không cắm xuống
    }
    drawPath(shackle, color, style = Stroke(2.6f))
    if (lock == LockShown.UNLOCKED) {
        drawRoundRect(color, Offset(x, y), Size(20f, 16f), CornerRadius(3f), style = Stroke(2.4f))
    } else {
        drawRoundRect(color, Offset(x, y), Size(20f, 16f), CornerRadius(3f))
    }
}

// ---------- Tiện ích ----------

// Hình elip mờ dần ra mép (quầng sáng / bóng đổ): vẽ hình tròn gradient rồi kéo dãn thành elip
private fun DrawScope.ellipseGlow(center: Offset, rx: Float, ry: Float, color: Color) {
    withTransform({ scale(1f, ry / rx, pivot = center) }) {
        drawCircle(Brush.radialGradient(0f to color, 1f to color.copy(alpha = 0f), center = center, radius = rx), rx, center)
    }
}

// Vẽ một lần cho bên trái rồi lật ngang quanh trục giữa xe để vẽ bên phải
private inline fun DrawScope.mirrored(block: DrawScope.() -> Unit) {
    block()
    mirroredOnly(block)
}

// Chỉ vẽ bản lật ngang (bên phải)
private inline fun DrawScope.mirroredOnly(block: DrawScope.() -> Unit) {
    withTransform({ scale(-1f, 1f, pivot = Offset(GRID_W / 2f, 0f)) }) { block() }
}

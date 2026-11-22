package vn.edu.hust.canhmi

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import kotlinx.coroutines.delay
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Fill
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.cos
import kotlin.math.sin

// ===== Các khối vẽ dùng chung của màn hình (A4 bước 2) =====

// Chu kỳ nháy xi-nhan: 1,5 Hz = 90 lần/phút (Q2, R48/R6) → sáng 333 ms, tắt 333 ms
private const val BLINK_HALF_PERIOD_MS = 333L

// Cung đồng hồ: bắt đầu ở góc 135° (dưới-trái), quét 270° theo chiều kim đồng hồ, chừa khe ở đáy
private const val ARC_START_DEG = 135f
private const val ARC_SWEEP_DEG = 270f

// Thời gian cung chạy tới giá trị mới (con số đổi ngay, chỉ cung chạy mượt)
private const val ARC_ANIM_MS = 100

// Nhịp nháy xi-nhan dùng chung. active = cần gạt đang bật.
// Trả true trong nửa chu kỳ "sáng". Vừa bật là sáng ngay (Q2: biểu tượng sáng ≤ 1 s).
// Cách làm giống timer đảo LED: cứ 333 ms đảo trạng thái một lần → màn hình chỉ phải vẽ lại
// 3 lần/giây. (Bản cũ đọc giá trị hoạt ảnh đổi ở MỌI khung hình → cả màn hình tính lại liên tục,
// làm thời gian khung p95 lên 25 ms khi đo Q6 ngày 22/11.)
@Composable
fun rememberBlink(active: Boolean): Boolean {
    var on by remember { mutableStateOf(false) }
    // Chạy lại mỗi khi active đổi: bật → sáng ngay rồi đảo đều; tắt → tắt ngay
    LaunchedEffect(active) {
        on = active
        while (active) {
            delay(BLINK_HALF_PERIOD_MS)
            on = !on
        }
    }
    return on
}

// Đồng hồ cung tròn: cung nền xám + cung màu theo fraction (0..1), nhãn số nằm phía trong cung.
// fraction = null (không có dữ liệu) → chỉ còn cung nền, nhãn mờ. content = chữ ở giữa (số, đơn vị).
@Composable
fun ArcGauge(
    fraction: Float?,
    color: Color,
    strokeWidth: Dp,
    labels: List<String>,
    modifier: Modifier = Modifier,
    content: @Composable BoxScope.() -> Unit
) {
    val c = LocalDash.current
    val animated by animateFloatAsState(
        targetValue = fraction ?: 0f,
        animationSpec = tween(ARC_ANIM_MS, easing = LinearEasing),
        label = "arc"
    )
    val measurer = rememberTextMeasurer()
    val labelStyle = TextStyle(color = if (fraction != null) c.dim else c.faint, fontSize = 12.sp)
    // Đo kích thước chữ của các nhãn MỘT lần, chỉ đo lại khi nhãn/kiểu chữ đổi (vd. ngày ↔ đêm).
    // Trước đây đo lại ở mọi khung hình trong lúc cung đang chạy (tối ưu Q6, 22/11).
    val labelLayouts = remember(labels, labelStyle, measurer) { labels.map { measurer.measure(it, labelStyle) } }

    Box(modifier.aspectRatio(1f), contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val sw = strokeWidth.toPx()
            val inset = sw / 2f + 2.dp.toPx()
            val arcTopLeft = Offset(inset, inset)
            val arcSize = Size(size.width - 2 * inset, size.height - 2 * inset)

            // Cung nền
            drawArc(c.track, ARC_START_DEG, ARC_SWEEP_DEG, useCenter = false,
                topLeft = arcTopLeft, size = arcSize, style = Stroke(sw, cap = StrokeCap.Round))
            // Cung giá trị (chỉ vẽ khi có dữ liệu)
            if (fraction != null && animated > 0.001f) {
                drawArc(color, ARC_START_DEG, ARC_SWEEP_DEG * animated, useCenter = false,
                    topLeft = arcTopLeft, size = arcSize, style = Stroke(sw, cap = StrokeCap.Round))
            }
            // Nhãn số rải đều trên cung, phía trong vòng
            val center = Offset(size.width / 2f, size.height / 2f)
            val labelRadius = arcSize.width / 2f - sw / 2f - 14.dp.toPx()
            labelLayouts.forEachIndexed { i, layout ->
                val deg = ARC_START_DEG + ARC_SWEEP_DEG * i / (labelLayouts.size - 1).coerceAtLeast(1)
                val rad = Math.toRadians(deg.toDouble())
                val p = Offset(center.x + labelRadius * cos(rad).toFloat(), center.y + labelRadius * sin(rad).toFloat())
                drawText(layout, topLeft = Offset(p.x - layout.size.width / 2f, p.y - layout.size.height / 2f))
            }
        }
        content()
    }
}

// ===== Đèn báo (tell-tale) =====
// Ký hiệu vẽ tay trên lưới 24×24, phỏng theo hình ISO 2575 mà R121 Table 1 dẫn tới.
enum class TellTale { TURN_LEFT, TURN_RIGHT, LOW_BEAM, HIGH_BEAM, DOOR_OPEN, LOW_BATTERY }

// Một ô đèn báo: on = true thì vẽ ký hiệu với màu color; false thì để trống nhưng vẫn giữ chỗ
// (R121 §5.3.5: đèn báo không sáng khi không có tình trạng tương ứng)
@Composable
fun TellTaleIcon(kind: TellTale, on: Boolean, color: Color, modifier: Modifier = Modifier) {
    Canvas(modifier.size(28.dp)) {
        if (!on) return@Canvas
        val s = size.width / 24f
        scale(s, s, pivot = Offset.Zero) { drawTellTale(kind, color) }
    }
}

// Vẽ từng ký hiệu trên lưới 24×24
private fun DrawScope.drawTellTale(kind: TellTale, color: Color) {
    val line = Stroke(width = 2f, cap = StrokeCap.Round)
    when (kind) {
        TellTale.TURN_LEFT -> drawPath(Path().apply {
            moveTo(2f, 12f); lineTo(11f, 4f); lineTo(11f, 9f); lineTo(22f, 9f)
            lineTo(22f, 15f); lineTo(11f, 15f); lineTo(11f, 20f); close()
        }, color, style = Fill)

        TellTale.TURN_RIGHT -> drawPath(Path().apply {
            moveTo(22f, 12f); lineTo(13f, 4f); lineTo(13f, 9f); lineTo(2f, 9f)
            lineTo(2f, 15f); lineTo(13f, 15f); lineTo(13f, 20f); close()
        }, color, style = Fill)

        // Đèn cốt: thân đèn + 3 tia chếch xuống
        TellTale.LOW_BEAM -> {
            drawPath(lampPath(), color, style = line)
            drawLine(color, Offset(11f, 8f), Offset(3f, 11f), 2f, StrokeCap.Round)
            drawLine(color, Offset(11f, 12f), Offset(3f, 15f), 2f, StrokeCap.Round)
            drawLine(color, Offset(11f, 16f), Offset(3f, 19f), 2f, StrokeCap.Round)
        }

        // Đèn pha: thân đèn + 3 tia nằm ngang
        TellTale.HIGH_BEAM -> {
            drawPath(lampPath(), color, style = line)
            drawLine(color, Offset(11f, 7f), Offset(3f, 7f), 2f, StrokeCap.Round)
            drawLine(color, Offset(11f, 12f), Offset(3f, 12f), 2f, StrokeCap.Round)
            drawLine(color, Offset(11f, 17f), Offset(3f, 17f), 2f, StrokeCap.Round)
        }

        // Cửa mở: sedan nhìn từ trên (đầu thon, có kính lái) + một cánh cửa bung ra — cùng dáng hình xe giữa màn hình
        TellTale.DOOR_OPEN -> {
            drawPath(Path().apply {
                moveTo(13f, 2.5f)
                cubicTo(16.5f, 2.5f, 18f, 4f, 18f, 7f); lineTo(18f, 18.5f)
                cubicTo(18f, 20.5f, 16.5f, 21.5f, 13f, 21.5f)
                cubicTo(9.5f, 21.5f, 8f, 20.5f, 8f, 18.5f); lineTo(8f, 7f)
                cubicTo(8f, 4f, 9.5f, 2.5f, 13f, 2.5f); close()
            }, color, style = line)
            drawPath(Path().apply { moveTo(9.5f, 9f); cubicTo(11.5f, 8f, 14.5f, 8f, 16.5f, 9f) }, color, style = Stroke(1.6f))
            drawLine(color, Offset(8f, 10f), Offset(3f, 14f), 2.4f, StrokeCap.Round)
        }

        // Pin yếu: thân pin + cực + dấu − và +
        TellTale.LOW_BATTERY -> {
            drawRoundRect(color, topLeft = Offset(3f, 7f), size = Size(16f, 11f),
                cornerRadius = androidx.compose.ui.geometry.CornerRadius(1.5f, 1.5f), style = line)
            drawLine(color, Offset(20.5f, 10.5f), Offset(20.5f, 14.5f), 2.4f, StrokeCap.Round)
            drawLine(color, Offset(6f, 12.5f), Offset(9.5f, 12.5f), 1.6f)
            drawLine(color, Offset(12.5f, 12.5f), Offset(16f, 12.5f), 1.6f)
            drawLine(color, Offset(14.25f, 10.75f), Offset(14.25f, 14.25f), 1.6f)
        }
    }
}

// Thân đèn pha/cốt: mặt phẳng bên trái, phình cong bên phải
private fun lampPath() = Path().apply {
    moveTo(13f, 5f)
    cubicTo(19.5f, 5f, 19.5f, 19f, 13f, 19f)
    close()
}

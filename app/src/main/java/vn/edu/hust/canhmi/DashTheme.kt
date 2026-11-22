package vn.edu.hust.canhmi

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

// ===== Bảng màu màn hình HMI: ban đêm và ban ngày (F8) =====
// Mỗi cặp chữ/nền đã kiểm tương phản theo Q7 (chữ thường ≥ 4,5:1; chữ quan trọng ≥ 7:1).
// Màu đèn báo theo R121 Table 1: xanh lá = đang hoạt động (xi-nhan, đèn cốt, READY),
// xanh dương = đèn pha, vàng hổ phách = lưu ý (pin yếu), đỏ = nguy hiểm (cửa mở khi chạy).

@Immutable
data class DashColors(
    val bgTop: Color,       // nền: màu giữa (quầng sáng)
    val bgBottom: Color,    // nền: màu mép
    val card: Color,        // khối "kính" trong suốt
    val cardEdge: Color,    // viền khối
    val text: Color,        // chữ chính (số tốc độ…)
    val dim: Color,         // chữ phụ (đơn vị, nhãn)
    val faint: Color,       // chữ của mục không hoạt động (P R N chưa vào)
    val track: Color,       // nền cung đồng hồ
    val speedArc: Color,    // cung tốc độ
    val rpmArc: Color,      // cung vòng quay
    val green: Color,
    val blue: Color,
    val amber: Color,
    val red: Color
)

// Ban đêm: nền xanh đen, khối kính sáng nhẹ
val NightColors = DashColors(
    bgTop = Color(0xFF1A2846), bgBottom = Color(0xFF090E1C),
    card = Color.White.copy(alpha = 0.055f), cardEdge = Color.White.copy(alpha = 0.13f),
    text = Color(0xFFF2F5FA), dim = Color(0xFF9AA7BD), faint = Color(0xFF5C6A82),
    track = Color.White.copy(alpha = 0.10f),
    speedArc = Color(0xFF4DA3FF), rpmArc = Color(0xFF9C8CFF),
    green = Color(0xFF3DDC84), blue = Color(0xFF4DA3FF), amber = Color(0xFFFFB020), red = Color(0xFFFF7A7C)
)

// Ban ngày: nền sáng, chữ tối; màu đèn báo đậm hơn để vẫn đủ tương phản trên nền sáng
val DayColors = DashColors(
    bgTop = Color(0xFFFFFFFF), bgBottom = Color(0xFFDDE4EE),
    card = Color.White.copy(alpha = 0.70f), cardEdge = Color.Black.copy(alpha = 0.10f),
    text = Color(0xFF0E1626), dim = Color(0xFF4A5568), faint = Color(0xFF9AA3B2),
    track = Color.Black.copy(alpha = 0.08f),
    speedArc = Color(0xFF1D63BF), rpmArc = Color(0xFF5B45D6),
    green = Color(0xFF127A3C), blue = Color(0xFF1D63BF), amber = Color(0xFF9E5200), red = Color(0xFFC62828)
)

// "Biến dùng chung" cho cả cây giao diện: hàm vẽ nào cũng lấy được bảng màu hiện tại
// mà không phải truyền tham số qua từng tầng. Mặc định là ban đêm.
val LocalDash = staticCompositionLocalOf { NightColors }

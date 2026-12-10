package vn.edu.hust.canhmi

// ===== Hình học ký hiệu đèn cốt / đèn pha (Q1) =====
// Theo UNECE R121 Table 1 mục 2 và 3: thân đèn hình chữ D bên phải, 5 tia bên trái
// (chú thích 13 cho dùng 4 hoặc 5 tia). Đèn pha: tia nằm ngang. Đèn cốt: tia chếch xuống ra ngoài.
// Toạ độ trên lưới 24×24, gốc ở góc trên-trái, y hướng xuống. Tách khỏi phần vẽ để unit test được.

// Một tia: từ (x1, y1) phía thân đèn tới (x2, y2) phía ngoài
data class BeamRay(val x1: Float, val y1: Float, val x2: Float, val y2: Float)

const val BEAM_RAY_COUNT = 5
const val LAMP_TOP = 6f             // thân đèn cao từ LAMP_TOP tới LAMP_BOTTOM
const val LAMP_BOTTOM = 18f
const val LAMP_LEFT = 10f           // mép trái thân đèn; tia phải dừng trước mép này

private const val RAY_INNER_X = 8f  // đầu tia phía thân đèn
private const val RAY_OUTER_X = 1.5f
private const val RAY_FIRST_Y = 7f  // tia trên cùng
private const val RAY_STEP_Y = 2.5f // khoảng cách hai tia liền nhau
private const val DIPPED_DROP_Y = 2.4f  // đèn cốt: đầu ngoài thấp hơn đầu trong chừng này

// dipped = true: đèn cốt (tia chếch xuống); false: đèn pha (tia ngang)
fun beamRays(dipped: Boolean): List<BeamRay> = List(BEAM_RAY_COUNT) { i ->
    val y = RAY_FIRST_Y + i * RAY_STEP_Y
    BeamRay(RAY_INNER_X, y, RAY_OUTER_X, if (dipped) y + DIPPED_DROP_Y else y)
}

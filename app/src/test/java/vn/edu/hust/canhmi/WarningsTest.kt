package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test cho dải cảnh báo (A5): warningsOf (trạng thái xe → cảnh báo) và WarningRotator (4 quy tắc).
// Thời gian truyền vào bằng tay → kiểm luân phiên 3 s mà không phải chờ thật (T2 trong đề xuất).
class WarningsTest {

    // ----- dữ liệu dựng sẵn -----
    private fun car(vararg signals: Pair<String, Any?>, connected: Boolean = true,
                    ecu: Map<String, String> = emptyMap()) =
        VehicleState(connected = connected, signals = mapOf(*signals), ecu = ecu)

    private val noLock = LockUi()
    private fun amber(id: String) = Warning(id, WarnLevel.AMBER, "vàng $id")
    private val red = Warning("door", WarnLevel.RED, "Cửa trước trái đang mở")

    // ===== Phần 1: warningsOf =====

    @Test
    fun warning_tu_ecu1_thanh_canh_bao_do_kem_ten_cua() {
        val w = warningsOf(car("DoorWarnLevel" to "Warning", "DoorFL" to 1.0, "DoorRR" to 1.0, "DoorFR" to 0.0), noLock)
        assertEquals(1, w.size)
        assertEquals(WarnLevel.RED, w[0].level)
        assertEquals("Cửa trước trái, sau phải đang mở", w[0].text)
    }

    @Test
    fun reminder_unknown_sna_null_khong_hien_do() {
        for (level in listOf("Reminder", "Unknown", "SNA", null, "Off")) {
            val w = warningsOf(car("DoorWarnLevel" to level, "DoorFL" to 1.0), noLock)
            assertTrue("DoorWarnLevel=$level không được ra cảnh báo", w.none { it.level == WarnLevel.RED })
        }
    }

    @Test
    fun mat_ket_noi_chi_con_canh_bao_mat_ket_noi_muc_vang() {
        // Gói cuối trước khi mất kết nối còn ghi Warning + pin yếu, nhưng không còn tin được
        val w = warningsOf(car("DoorWarnLevel" to "Warning", "DoorFL" to 1.0, "LowBattWarn" to 1.0, connected = false), noLock)
        assertEquals(listOf("link"), w.map { it.id })
        assertEquals(WarnLevel.AMBER, w[0].level)
    }

    @Test
    fun pin_yeu_kem_phan_tram_va_moi_ecu_timeout_mot_canh_bao() {
        val w = warningsOf(
            car("LowBattWarn" to 1.0, "Soc_pct" to 18.4,
                ecu = mapOf("ECU3_Body" to "timeout", "ECU1_VCU" to "ok", "ECU2_Pedal" to "timeout")),
            noLock
        )
        assertEquals(listOf("battery", "ecu:ECU2_Pedal", "ecu:ECU3_Body"), w.map { it.id })
        assertEquals("Pin yếu — 18 %", w[0].text)
        assertEquals("Mất tín hiệu ECU3 (thân xe)", w[2].text)
    }

    @Test
    fun khoa_loi_thanh_canh_bao_vang_het_thong_bao_thi_mat() {
        val on = warningsOf(car(), LockUi(message = "Không mở được khi xe đang chạy"))
        assertEquals(listOf("lock"), on.map { it.id })
        assertEquals("Không mở được khi xe đang chạy", on[0].text)
        assertTrue(warningsOf(car(), LockUi(pending = true)).isEmpty())   // đang xử lý: không phải lỗi
    }

    @Test
    fun mo_ca_4_cua_thi_dung_cau_ngan() {
        val w = warningsOf(
            car("DoorWarnLevel" to "Warning", "DoorFL" to 1.0, "DoorFR" to 1.0, "DoorRL" to 1.0, "DoorRR" to 1.0), noLock
        )
        assertEquals("Cả 4 cửa đang mở", w[0].text)
    }

    @Test
    fun moi_cau_deu_vua_mot_dong_cua_dai() {
        // Ở chữ 25 sp, dải trên SM-A576B chứa khoảng 50 ký tự (đã trừ chỗ cho số đếm); lấy 48 để có dư.
        // Câu dài hơn sẽ bị cắt thành "…" → kiểm ở đây, không đợi tới lúc nhìn màn hình.
        val maxChars = 48
        val doors = listOf("DoorFL", "DoorFR", "DoorRL", "DoorRR")
        val texts = mutableListOf<String>()
        for (mask in 0..15) {            // mọi tổ hợp 4 cửa
            val s = doors.mapIndexed { i, d -> d to (if (mask shr i and 1 == 1) 1.0 else 0.0) }
            texts += warningsOf(car("DoorWarnLevel" to "Warning", *s.toTypedArray()), noLock).map { it.text }
        }
        val allLost = listOf("ECU1_VCU", "ECU2_Pedal", "ECU3_Body").associateWith { "timeout" }
        texts += warningsOf(car("LowBattWarn" to 1.0, "Soc_pct" to 18.0, ecu = allLost), noLock).map { it.text }
        texts += warningsOf(car(connected = false), noLock).map { it.text }
        // Ba thông báo lỗi của LockController
        texts += listOf("Khoá không phản hồi", "Không mở được khi xe đang chạy", "Không gửi được lệnh: chưa kết nối gateway")
        for (t in texts) assertTrue("Câu quá dài (${t.length} ký tự): $t", t.length <= maxChars)
    }

    // ===== Phần 2: WarningRotator =====

    @Test
    fun khong_co_canh_bao_thi_dai_trong() {
        val s = WarningRotator().onUpdate(emptyList(), 0)
        assertNull(s.text)
        assertNull(s.level)
    }

    @Test
    fun mot_canh_bao_vang_thi_giu_nguyen_khong_co_so_dem() {
        val r = WarningRotator()
        assertEquals("vàng A", r.onUpdate(listOf(amber("A")), 0).text)
        val s = r.onUpdate(listOf(amber("A")), 10_000)
        assertEquals("vàng A", s.text)
        assertNull(s.counter)                                  // không hiện "1/1"
    }

    @Test
    fun qt3_luan_phien_doi_dung_3000_ms_va_dem_k_tren_n() {
        val r = WarningRotator()
        val ab = listOf(amber("A"), amber("B"))
        r.onUpdate(listOf(amber("A")), 0)
        assertEquals(StripUi("vàng A", WarnLevel.AMBER, "1/2"), r.onUpdate(ab, 1000))
        assertEquals("vàng A", r.onUpdate(ab, 2999).text)      // chưa đủ 3 s
        assertEquals(StripUi("vàng B", WarnLevel.AMBER, "2/2"), r.onUpdate(ab, 3000))
        assertEquals("vàng B", r.onUpdate(ab, 5999).text)
        assertEquals("vàng A", r.onUpdate(ab, 6000).text)      // quay vòng
    }

    @Test
    fun vang_moi_khong_ngat_vang_dang_hien_ma_vao_luot_ke_tiep() {
        val r = WarningRotator()
        r.onUpdate(listOf(amber("A"), amber("B")), 0)          // A hiện, B chờ
        val abc = listOf(amber("A"), amber("B"), amber("C"))
        assertEquals("vàng A", r.onUpdate(abc, 500).text)      // C mới tới: A vẫn hiện
        assertEquals("vàng C", r.onUpdate(abc, 3000).text)     // C (mới nhất) được hiện trước B
        assertEquals("vàng B", r.onUpdate(abc, 6000).text)
    }

    @Test
    fun qt1_qt2_do_ngat_ngay_va_bao_so_vang_dang_cho() {
        val r = WarningRotator()
        r.onUpdate(listOf(amber("A")), 0)
        val s = r.onUpdate(listOf(amber("A"), amber("B"), red), 100)   // vàng mới hiện 0,1 s cũng bị ngắt
        assertEquals(StripUi("Cửa trước trái đang mở", WarnLevel.RED, "+2"), s)
        // Đỏ giữ nguyên bao lâu cũng được, không luân phiên
        assertEquals(WarnLevel.RED, r.onUpdate(listOf(amber("A"), amber("B"), red), 20_000).level)
    }

    @Test
    fun do_tat_thi_hien_lai_vang_bi_che_va_dem_lai_3_s() {
        val r = WarningRotator()
        val ab = listOf(amber("A"), amber("B"))
        r.onUpdate(ab, 0)                                      // A hiện từ 0
        r.onUpdate(ab + red, 2900)                             // đỏ che A khi A mới hiện 2,9 s
        assertEquals("vàng A", r.onUpdate(ab, 8000).text)      // đỏ tắt → A hiện lại
        assertEquals("vàng A", r.onUpdate(ab, 10_999).text)    // đếm lại 3 s từ 8000
        assertEquals("vàng B", r.onUpdate(ab, 11_000).text)
    }

    @Test
    fun qt4_cai_dang_hien_tat_thi_sang_cai_ke_ngay() {
        val r = WarningRotator()
        r.onUpdate(listOf(amber("A"), amber("B"), amber("C")), 0)       // hàng A, B, C; A hiện
        val s = r.onUpdate(listOf(amber("B"), amber("C")), 1200)        // A tắt khi chưa hết lượt
        assertEquals(StripUi("vàng B", WarnLevel.AMBER, "1/2"), s)
        assertEquals("vàng B", r.onUpdate(listOf(amber("B"), amber("C")), 4199).text)  // B được đủ 3 s
        assertEquals("vàng C", r.onUpdate(listOf(amber("B"), amber("C")), 4200).text)
    }

    @Test
    fun qt4_cai_dang_cho_tat_thi_bi_bo_khoi_hang() {
        val r = WarningRotator()
        r.onUpdate(listOf(amber("A"), amber("B"), amber("C")), 0)
        val s = r.onUpdate(listOf(amber("A"), amber("C")), 1000)        // B (đang chờ) tắt
        assertEquals(StripUi("vàng A", WarnLevel.AMBER, "1/2"), s)
    }

    @Test
    fun het_moi_canh_bao_thi_trong_roi_vang_moi_hien_ngay() {
        val r = WarningRotator()
        r.onUpdate(listOf(amber("A")), 0)
        assertNull(r.onUpdate(emptyList(), 1000).text)
        assertEquals("vàng B", r.onUpdate(listOf(amber("B")), 1050).text)
    }

    @Test
    fun chu_tren_dai_cap_nhat_theo_canh_bao_moi_nhat_cung_id() {
        // Thêm một cửa mở: vẫn là cảnh báo "door", chữ phải đổi theo
        val r = WarningRotator()
        r.onUpdate(listOf(red), 0)
        val more = Warning("door", WarnLevel.RED, "Cửa trước trái, sau phải đang mở")
        assertEquals("Cửa trước trái, sau phải đang mở", r.onUpdate(listOf(more), 50).text)
    }

    @Test
    fun ca_chuoi_tu_xe_den_dai_theo_dong_thoi_gian_phan_2() {
        // Dòng thời gian đã giảng ở phần 2 (dùng ECU2: mất ECU3 thì cửa thành "không có dữ liệu", không thể có Warning)
        // pin yếu → mất ECU2 → cửa mở khi chạy → đóng cửa → ECU2 trở lại
        val r = WarningRotator()
        fun at(t: Long, vararg s: Pair<String, Any?>, ecu2: String = "ok") =
            r.onUpdate(warningsOf(car(*s, ecu = mapOf("ECU2_Pedal" to ecu2)), noLock), t)

        val pin = arrayOf<Pair<String, Any?>>("LowBattWarn" to 1.0, "Soc_pct" to 18.0)
        assertEquals("Pin yếu — 18 %", at(0, *pin).text)
        assertEquals(StripUi("Pin yếu — 18 %", WarnLevel.AMBER, "1/2"), at(1000, *pin, ecu2 = "timeout"))
        assertEquals("Mất tín hiệu ECU2 (bàn đạp)", at(3000, *pin, ecu2 = "timeout").text)
        val door = at(4000, *pin, "DoorWarnLevel" to "Warning", "DoorFL" to 1.0, ecu2 = "timeout")
        assertEquals(StripUi("Cửa trước trái đang mở", WarnLevel.RED, "+2"), door)
        assertEquals("Mất tín hiệu ECU2 (bàn đạp)", at(9000, *pin, ecu2 = "timeout").text)
        assertEquals(StripUi("Pin yếu — 18 %", WarnLevel.AMBER, null), at(10_000, *pin))
    }
}

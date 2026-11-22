package vn.edu.hust.canhmi

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test cho LockController — chạy trên máy tính, thời gian là số truyền vào (không chờ thật)
class LockControllerTest {

    // Dựng trạng thái xe giống SignalTable tạo ra: số là Double, tên là String
    private fun car(
        echo: Double? = null,
        result: String? = null,
        lock: String = "Unlocked",
        connected: Boolean = true
    ) = VehicleState(
        connected = connected,
        signals = mapOf("LockCmdCounterEcho" to echo, "LockCmdResult" to result, "LockState" to lock)
    )

    // Lấy một trường trong gói JSON dưới dạng chữ
    private fun field(json: String, key: String) =
        Json.parseToJsonElement(json).jsonObject[key]!!.jsonPrimitive.content

    @Test
    fun bam_khoa_gui_dung_goi_lenh_va_hien_dang_xu_ly() {
        val c = LockController()
        val json = c.onPress(wantLocked = true, vehicle = car(), nowMs = 0)!!
        assertEquals("1", field(json, "version"))
        assertEquals("LockCommand", field(json, "cmd"))
        assertEquals("lock", field(json, "value"))
        assertEquals("1", field(json, "cmd_seq"))
        assertTrue(c.ui.pending)
    }

    @Test
    fun ECU3_tra_Done_thi_het_cho_khong_bao_loi() {
        val c = LockController()
        c.onPress(true, car(), 0)
        c.onUpdate(car(echo = 1.0, result = "Done", lock = "Locked"), 120)
        assertFalse(c.ui.pending)
        assertNull(c.ui.message)
    }

    @Test
    fun AlreadyInState_xu_ly_nhu_Done() {
        val c = LockController()
        c.onPress(true, car(lock = "Locked"), 0)
        c.onUpdate(car(echo = 1.0, result = "AlreadyInState", lock = "Locked"), 120)
        assertFalse(c.ui.pending)
        assertNull(c.ui.message)
    }

    @Test
    fun Rejected_thi_bao_khong_mo_duoc() {
        val c = LockController()
        val json = c.onPress(false, car(lock = "Locked"), 0)!!
        assertEquals("unlock", field(json, "value"))
        c.onUpdate(car(echo = 1.0, result = "Rejected", lock = "Locked"), 120)
        assertFalse(c.ui.pending)
        assertEquals("Không mở được khi xe đang chạy", c.ui.message)
    }

    @Test
    fun dung_1s_van_cho_qua_1s_thi_bao_khong_phan_hoi() {   // test biên của timeout
        val c = LockController()
        c.onPress(true, car(), 0)
        c.onUpdate(car(), 1000)                       // đúng 1,0 s: vẫn chờ
        assertTrue(c.ui.pending)
        c.onUpdate(car(), 1001)                       // quá 1,0 s
        assertFalse(c.ui.pending)
        assertEquals("Khoá không phản hồi", c.ui.message)
    }

    @Test
    fun echo_cu_trung_bo_dem_thi_bo_qua_so_do() {
        val c = LockController()
        // ECU3 đang báo echo = 1 từ lần trước (ví dụ app vừa khởi động lại)
        val json = c.onPress(true, car(echo = 1.0, result = "Done"), 0)!!
        assertEquals("2", field(json, "cmd_seq"))     // bỏ qua số 1
        c.onUpdate(car(echo = 1.0, result = "Done"), 50)
        assertTrue(c.ui.pending)                      // echo cũ không được tính là kết quả
    }

    @Test
    fun bam_tiep_khi_dang_cho_thi_chi_cho_lenh_moi_nhat() {
        val c = LockController()
        c.onPress(true, car(), 0)                     // cmd_seq 1
        c.onPress(false, car(), 200)                  // cmd_seq 2
        c.onUpdate(car(echo = 1.0, result = "Done"), 250)
        assertTrue(c.ui.pending)                      // kết quả lệnh 1 không kết thúc lệnh 2
        c.onUpdate(car(echo = 2.0, result = "Done"), 300)
        assertFalse(c.ui.pending)
    }

    @Test
    fun mat_ket_noi_thi_khong_gui_lenh() {
        val c = LockController()
        assertNull(c.onPress(true, car(connected = false), 0))
        assertFalse(c.ui.pending)
    }

    @Test
    fun mat_ket_noi_khi_dang_cho_thi_huy_lenh() {
        val c = LockController()
        c.onPress(true, car(), 0)
        c.onUpdate(car(connected = false), 300)
        assertFalse(c.ui.pending)
        assertEquals("Khoá không phản hồi", c.ui.message)
    }

    @Test
    fun ket_qua_lenh_ghi_dung_cach_ket_thuc_va_thoi_gian() {   // dùng cho log hiệu năng Q9d
        val c = LockController()
        c.onPress(true, car(), 100)
        c.onUpdate(car(echo = 1.0, result = "Done", lock = "Locked"), 145)
        assertEquals(LockOutcome(cmdSeq = 1, end = LockEnd.DONE, sentAtMs = 100, endAtMs = 145), c.lastOutcome)

        c.onPress(false, car(echo = 1.0, lock = "Locked"), 1000)          // cmd_seq 2
        c.onUpdate(car(echo = 2.0, result = "Rejected", lock = "Locked"), 1030)
        assertEquals(LockEnd.REJECTED, c.lastOutcome!!.end)
        assertEquals(2L, c.lastOutcome!!.cmdSeq)
    }

    @Test
    fun ket_qua_lenh_phan_biet_im_lang_mat_ket_noi_va_da_dung_trang_thai() {
        val a = LockController()
        a.onPress(true, car(), 0)
        a.onUpdate(car(), 1001)
        assertEquals(LockEnd.NO_RESPONSE, a.lastOutcome!!.end)

        val b = LockController()
        b.onPress(true, car(), 0)
        b.onUpdate(car(connected = false), 300)
        assertEquals(LockEnd.LINK_LOST, b.lastOutcome!!.end)

        val d = LockController()
        d.onPress(true, car(lock = "Locked"), 0)
        d.onUpdate(car(echo = 1.0, result = "AlreadyInState", lock = "Locked"), 40)
        assertEquals(LockEnd.ALREADY_IN_STATE, d.lastOutcome!!.end)

        val e = LockController()
        e.onPress(true, car(), 0)
        e.onSendFailed(0)
        assertEquals(LockEnd.SEND_FAILED, e.lastOutcome!!.end)
    }

    @Test
    fun thong_bao_tu_tat_sau_3s() {
        val c = LockController()
        c.onPress(false, car(lock = "Locked"), 0)
        c.onUpdate(car(echo = 1.0, result = "Rejected", lock = "Locked"), 100)
        c.onUpdate(car(echo = 1.0, result = "Rejected", lock = "Locked"), 3100)   // đúng 3 s: còn
        assertEquals("Không mở được khi xe đang chạy", c.ui.message)
        c.onUpdate(car(echo = 1.0, result = "Rejected", lock = "Locked"), 3101)   // quá 3 s: tắt
        assertNull(c.ui.message)
    }
}

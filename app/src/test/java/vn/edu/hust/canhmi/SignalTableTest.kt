package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test cho SignalTable — chạy trên máy tính, thời gian là số truyền vào (không chờ thật)
class SignalTableTest {

    private val eps = 1e-6

    // Dựng một gói JSON giống gateway gửi (spec mục 3.1)
    private fun packet(seq: Long, signals: String, version: Int = 1) =
        """{"version":$version,"seq":$seq,"t_gw_ms":0,"signals":{$signals},"ecu":{"ECU3_Body":"ok"}}"""

    @Test
    fun goi_hop_le_doc_duoc_so_va_ten() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(1, "\"VehicleSpeed\":15.02,\"GearActual\":\"D\""), nowMs = 0)
        assertTrue(t.state.connected)
        assertEquals(15.02, t.state.number("VehicleSpeed")!!, eps)
        assertEquals("D", t.state.text("GearActual"))
        assertEquals("ok", t.state.ecu["ECU3_Body"])
    }

    @Test
    fun gia_tri_null_va_SNA_deu_la_khong_co_du_lieu() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(1, "\"DoorFL\":null,\"LockState\":\"SNA\",\"MotorRpm\":\"SNA\""), nowMs = 0)
        assertNull(t.state.number("DoorFL"))
        assertNull(t.state.text("LockState"))
        assertNull(t.state.number("MotorRpm"))      // "SNA" ở tín hiệu số cũng là không có dữ liệu
        assertNull(t.state.number("KhongCoTinHieuNay"))
    }

    @Test
    fun dung_500ms_van_ket_noi_qua_500ms_thi_mat() {   // test biên của timeout
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(1, "\"VehicleSpeed\":30.0"), nowMs = 1000)
        t.onTick(nowMs = 1500)                        // đúng 500 ms: chưa quá
        assertTrue(t.state.connected)
        t.onTick(nowMs = 1501)                        // quá 500 ms: mất kết nối
        assertFalse(t.state.connected)
        assertNull(t.state.number("VehicleSpeed"))    // tầng trên sẽ hiện "—"
    }

    @Test
    fun co_goi_moi_thi_ket_noi_lai() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(1, "\"VehicleSpeed\":30.0"), nowMs = 0)
        t.onTick(nowMs = 2000)
        assertFalse(t.state.connected)
        t.onPacket(packet(2, "\"VehicleSpeed\":31.0"), nowMs = 2100)
        assertTrue(t.state.connected)
        assertEquals(31.0, t.state.number("VehicleSpeed")!!, eps)
    }

    @Test
    fun chua_nhan_goi_nao_thi_chua_ket_noi() {
        val t = SignalTable(timeoutMs = 500)
        t.onTick(nowMs = 10_000)
        assertFalse(t.state.connected)
        assertNull(t.state.number("VehicleSpeed"))
    }

    @Test
    fun seq_nhay_coc_thi_dem_mat_goi() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(10, ""), nowMs = 0)
        t.onPacket(packet(11, ""), nowMs = 50)        // liền mạch
        t.onPacket(packet(14, ""), nowMs = 100)       // mất 12, 13 → đếm 1 lần
        assertEquals(1, t.state.lostPackets)
    }

    @Test
    fun seq_nho_lai_la_gateway_khoi_dong_lai_khong_tinh_mat() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(5000, ""), nowMs = 0)
        t.onPacket(packet(1, ""), nowMs = 3000)       // gateway vừa khởi động lại
        assertEquals(0, t.state.lostPackets)
        assertEquals(1L, t.state.lastSeq)
    }

    @Test
    fun goi_hong_hoac_sai_version_thi_bo_qua_va_dem() {
        val t = SignalTable(timeoutMs = 500)
        t.onPacket(packet(1, "\"VehicleSpeed\":20.0"), nowMs = 0)
        t.onPacket("day khong phai JSON", nowMs = 10)
        t.onPacket(packet(2, "\"VehicleSpeed\":99.0", version = 2), nowMs = 20)
        assertEquals(2, t.state.badPackets)
        assertEquals(20.0, t.state.number("VehicleSpeed")!!, eps)   // giá trị cũ giữ nguyên
    }
}

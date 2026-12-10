package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test cho DashMapper — quy tắc hiển thị của màn hình A4
class DashMapperTest {

    private fun car(vararg signals: Pair<String, Any?>, connected: Boolean = true,
                    ecu: Map<String, String> = mapOf("ECU3_Body" to "ok")) =
        VehicleState(connected = connected, signals = mapOf(*signals), ecu = ecu)

    @Test
    fun toc_do_lam_tron_thanh_so_nguyen() {
        val d = toDashUi(car("VehicleSpeed" to 42.37))
        assertEquals("42", d.speedText)
        assertEquals(42.37f / SPEED_GAUGE_MAX, d.speedFraction!!, 1e-4f)
    }

    @Test
    fun mat_du_lieu_thi_hien_gach_ngang_va_cung_xam() {
        val d = toDashUi(car("VehicleSpeed" to null, "Soc_pct" to "SNA"))
        assertEquals(NO_DATA, d.speedText)
        assertNull(d.speedFraction)
        assertEquals(NO_DATA, d.socText)
        assertEquals(NO_DATA, d.voltageText)
    }

    @Test
    fun mat_ket_noi_thi_moi_o_gach_ngang_den_tat() {
        val d = toDashUi(car("VehicleSpeed" to 42.0, "TurnLeft" to 1.0, "Headlight" to "LowBeam", connected = false))
        assertEquals(NO_DATA, d.speedText)
        assertFalse(d.turnLeft)
        assertFalse(d.lowBeam)
        assertFalse(d.bodyDataOk)
        assertEquals(LockShown.UNKNOWN, d.lock)
    }

    @Test
    fun vong_quay_khi_lui_lay_tri_tuyet_doi() {
        val d = toDashUi(car("MotorRpm" to -1500.0, "GearActual" to "R"))
        assertEquals("1500", d.rpmText)
        assertEquals("R", d.gear)
    }

    @Test
    fun pin_va_dien_ap_dinh_dang_kieu_viet() {
        val d = toDashUi(car("Soc_pct" to 78.4, "BattVoltage" to 371.8))
        assertEquals("78", d.socText)           // dấu % do màn hình vẽ riêng
        assertEquals("371,8 V", d.voltageText)
    }

    @Test
    fun pin_day_chi_co_ba_chu_so() {
        assertEquals("100", toDashUi(car("Soc_pct" to 100.0)).socText)
        assertEquals("100", toDashUi(car("Soc_pct" to 99.5)).socText)
    }

    @Test
    fun cung_dong_ho_kep_trong_khoang_0_1() {
        val d = toDashUi(car("VehicleSpeed" to 250.0, "MotorRpm" to 20000.0))
        assertEquals(1f, d.speedFraction!!, 0f)
        assertEquals(1f, d.rpmFraction!!, 0f)
    }

    @Test
    fun den_pha_cot_theo_headlight() {
        assertTrue(toDashUi(car("Headlight" to "LowBeam")).lowBeam)
        assertTrue(toDashUi(car("Headlight" to "HighBeam")).highBeam)
        val off = toDashUi(car("Headlight" to "Off"))
        assertFalse(off.lowBeam)
        assertFalse(off.highBeam)
    }

    @Test
    fun cua_mo_dong_va_khong_ro() {
        val d = toDashUi(car("DoorFL" to 1.0, "DoorFR" to 0.0, "DoorRL" to null, "DoorRR" to 0.0))
        assertEquals(true, d.doors.fl)
        assertEquals(false, d.doors.fr)
        assertNull(d.doors.rl)                     // không đoán là đóng
        assertTrue(d.doors.anyOpen)
    }

    @Test
    fun ecu3_timeout_thi_hinh_xe_mo() {
        val d = toDashUi(car("DoorFL" to 0.0, ecu = mapOf("ECU3_Body" to "timeout")))
        assertFalse(d.bodyDataOk)
    }

    @Test
    fun so_khong_hop_le_thi_khong_hien() {
        assertNull(toDashUi(car("GearActual" to "SNA")).gear)
        assertEquals("D", toDashUi(car("GearActual" to "D")).gear)
    }

    @Test
    fun khoa_va_nguon_khoa() {
        val d = toDashUi(car("LockState" to "Locked", "LockSource" to "AutoSpeed"))
        assertEquals(LockShown.LOCKED, d.lock)
        assertEquals("tự khoá theo tốc độ", d.lockSourceText)
        assertEquals(LockShown.UNKNOWN, toDashUi(car("LockState" to "SNA")).lock)
    }

    @Test
    fun ready_va_pin_yeu_chi_sang_khi_bang_1() {
        val d = toDashUi(car("ReadyState" to 1.0, "LowBattWarn" to 0.0, "Brake" to 1.0))
        assertTrue(d.ready)
        assertFalse(d.lowBattery)
        assertTrue(d.braking)
    }
}

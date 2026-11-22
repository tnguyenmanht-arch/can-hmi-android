package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.file.Files

// Unit test cho log hiệu năng (Q9) — chạy trên máy tính
class PerfLogTest {

    // Tách một dòng CSV thành map tên cột → giá trị, để so cho dễ đọc
    private fun cols(line: String): Map<String, String> =
        PERF_CSV_HEADER.split(",").zip(line.split(",")).toMap()

    @Test
    fun goi_tin_ghi_dung_seq_t_gw_va_so_byte() {
        val text = """{"version":1,"seq":309,"t_gw_ms":1793458988482,"signals":{"VehicleSpeed":15.02},"ecu":{}}"""
        val c = cols(PerfCsv.packet(text, monoMs = 1000, wallMs = 1793458988500))
        assertEquals("PKT", c["kind"])
        assertEquals("1000", c["t_mono_ms"])
        assertEquals("1793458988500", c["t_wall_ms"])
        assertEquals("309", c["seq"])
        assertEquals("1793458988482", c["t_gw_ms"])
        assertEquals(text.toByteArray(Charsets.UTF_8).size.toString(), c["bytes"])
    }

    @Test
    fun goi_hong_khong_co_seq_thi_o_de_trong() {
        val c = cols(PerfCsv.packet("day khong phai JSON", monoMs = 5, wallMs = 6))
        assertEquals("", c["seq"])
        assertEquals("", c["t_gw_ms"])
        assertEquals("19", c["bytes"])
    }

    @Test
    fun lenh_khoa_ghi_cmd_seq_va_thoi_gian_khu_hoi() {
        val sent = cols(PerfCsv.lockSent("""{"version":1,"cmd":"LockCommand","value":"lock","cmd_seq":7}""", 100, 200))
        assertEquals("LOCK_SENT", sent["kind"])
        assertEquals("7", sent["cmd_seq"])

        val end = cols(PerfCsv.lockEnd(LockOutcome(7, LockEnd.DONE, sentAtMs = 100, endAtMs = 145), wallMs = 300))
        assertEquals("LOCK_END", end["kind"])
        assertEquals("145", end["t_mono_ms"])
        assertEquals("DONE", end["result"])
        assertEquals("45", end["dt_ms"])
    }

    @Test
    fun mat_va_co_lai_ket_noi() {
        assertEquals("LINK_DOWN", cols(PerfCsv.link(false, 1, 2))["kind"])
        assertEquals("LINK_UP", cols(PerfCsv.link(true, 3, 4))["kind"])
    }

    @Test
    fun ghi_file_co_tieu_de_va_dung_so_dong() {
        val dir = Files.createTempDirectory("perf").toFile()
        val log = PerfLog.open(dir, wallMs = 0)
        val file = log.file!!
        repeat(120) { log.write(PerfCsv.link(it % 2 == 0, it.toLong(), it.toLong())) }
        log.close()

        // Luồng ghi chạy riêng: chờ tối đa 2 s cho file ghi xong
        var lines = file.readLines()
        var tries = 0
        while (lines.size < 121 && tries < 40) {
            Thread.sleep(50)
            lines = file.readLines()
            tries++
        }
        assertEquals(PERF_CSV_HEADER, lines.first())
        assertEquals(121, lines.size)            // 1 dòng tiêu đề + 120 dòng
        assertTrue(file.parentFile!!.name == "perf")
    }

    @Test
    fun khong_co_thu_muc_thi_khong_ghi_va_khong_sap() {
        val log = PerfLog.open(dir = null)
        assertNull(log.file)
        log.write("bat ky")                      // không lỗi
        log.close()
    }
}

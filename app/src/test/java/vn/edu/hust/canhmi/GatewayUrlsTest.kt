package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test cho nextUrlIndex (GatewayUrls.kt) — chọn địa chỉ gateway cho lần nối kế tiếp
class GatewayUrlsTest {

    @Test
    fun that_bai_thi_thu_dia_chi_ke_tiep() {
        assertEquals(1, nextUrlIndex(index = 0, connected = false, count = 2))
    }

    @Test
    fun that_bai_o_dia_chi_cuoi_thi_quay_ve_dau() {
        assertEquals(0, nextUrlIndex(index = 1, connected = false, count = 2))
        assertEquals(0, nextUrlIndex(index = 2, connected = false, count = 3))
    }

    @Test
    fun da_noi_duoc_roi_mat_thi_thu_lai_chinh_dia_chi_do() {
        // vd. gateway khởi động lại: mạng vẫn là mạng cũ, không nhảy sang địa chỉ khác
        assertEquals(1, nextUrlIndex(index = 1, connected = true, count = 2))
        assertEquals(0, nextUrlIndex(index = 0, connected = true, count = 2))
    }

    @Test
    fun mot_dia_chi_thi_luon_la_dia_chi_do() {
        assertEquals(0, nextUrlIndex(index = 0, connected = false, count = 1))
        assertEquals(0, nextUrlIndex(index = 0, connected = true, count = 1))
    }

    @Test
    fun index_lech_van_ra_dia_chi_hop_le() {
        // Phòng danh sách bị rút ngắn hoặc index hỏng: luôn trả 0..count-1
        assertEquals(1, nextUrlIndex(index = 5, connected = true, count = 2))    // 5 mod 2 = 1
        assertEquals(0, nextUrlIndex(index = 5, connected = false, count = 2))
        assertEquals(1, nextUrlIndex(index = -2, connected = false, count = 2))
    }

    @Test
    fun hai_dia_chi_that_bai_lien_tiep_thu_du_ca_hai_roi_quay_vong() {
        // Mô phỏng vòng nối lại: không gateway nào trả lời → 0, 1, 0, 1…
        var i = 0
        val tried = mutableListOf<Int>()
        repeat(4) {
            tried += i
            i = nextUrlIndex(i, connected = false, count = GATEWAY_URLS.size)
        }
        assertEquals(listOf(0, 1, 0, 1), tried)
    }

    @Test
    fun cau_hinh_hotspot_dung_dau_danh_sach() {
        // Demo dùng hotspot Jetson → thử 10.42.0.1 trước; mọi địa chỉ là ws:// cổng 8765
        assertEquals("ws://10.42.0.1:8765", GATEWAY_URLS.first())
        assertTrue(GATEWAY_URLS.all { it.startsWith("ws://") && it.endsWith(":8765") })
    }

    @Test(expected = IllegalArgumentException::class)
    fun danh_sach_rong_bao_loi() {
        nextUrlIndex(index = 0, connected = false, count = 0)
    }
}

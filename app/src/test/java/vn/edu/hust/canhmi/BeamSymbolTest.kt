package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

// Unit test ký hiệu đèn cốt / đèn pha theo UNECE R121 Table 1 mục 2, 3 (Q1)
class BeamSymbolTest {

    @Test
    fun so_tia_la_4_hoac_5_theo_R121() {
        for (dipped in listOf(true, false)) assertTrue(beamRays(dipped).size in 4..5)
    }

    @Test
    fun den_pha_tia_nam_ngang() {
        for (r in beamRays(dipped = false)) assertEquals(r.y1, r.y2, 0f)
    }

    @Test
    fun den_cot_moi_tia_chech_xuong_ra_phia_ngoai() {
        for (r in beamRays(dipped = true)) {
            assertTrue("đầu ngoài phải nằm bên trái", r.x2 < r.x1)
            assertTrue("đầu ngoài phải thấp hơn (y lớn hơn)", r.y2 > r.y1)
        }
    }

    @Test
    fun cac_tia_cach_deu_nhau() {
        for (dipped in listOf(true, false)) {
            val gaps = beamRays(dipped).zipWithNext { a, b -> b.y1 - a.y1 }
            for (g in gaps) assertEquals(gaps.first(), g, 1e-4f)
        }
    }

    @Test
    fun khong_cham_than_den_va_khong_ra_ngoai_luoi_24() {
        for (r in beamRays(true) + beamRays(false)) {
            assertTrue(r.x1 < LAMP_LEFT)
            assertTrue(r.x2 >= 0f && r.y1 >= LAMP_TOP && r.y2 <= 24f)
        }
    }
}

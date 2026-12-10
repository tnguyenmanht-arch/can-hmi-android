"""Unit test cho timing.wall_ms(). Chạy: .venv\\Scripts\\python.exe -m unittest test_timing

Lỗi từng gặp: gateway chạy bằng dịch vụ trên Jetson lấy giờ lúc khởi động, khi chưa đồng bộ NTP,
nên t_gw_ms sai 17,2 giờ suốt buổi (09/12/2026)."""

import sys
import time
import unittest
from unittest import mock

import timing

T0 = 1796836779.0               # giờ Jetson lúc vừa bật máy (chưa đồng bộ)
JUMP = 17.2 * 3600              # NTP chỉnh nhảy chừng này giây


class FakeClock:
    """Thay time.time() và time.perf_counter() trong timing.py, chỉnh tay được."""
    def __init__(self):
        self.wall, self.perf = T0, 100.0

    def run(self, s):           # thời gian trôi bình thường
        self.wall += s
        self.perf += s

    def patch(self):
        return mock.patch.multiple("timing.time", time=lambda: self.wall, perf_counter=lambda: self.perf)


class TestWallMs(unittest.TestCase):
    def test_Linux_theo_kip_khi_NTP_chinh_gio(self):
        c = FakeClock()
        with c.patch():
            wall_ms = timing._make_wall_ms("linux")
            self.assertEqual(wall_ms(), 1796836779000)
            c.run(60)
            c.wall += JUMP      # Jetson có Internet, NTP chỉnh giờ
            self.assertEqual(wall_ms(), int(c.wall * 1000))

    def test_Windows_neo_moc_nen_khong_dinh_buoc_15_6_ms(self):
        c = FakeClock()
        with c.patch():
            wall_ms = timing._make_wall_ms("win32")
            c.perf += 0.005     # trôi 5 ms nhưng time.time() trên Windows chưa kịp nhảy bước
            self.assertEqual(wall_ms(), 1796836779005)

    def test_chon_dung_nhanh_theo_may_dang_chay(self):
        # Đồng hồ giả nhảy 1 giờ SAU khi timing đã nạp: chỉ nhánh Linux đi theo
        real = time.time()
        with mock.patch("timing.time.time", lambda: real + 3600):
            lech = timing.wall_ms() - real * 1000
        self.assertEqual(lech > 1_800_000, sys.platform != "win32")

    def test_tra_so_nguyen_gan_gio_he_thong(self):
        v = timing.wall_ms()
        self.assertIsInstance(v, int)
        self.assertAlmostEqual(v, time.time() * 1000, delta=1000)


if __name__ == "__main__":
    unittest.main()

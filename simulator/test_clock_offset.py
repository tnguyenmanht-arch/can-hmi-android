"""Unit test đo lệch đồng hồ điện thoại − Jetson (clock_offset.py).

Chạy (trong thư mục simulator): .venv\\Scripts\\python.exe -m unittest test_clock_offset -v
Không cần Jetson, điện thoại hay mạng.
"""

import random
import sys
import math
import tempfile
import time
import unittest
from pathlib import Path

from clock_offset import (OffsetLine, OffsetPoint, Sample, best, combine, load_line, parse_ms,
                          parse_slew, sample_remote, save_point)


def ask(true_offset, go, back, t1=1000.0):
    """Giả một lần hỏi: chiều đi go ms, chiều về back ms, máy kia nhanh hơn laptop true_offset ms."""
    return Sample(t1, t1 + go + true_offset, t1 + go + back)


class TestSample(unittest.TestCase):
    def test_diem_giua_RTT_hai_chieu_bang_nhau_thi_dung_tuyet_doi(self):
        s = ask(true_offset=250, go=4, back=4)
        self.assertEqual(s.rtt, 8)
        self.assertAlmostEqual(s.offset, 250)

    def test_hai_chieu_lech_nhau_thi_sai_khong_qua_nua_RTT(self):
        rnd = random.Random(1)
        for _ in range(500):
            s = ask(-37, rnd.uniform(0, 50), rnd.uniform(0, 50))
            self.assertLessEqual(abs(s.offset - (-37)), s.rtt / 2 + 1e-9)

    def test_chon_mau_RTT_nho_nhat(self):
        good = ask(100, 2, 2)
        self.assertIs(best([ask(100, 30, 2), good, ask(100, 2, 60)]), good)

    def test_khong_co_mau_thi_bao_loi(self):
        with self.assertRaises(ValueError):
            best([])

    def test_doc_dong_date(self):
        self.assertEqual(parse_ms("1796874680617\n"), 1796874680617)
        for bad in ("", "1796874680", "1796874680%3N", "date: not found", "179687468061N",
                    "1796876255.2851", "1796876255.", ".285143"):
            self.assertIsNone(parse_ms(bad), bad)

    def test_EPOCHREALTIME_dau_cham_va_dau_phay(self):
        self.assertAlmostEqual(parse_ms("1796876255.285143\r\n"), 1796876255285.143, places=3)   # Android
        self.assertAlmostEqual(parse_ms("1796876241,499680\n"), 1796876241499.680, places=3)     # Jetson
        self.assertAlmostEqual(parse_ms("1796876241.000005"), 1796876241000.005, places=3)        # số 0 đứng đầu


class TestSlew(unittest.TestCase):
    # Số thật đọc trên Jetson 10/12/2026
    def test_so_that_tren_Jetson(self):
        s = parse_slew("8193 -15341034 5\n")
        self.assertAlmostEqual(s.left_ms, -15.341034)
        self.assertEqual(s.tau_s, 128)

    def test_giam_dung_nhu_da_do(self):
        # 12,413 ms → 55,3 s sau đo được 8,064 ms; cùng công thức mũ dùng để tính thời gian chờ
        s = parse_slew("8193 -12413000 5")
        self.assertAlmostEqual(abs(s.left_ms) * math.exp(-55.3 / s.tau_s), 8.064, delta=0.02)
        self.assertAlmostEqual(s.wait_s, 128 * math.log(12.413), places=3)

    def test_con_duoi_1ms_la_yen(self):
        self.assertEqual(parse_slew("8193 999000 5").wait_s, 0)
        self.assertGreater(parse_slew("8193 1001000 5").wait_s, 0)

    def test_don_vi_micro_giay_khi_khong_co_co_NANO(self):
        self.assertAlmostEqual(parse_slew("1 -15341 5").left_ms, -15.341)

    def test_nhan_khong_keo_dan_thi_yen(self):
        self.assertEqual(parse_slew("64 -15341034 5").wait_s, 0)

    def test_sai_dang_thi_None(self):
        for bad in ("", "python3: not found", "8193 5"):
            self.assertIsNone(parse_slew(bad), bad)


class TestCombine(unittest.TestCase):
    def test_dau_la_dien_thoai_tru_Jetson(self):
        # Điện thoại nhanh hơn laptop 300, Jetson nhanh hơn laptop 50 → điện thoại nhanh hơn Jetson 250
        p = combine([ask(300, 3, 3)], [ask(50, 2, 2)])
        self.assertAlmostEqual(p.offset_ms, 250)
        self.assertAlmostEqual(p.err_ms, 3 + 2 + 1)      # nửa RTT mỗi bên + 1 ms làm tròn

    def test_dong_ho_laptop_sai_gio_khong_anh_huong(self):
        # Laptop sai thêm 1 triệu ms: cả hai lệch so với laptop đều đổi, hiệu không đổi
        a = combine([ask(300, 3, 3)], [ask(50, 2, 2)])
        b = combine([ask(300 + 1e6, 3, 3)], [ask(50 + 1e6, 2, 2)])
        self.assertAlmostEqual(a.offset_ms, b.offset_ms)

    def test_thoi_diem_tinh_theo_gio_Jetson(self):
        j = ask(50, 2, 2, t1=5000)
        self.assertEqual(combine([ask(300, 3, 3)], [j]).t_ms, j.remote)


class TestOffsetLine(unittest.TestCase):
    T0 = 1796870000000

    def line(self, o1, o2, minutes=20, err=5):
        return OffsetLine([OffsetPoint(self.T0, o1, err), OffsetPoint(self.T0 + minutes * 60000, o2, err)])

    def test_mot_diem_la_hang_so(self):
        ln = OffsetLine([OffsetPoint(self.T0, 250, 5)])
        self.assertEqual(ln.at(self.T0 - 1e6), 250)
        self.assertEqual(ln.at(self.T0 + 1e6), 250)
        self.assertEqual(ln.drift_ppm, 0)
        self.assertIsNone(ln.warning())

    def test_noi_thang_truoc_sau(self):
        ln = self.line(250, 274)
        self.assertAlmostEqual(ln.at(self.T0), 250)
        self.assertAlmostEqual(ln.at(self.T0 + 10 * 60000), 262)
        self.assertAlmostEqual(ln.at(self.T0 + 20 * 60000), 274)
        self.assertAlmostEqual(ln.drift_ppm, 20)         # 24 ms / 1200 s

    def test_thu_tu_file_khong_quan_trong(self):
        a = OffsetPoint(self.T0, 250, 5)
        b = OffsetPoint(self.T0 + 60000, 260, 5)
        self.assertEqual(OffsetLine([b, a]).at(self.T0 + 30000), OffsetLine([a, b]).at(self.T0 + 30000))

    def test_troi_thach_anh_binh_thuong_khong_canh_bao(self):
        self.assertIsNone(self.line(250, 250 + 48).warning())    # 40 ppm trong 20 phút

    def test_NTP_nhay_gio_thi_canh_bao(self):
        self.assertIn("NTP", self.line(250, 250 + 900).warning())   # 750 ppm

    def test_chenh_nho_hon_sai_so_do_thi_khong_canh_bao(self):
        # Hai lần đo cách nhau 30 s, lệch 8 ms = 267 ppm nhưng vẫn trong sai số ±5 ±5
        self.assertIsNone(self.line(250, 258, minutes=0.5).warning())

    def test_khong_co_diem_thi_bao_loi(self):
        with self.assertRaises(ValueError):
            OffsetLine([])

    def test_ghi_doc_file(self):
        with tempfile.TemporaryDirectory() as d:
            p1, p2 = Path(d) / "truoc.json", Path(d) / "sau.json"
            save_point(p1, OffsetPoint(self.T0, 250.5, 4.0))
            save_point(p2, OffsetPoint(self.T0 + 600000, 256.5, 6.0))
            ln = load_line([p1, p2])
        self.assertAlmostEqual(ln.at(self.T0 + 300000), 253.5)
        self.assertEqual(ln.err_ms, 6.0)

    def test_ca_quy_trinh_bu_troi_sai_khong_qua_sai_so_bao(self):
        # Điện thoại nhanh 250 ms và trôi 40 ppm so với Jetson; mạng nhiễu 2–30 ms mỗi chiều
        rnd = random.Random(7)
        true = lambda t: 250 + 40e-6 * (t - self.T0)

        def point(t):
            jet = [ask(50, rnd.uniform(2, 30), rnd.uniform(2, 30), t1=t - 50) for _ in range(40)]
            ph = [ask(50 + true(t), rnd.uniform(2, 30), rnd.uniform(2, 30), t1=t - 50) for _ in range(40)]
            return combine(ph, jet)

        ln = OffsetLine([point(self.T0), point(self.T0 + 20 * 60000)])
        for k in range(21):
            t = self.T0 + k * 60000
            self.assertLessEqual(abs(ln.at(t) - true(t)), ln.err_ms + 0.1)


class TestPhienThat(unittest.TestCase):
    """Chạy một tiến trình Python giả làm máy kia (nhận dòng → trả giờ), không cần ssh/adb."""

    def fake(self, body):
        return [sys.executable, "-u", "-c", body]

    def test_mot_phien_nhieu_mau(self):
        # Máy kia chạy nhanh hơn 1 giờ
        body = "import sys,time\nfor _ in sys.stdin: print(int((time.time()+3600)*1000), flush=True)"
        before = time.time() * 1000
        s = sample_remote(self.fake(body), n=10, gap_s=0)
        self.assertEqual(len(s), 10)
        self.assertLess(abs(best(s).remote - 3600e3 - before), 5000)
        self.assertTrue(all(x.rtt >= 0 for x in s))

    def test_may_kia_tra_chu_la_thi_bao_ro(self):
        with self.assertRaisesRegex(RuntimeError, "khong co lenh date"):
            sample_remote(self.fake("print('khong co lenh date', flush=True); input()"), n=2)

    def test_khong_ket_noi_duoc_thi_bao_ly_do(self):
        with self.assertRaisesRegex(RuntimeError, "Permission denied"):
            sample_remote(self.fake("import sys; sys.stderr.write('Permission denied'); sys.exit(255)"), n=2)

    def test_may_kia_treo_thi_khong_cho_mai(self):
        t = time.time()
        with self.assertRaises(RuntimeError):
            sample_remote(self.fake("import time; time.sleep(30)"), n=2, timeout_s=1)
        self.assertLess(time.time() - t, 10)


if __name__ == "__main__":
    unittest.main()

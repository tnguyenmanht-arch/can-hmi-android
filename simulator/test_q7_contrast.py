"""Unit test cho q7_contrast.py. Chạy: .venv\\Scripts\\python.exe -m unittest test_q7_contrast"""

import struct
import unittest
import zlib

import q7_contrast as q


def png(w, h, px, filt=0):
    """Tạo PNG RGBA từ hàm px(x, y) → (r, g, b); dùng kiểu lọc filt cho mọi dòng."""
    raw, prev = b"", bytes(w * 4)
    for y in range(h):
        cur = b"".join(bytes((*px(x, y), 255)) for x in range(w))
        out = bytearray()
        for i, v in enumerate(cur):
            a = cur[i - 4] if i >= 4 else 0
            b, c = prev[i], (prev[i - 4] if i >= 4 else 0)
            p = a + b - c
            paeth = min((a, b, c), key=lambda t: abs(p - t))
            out.append((v - (0, a, b, (a + b) // 2, paeth)[filt]) & 255)
        raw += bytes([filt]) + bytes(out)
        prev = cur

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class TestWcag(unittest.TestCase):
    def test_gia_tri_chuan(self):
        self.assertAlmostEqual(q.contrast((0, 0, 0), (255, 255, 255)), 21)
        self.assertAlmostEqual(q.contrast((255, 255, 255), (0, 0, 0)), 21)       # không phụ thuộc thứ tự
        self.assertAlmostEqual(q.contrast((0x76, 0x76, 0x76), (255, 255, 255)), 4.54, places=2)   # ví dụ quen của WCAG
        self.assertAlmostEqual(q.contrast((9, 9, 9), (9, 9, 9)), 1)

    def test_phu_mau(self):
        self.assertEqual(q.blend((255, 0, 0), 0.16, (0, 0, 100)), (41, 0, 84))


class TestPng(unittest.TestCase):
    def test_doc_dung_moi_kieu_loc(self):
        def px(x, y):
            return ((x * 37 + y * 11) % 256, (x * 5 + y * 91) % 256, (x * y) % 256)
        for f in range(5):
            img = q.Image(png(9, 7, px, f))
            self.assertEqual([img.px(x, y) for y in range(7) for x in range(9)],
                             [px(x, y) for y in range(7) for x in range(9)], f"kiểu lọc {f}")

    def test_khong_phai_png(self):
        with self.assertRaises(ValueError):
            q.Image(b"GIF89a")


class TestMeasure(unittest.TestCase):
    def test_lay_nen_sang_nhat_ban_dem_va_bo_vien_rang_cua(self):
        # Nền tối sáng dần sang phải (20 → 39), chữ trắng ở giữa có viền răng cưa xám
        def px(x, y):
            if 18 <= x < 22 and 8 <= y < 22:
                return (240, 240, 240)
            if 17 <= x < 23 and 7 <= y < 23:
                return (130, 130, 130)
            return (20 + x // 2,) * 3
        m = q.measure(q.Image(png(40, 30, px)), (8, 6, 32, 24))
        self.assertEqual(m.ink, (240, 240, 240))
        self.assertEqual(m.bg, (20 + 37 // 2,) * 3)     # điểm nền sáng nhất trong khung đã nới, không phải viền xám

    def test_ban_ngay_lay_nen_toi_nhat(self):
        def px(x, y):
            return (10, 10, 10) if 18 <= x < 22 and 8 <= y < 22 else (255 - x // 2,) * 3
        m = q.measure(q.Image(png(40, 30, px)), (8, 6, 32, 24))
        self.assertEqual(m.bg, (255 - 37 // 2,) * 3)

    def test_khong_co_chu(self):
        self.assertIsNone(q.measure(q.Image(png(40, 30, lambda x, y: (30, 30, 30))), (8, 6, 32, 24)))


class TestParse(unittest.TestCase):
    def test_doc_uiautomator_kem_dong_rac_cuoi(self):
        xml = ("<?xml version='1.0' encoding='UTF-8' standalone='yes' ?><hierarchy><node text=\"\" bounds=\"[0,0][9,9]\">"
               "<node text=\"77 %\" bounds=\"[1698,453][1986,611]\"/></node></hierarchy>UI hierchary dumped to: /dev/tty")
        self.assertEqual(q.parse_xml(xml), [("77 %", (1698, 453, 1986, 611))])

    def test_so_dang_vao_phai_7_so_khac_khong_xet(self):
        self.assertEqual(q.classify("D", "D")[1], 7.0)
        self.assertIsNone(q.classify("P", "D")[1])
        self.assertEqual(q.classify("120", "D")[1], 7.0)
        self.assertEqual(q.classify("km/h", "D")[1], 4.5)


if __name__ == "__main__":
    unittest.main()

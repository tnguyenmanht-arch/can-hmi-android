"""Unit test công cụ phân tích A6: analyze_perf.py (log có đổi mạng) và a6_latency.py (bus → app).

Chạy (trong thư mục simulator): .venv\\Scripts\\python.exe -m unittest test_a6_tools -v
"""

import unittest

import a6_latency as a6
import analyze_perf as ap
from clock_offset import OffsetLine, OffsetPoint
from dbc_util import load_db

T0 = 1796870000000          # giờ Jetson lúc bắt đầu (ms)
MONO0 = 5000.0              # đồng hồ đơn điệu điện thoại lúc đó
OFF = 250                   # điện thoại nhanh hơn Jetson 250 ms


def app_row(kind, t, **kw):
    """Một dòng PerfLog của app, t = ms kể từ T0 (giờ Jetson)."""
    r = dict.fromkeys(("seq", "t_gw_ms", "bytes", "cmd_seq", "result", "dt_ms"), "")
    r.update(kind=kind, t_mono_ms=str(MONO0 + t), t_wall_ms=str(T0 + t + OFF))
    r.update({k: str(v) for k, v in kw.items()})
    return r


def packets(t_start, seq0, n, delay=5, gw_shift=0):
    """n gói cách nhau 50 ms, tới app sau delay ms; gw_shift = đồng hồ gateway sai bao nhiêu ms."""
    return [app_row("PKT", t_start + i * 50 + delay + i % 3, seq=seq0 + i, bytes=530,
                    t_gw_ms=T0 + t_start + i * 50 + gw_shift) for i in range(n)]


def gw_row(kind, t, **kw):
    r = dict.fromkeys(ap_gw_cols, "")
    r.update(kind=kind, t_wall_ms=str(int(T0 + t)), t_mono_ms=f"{t:.3f}")
    r.update({k: str(v) for k, v in kw.items()})
    return r


ap_gw_cols = ("seq", "event", "bytes", "cmd_seq", "counter", "echo", "result")


class TestDoiMangGiuaChung(unittest.TestCase):
    """App: Wi-Fi nhà (gateway dịch vụ, đồng hồ sai 17 giờ) → hotspot (gateway chạy tay) → Wi-Fi nhà."""

    def setUp(self):
        self.app = (packets(0, 50000, 400, gw_shift=-17 * 3600 * 1000)
                    + [app_row("LINK_DOWN", 20500)]
                    + packets(30000, 100, 1200, delay=8)
                    + [app_row("LINK_DOWN", 90500)]
                    + packets(96000, 100 + 1320, 400))
        self.segs = ap.split_segments(self.app)

    def test_tach_dung_ba_doan(self):
        self.assertEqual([len(s) for s in self.segs], [400, 1200, 400])

    def test_Q9b_khong_bi_hong_vi_gop_hai_gateway(self):
        dv, drifts = ap.ipdv_by_segment(self.segs)
        self.assertLess(max(dv), 10)                    # từng đoạn chỉ dao động 0–2 ms
        self.assertEqual(len(drifts), 3)
        gop, _ = ap.ipdv(ap.raw_delays(self.segs))      # cách cũ: gộp chung → sai hàng giờ
        self.assertGreater(max(gop), 1e4)

    def test_goi_mat_luc_doi_mang_khong_tinh_vao_Q9a(self):
        L = ap.loss_stats(self.segs)
        self.assertEqual(L["lost"], 0)
        self.assertEqual(L["outage_lost"], 120)

    def test_lenh_khoa_chi_lay_trong_doan_da_chon(self):
        lock = [app_row("LOCK_SENT", t, cmd_seq=c) for t, c in ((1000, 1), (40000, 2), (97000, 3))]
        rows = ap.rows_in_segments(self.app + lock, [self.segs[1]])
        self.assertEqual([r["cmd_seq"] for r in rows], ["2"])

    def test_log_gateway_chi_lay_trong_doan_da_chon(self):
        gw = [gw_row("SNAP", t, seq=1, event=0) for t in (1000, 40000, 97000)]
        self.assertEqual(len(ap.gw_rows_in_segments(gw, [self.segs[1]])), 1)

    def test_dong_cuoi_bi_cat_cut_khong_lam_sap(self):
        cut = {k: None for k in self.app[0]}
        cut.update(kind="PKT", t_mono_ms="103")         # app bị tắt đột ngột giữa lúc ghi
        self.assertEqual(len(ap.split_segments(self.app + [cut])), 3)

    def test_bang_doan(self):
        self.assertEqual(len(ap.segment_table(self.segs)), 2 + 3)


class TestDongHoDienThoai(unittest.TestCase):
    def test_gio_bi_chinh_giua_chung_thi_phat_hien(self):
        a = packets(0, 1, 600)
        b = packets(30000, 601, 600)
        for r in b:
            r["t_wall_ms"] = str(float(r["t_wall_ms"]) + 800)   # nhảy 800 ms ở giây 30
        jumps = ap.clock_jumps([a + b])
        self.assertEqual(len(jumps), 1)
        self.assertAlmostEqual(jumps[0], 800, delta=5)

    def test_binh_thuong_thi_khong_bao(self):
        self.assertEqual(ap.clock_jumps([packets(0, 1, 1200)]), [])

    def test_troi_thach_anh_15_phut_khong_bao_nham(self):
        p = packets(0, 1, 18000)
        for r in p:
            r["t_wall_ms"] = str(float(r["t_wall_ms"]) + 100e-6 * float(r["t_mono_ms"]))   # 100 ppm = 90 ms
        self.assertEqual(ap.clock_jumps([p]), [])


class TestLenhKhoa(unittest.TestCase):
    def test_Q8b_dem_lenh_dat_va_khong_dat(self):
        rows = []
        for c, res, dt in ((1, "DONE", 40), (2, "REJECTED", 60), (3, "ALREADY_IN_STATE", 1000),
                           (4, "NO_RESPONSE", 1005), (5, "LINK_LOST", 300)):
            rows += [app_row("LOCK_SENT", c * 1000, cmd_seq=c),
                     app_row("LOCK_END", c * 1000 + dt, cmd_seq=c, result=res, dt_ms=dt)]
        rows.append(app_row("LOCK_SENT", 9000, cmd_seq=6))      # bị bấm đè: không có LOCK_END
        self.assertEqual(ap.lock_confirm_stats(rows), {"total": 5, "ok": 3, "overwritten": 1})

    def test_lenh_mat_echo_khong_ghep_nham_voi_lenh_15_so_sau(self):
        gw = []
        for c in range(1, 41):
            gw.append(gw_row("CMD", c * 10000, cmd_seq=c, counter=c % 15))
            if c != 20:
                gw.append(gw_row("ECHO", c * 10000 + 25, echo=c % 15, result="Done"))
        seg = ap.gateway_stats(gw)["ecu_seg"]
        self.assertNotIn(20, seg)
        self.assertEqual(len(seg), 39)
        self.assertTrue(all(abs(v - 25) < 1e-6 for v in seg.values()))


class TestCandump(unittest.TestCase):
    def test_doc_dong(self):
        f = a6.read_candump(["(1796808416.952963) can0 100#6C0B230903000000\n"])
        self.assertEqual(f[0][1:], (0x100, bytes.fromhex("6C0B230903000000")))
        self.assertAlmostEqual(f[0][0], 1796808416952.963, places=2)

    def test_bo_khung_loi_va_dong_hong(self):
        self.assertEqual(a6.read_candump(["(1.0) can0 20000088#0000000000000000", "rac", "(1.0) can0 10"]), [])


def pedal(t, accel_raw, brake=0, gear=3):
    return T0 + t, 0x080, bytes([accel_raw, brake, gear, 0, 0, 0, 0, 0])


def body(t, turn_left):
    return T0 + t, 0x300, bytes([0, turn_left, 0, 0, 0, 0, 0, 0])


class TestLatency(unittest.TestCase):
    def setUp(self):
        self.db = load_db()
        self.snap_t = [10 + 50 * i for i in range(40)]           # gateway gửi mỗi 50 ms
        self.line = OffsetLine([OffsetPoint(T0, OFF, 3)])

    def run_it(self, frames, snaps=None, net=7, drop=(), gw_shift=0):
        """net = trễ mạng ms; drop = seq app không nhận được."""
        snaps = snaps or [(T0 + t, 100 + i) for i, t in enumerate(self.snap_t)]
        arr = {s: (t + net + OFF, t + gw_shift) for t, s in snaps if s not in drop}
        return a6.latencies(a6.signal_changes(self.db, frames), snaps, arr, self.line.at)

    def test_gia_tri_dau_tien_khong_tinh_la_doi(self):
        self.assertEqual(dict(a6.signal_changes(self.db, [pedal(0, 10), pedal(20, 10)])), {})

    def test_ngoai_dai_tinh_nhu_gateway(self):
        # ga 220 và 230 đều ngoài dải → gateway gửi "SNA" cả hai → không phải một lần đổi
        ch = a6.signal_changes(self.db, [pedal(0, 10), pedal(20, 220), pedal(40, 230)])
        self.assertEqual(len(ch["AccelPedal_pct"]), 1)

    def test_tre_bus_app_dung(self):
        # ga đổi ở 120 → gói kế tiếp ở 160 (chờ 40) → mạng 7 → tổng 47
        s, miss = self.run_it([pedal(0, 10), pedal(120, 60)])
        self.assertAlmostEqual(s["AccelPedal_pct"][0][0], 40)
        self.assertAlmostEqual(s["AccelPedal_pct"][0][1], 7)
        self.assertEqual(miss, 0)

    def test_chu_ky_sat_truoc_luc_chup_thi_tinh_goi_sau(self):
        # đổi ở 159,5, gói ở 160: có thể chưa kịp vào → tính gói 210 (thiên về trễ lớn hơn)
        s, _ = self.run_it([pedal(0, 10), pedal(159.5, 60)])
        self.assertAlmostEqual(s["AccelPedal_pct"][0][0], 50.5)

    def test_canh_bao_lay_goi_gui_ngay(self):
        snaps = sorted([(T0 + t, 0) for t in self.snap_t] + [(T0 + 120.9, 0)])
        snaps = [(t, 100 + i) for i, (t, _) in enumerate(snaps)]
        s, _ = self.run_it([body(0, 0), body(120, 1)], snaps)
        self.assertAlmostEqual(s["TurnLeft"][0][0], 0.9, places=3)

    def test_app_khong_nhan_goi_thi_dem_la_mat(self):
        s, miss = self.run_it([pedal(0, 10), pedal(120, 60)], drop=(103,))
        self.assertNotIn("AccelPedal_pct", s)
        self.assertEqual(miss, 1)

    def test_dong_ho_gateway_sai_gio_thi_khong_ghep_bua(self):
        s, _ = self.run_it([pedal(0, 10), pedal(120, 60)], gw_shift=-17 * 3600 * 1000)
        self.assertEqual(dict(s), {})

    def test_doi_truoc_goi_dau_tien_thi_bo(self):
        s, _ = self.run_it([pedal(-100, 10), pedal(-60, 60)])
        self.assertEqual(dict(s), {})

    def test_gateway_khong_chay_thi_bo_mau(self):
        s, miss = self.run_it([pedal(0, 10), pedal(5000, 60)])
        self.assertEqual((dict(s), miss), ({}, 0))

    def test_gio_SNAP_min_duoi_1ms(self):
        real = [T0 + 50.013 * i + 0.4 for i in range(500)]
        rows = [{"kind": "SNAP", "t_wall_ms": str(int(t)), "t_mono_ms": f"{t - T0 + 777:.3f}", "seq": str(i)}
                for i, t in enumerate(real)]
        for (t, _), r in zip(a6.read_snaps(rows), real):
            self.assertLess(abs(t - r), 0.05)

    def test_bao_cao_co_du_muc(self):
        s, miss = self.run_it([pedal(0, 10), body(1, 0), pedal(120, 60), body(130, 1)])
        text = a6.report(s, miss, 1.0, self.line)
        for word in ("Q4a", "Q4b", "M-03", "camera", "AccelPedal_pct", "TurnLeft"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()

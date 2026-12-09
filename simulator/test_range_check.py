"""Unit test kiểm dải DBC của gateway (dbc_util.range_checked) — phát hiện E7 của ĐAKS 09/12.

Chạy (trong thư mục simulator):
  .venv\\Scripts\\python.exe -m unittest test_range_check -v      (Windows)
  .venv/bin/python -m unittest test_range_check -v                 (Jetson)
Chỉ dùng unittest có sẵn của Python, không cần cài thêm. Không mở bus, không mở cổng mạng.
"""

import unittest
from types import SimpleNamespace

import can

from dbc_util import SNA, is_enum, load_db, range_checked, to_json_value
from gateway import Gateway

DB = load_db()


def sig(name):
    """Lấy đối tượng tín hiệu cantools theo tên từ vehicle.dbc."""
    for m in DB.messages:
        for s in m.signals:
            if s.name == name:
                return s
    raise KeyError(name)


def decode_one(msg_name, data, signal_name):
    """Giải mã khung như gateway rồi qua to_json_value + range_checked."""
    m = DB.get_message_by_name(msg_name)
    s = m.get_signal_by_name(signal_name)
    v = m.decode(bytes(data), decode_choices=True)[signal_name]
    return range_checked(s, to_json_value(s, v))


class TestEnumDetect(unittest.TestCase):
    def test_tin_hieu_liet_ke(self):
        for n in ("Gear", "GearActual", "DoorWarnLevel", "Headlight", "LockState", "LockCmdResult"):
            self.assertTrue(is_enum(sig(n)), n)

    def test_tin_hieu_so_co_SNA(self):
        # VAL_ chỉ có "SNA" → vẫn là tín hiệu số, kiểm theo [min, max]
        for n in ("AccelPedal_pct", "VehicleSpeed", "MotorRpm", "Soc_pct", "BattVoltage",
                  "LockCmdCounterEcho"):
            self.assertFalse(is_enum(sig(n)), n)

    def test_tin_hieu_khong_co_VAL(self):
        for n in ("Brake", "DoorFL", "IgnitionOn"):
            self.assertFalse(is_enum(sig(n)), n)


class TestRangeChecked(unittest.TestCase):
    def test_trong_dai(self):
        self.assertEqual(range_checked(sig("AccelPedal_pct"), 30.5), 30.5)
        self.assertEqual(range_checked(sig("VehicleSpeed"), 35.2), 35.2)
        self.assertEqual(range_checked(sig("MotorRpm"), -500), -500)
        self.assertEqual(range_checked(sig("LockCmdCounterEcho"), 14), 14)
        self.assertEqual(range_checked(sig("DoorFL"), 1), 1)

    def test_bien_min_max_la_trong_dai(self):
        cases = [("AccelPedal_pct", 0.0), ("AccelPedal_pct", 100.0),
                 ("VehicleSpeed", 0.0), ("VehicleSpeed", 250.0),
                 ("MotorRpm", -12000), ("MotorRpm", 12000),
                 ("BattVoltage", 0.0), ("BattVoltage", 500.0),
                 ("Soc_pct", 100.0), ("Brake", 0), ("Brake", 1)]
        for name, v in cases:
            self.assertEqual(range_checked(sig(name), v), v, f"{name}={v}")

    def test_ngoai_dai_mot_buoc(self):
        # Sát ngoài biên đúng một bước scale
        cases = [("AccelPedal_pct", 100.5), ("VehicleSpeed", 250.01), ("MotorRpm", 12001),
                 ("MotorRpm", -12001), ("BattVoltage", 500.1), ("Soc_pct", 100.5)]
        for name, v in cases:
            self.assertEqual(range_checked(sig(name), v), SNA, f"{name}={v}")

    def test_ngoai_dai_E7_ga_220(self):
        # E7: ga thô 220 × 0,5 = 110.0 % > 100 → trước đây gateway gửi 110.0
        self.assertEqual(range_checked(sig("AccelPedal_pct"), 110.0), SNA)

    def test_liet_ke_so_khong_co_ten(self):
        # E7: Gear thô 5 nằm trong [0|7] nhưng không có tên trong VAL_ → "SNA"
        for name, v in (("Gear", 4), ("Gear", 5), ("Gear", 6), ("GearActual", 5),
                        ("DoorWarnLevel", 4), ("DoorWarnLevel", 6)):
            self.assertEqual(range_checked(sig(name), v), SNA, f"{name}={v}")

    def test_gia_tri_co_ten_VAL_giu_nguyen(self):
        self.assertEqual(range_checked(sig("AccelPedal_pct"), "SNA"), "SNA")
        self.assertEqual(range_checked(sig("Gear"), "D"), "D")
        self.assertEqual(range_checked(sig("DoorWarnLevel"), "Warning"), "Warning")
        self.assertEqual(range_checked(sig("LockState"), "Locked"), "Locked")

    def test_null_giu_nguyen(self):
        self.assertIsNone(range_checked(sig("VehicleSpeed"), None))

    def test_DBC_khong_ghi_dai_thi_khong_kiem(self):
        # [0|0] trong DBC → cantools đọc min/max = None
        s = SimpleNamespace(minimum=None, maximum=None, choices=None)
        self.assertEqual(range_checked(s, 99999), 99999)


class TestDecodeKhung(unittest.TestCase):
    """Đi đúng đường của gateway: byte trên bus → decode → to_json_value → range_checked."""

    def test_ga(self):
        self.assertEqual(decode_one("Pedal", [60, 0, 3, 0, 0, 0, 0, 0], "AccelPedal_pct"), 30.0)
        self.assertEqual(decode_one("Pedal", [200, 0, 3, 0, 0, 0, 0, 0], "AccelPedal_pct"), 100.0)
        self.assertEqual(decode_one("Pedal", [201, 0, 3, 0, 0, 0, 0, 0], "AccelPedal_pct"), SNA)
        self.assertEqual(decode_one("Pedal", [220, 0, 3, 0, 0, 0, 0, 0], "AccelPedal_pct"), SNA)
        self.assertEqual(decode_one("Pedal", [255, 0, 3, 0, 0, 0, 0, 0], "AccelPedal_pct"), SNA)

    def test_so(self):
        self.assertEqual(decode_one("Pedal", [0, 0, 3, 0, 0, 0, 0, 0], "Gear"), "D")
        self.assertEqual(decode_one("Pedal", [0, 0, 5, 0, 0, 0, 0, 0], "Gear"), SNA)
        self.assertEqual(decode_one("Pedal", [0, 0, 7, 0, 0, 0, 0, 0], "Gear"), SNA)

    def test_toc_do_bien(self):
        # 25000 × 0,01 = 250.00 km/h (biên max) ; 25001 → ngoài dải ; 65535 = SNA trong VAL_
        def speed(raw):
            return decode_one("VehSpeed", [raw & 0xFF, raw >> 8, 0, 0, 3, 0, 0, 0], "VehicleSpeed")
        self.assertEqual(speed(25000), 250.0)
        self.assertEqual(speed(25001), SNA)
        self.assertEqual(speed(65535), SNA)


class TestGatewayOnFrame(unittest.TestCase):
    """Gateway thật (không mở bus/WebSocket): khung vào → ảnh chụp gửi app."""

    def setUp(self):
        self.gw = Gateway(DB, bus=None)

    def feed(self, data):
        self.gw.on_frame(can.Message(arbitration_id=0x080, data=bytes(data), is_extended_id=False))
        signals, ecu = self.gw.snapshot()
        return signals, ecu

    def test_E7_ga_220_so_5(self):
        with self.assertLogs("GATEWAY", "WARNING") as cm:
            for _ in range(3):   # 3 khung lỗi liên tiếp → chỉ 1 dòng log mỗi tín hiệu
                signals, ecu = self.feed([220, 0, 5, 0, 0, 0, 0, 0])
        self.assertEqual(len(cm.output), 2)
        self.assertEqual(signals["AccelPedal_pct"], SNA)
        self.assertEqual(signals["Gear"], SNA)
        self.assertEqual(signals["Brake"], 0)
        self.assertEqual(ecu["ECU2_Pedal"], "ok")   # khung vẫn đến đều → ECU không timeout
        self.assertEqual(self.gw.stats["out_of_range"], 6)   # đếm theo khung × tín hiệu

    def test_ve_hop_le(self):
        with self.assertLogs("GATEWAY", "INFO") as cm:
            self.feed([220, 0, 5, 0, 0, 0, 0, 0])
            signals, _ = self.feed([60, 1, 3, 0, 0, 0, 0, 0])
        self.assertEqual(len(cm.output), 4)   # 2 dòng vào ngoài dải + 2 dòng hết ngoài dải
        self.assertEqual(signals["AccelPedal_pct"], 30.0)
        self.assertEqual(signals["Gear"], "D")
        self.assertEqual(signals["Brake"], 1)
        self.assertEqual(self.gw.out_of_range, {})

    def test_SNA_that_cua_ECU_khong_dem_la_ngoai_dai(self):
        signals, _ = self.feed([255, 0, 7, 0, 0, 0, 0, 0])
        self.assertEqual(signals["AccelPedal_pct"], SNA)
        self.assertEqual(signals["Gear"], SNA)
        self.assertEqual(self.gw.stats["out_of_range"], 0)


if __name__ == "__main__":
    unittest.main()

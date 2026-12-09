"""Hàm dùng chung để đọc vehicle.dbc và mở bus CAN.

Mọi ID, chu kỳ, timeout đều lấy từ DBC, không gõ cứng trong code.
Module này không phụ thuộc phần giả lập nên có thể chép cùng gateway.py lên Jetson.
"""

import math
from pathlib import Path

import can
import cantools

# Đường dẫn mặc định tới bản DBC chép từ repo ĐAKS
DBC_PATH = Path(__file__).resolve().parent / "dbc" / "vehicle.dbc"

# Tên nút gateway trong DBC (BU_)
GATEWAY_NODE = "JETSON_GW"

# Dải ID mà gateway được phép gửi xuống bus (theo CM_ của DBC)
GW_TX_ID_MIN = 0x500
GW_TX_ID_MAX = 0x5FF


def load_db(path=DBC_PATH):
    """Đọc DBC ở chế độ strict để bắt lỗi chồng bit, tràn khung."""
    return cantools.database.load_file(str(path), strict=True)


def msg_attr(db, msg, name):
    """Lấy thuộc tính BA_ của message; không có thì lấy giá trị mặc định BA_DEF_DEF_."""
    attr = msg.dbc.attributes.get(name)
    if attr is not None:
        return attr.value
    definition = db.dbc.attribute_definitions.get(name)
    return definition.default_value if definition is not None else None


def cycle_s(db, msg):
    """Chu kỳ gửi (giây) theo GenMsgCycleTime; 0 hoặc không có thì trả None."""
    ms = msg_attr(db, msg, "GenMsgCycleTime") or 0
    return ms / 1000.0 if ms > 0 else None


def timeout_s(db, msg):
    """Timeout nhận (giây) theo GenMsgTimeoutTime; 0 nghĩa là không giám sát."""
    ms = msg_attr(db, msg, "GenMsgTimeoutTime") or 0
    return ms / 1000.0 if ms > 0 else None


def delay_s(db, msg):
    """Khoảng cách tối thiểu giữa hai lần gửi (GenMsgDelayTime), giây."""
    ms = msg_attr(db, msg, "GenMsgDelayTime") or 0
    return ms / 1000.0


def is_on_change(msg):
    """Message vừa gửi theo chu kỳ vừa gửi ngay khi tín hiệu đổi."""
    return msg.send_type == "CyclicAndOnChange"


def gw_tx_allowed(frame_id):
    """Chỉ cho phép gateway gửi ID trong dải 0x500–0x5FF."""
    return GW_TX_ID_MIN <= frame_id <= GW_TX_ID_MAX


def _decimals(signal):
    """Số chữ số thập phân hợp lý theo hệ số scale, để JSON không có 35.200000000000003."""
    if signal.scale >= 1 and float(signal.scale).is_integer():
        return 0
    return max(0, -math.floor(math.log10(abs(signal.scale))))


def to_json_value(signal, value):
    """Đổi giá trị cantools giải mã sang kiểu JSON.

    Giá trị có tên trong VAL_ (vd. Gear "D", LockState "Locked", "SNA") → chuỗi đúng tên DBC.
    Giá trị số → int hoặc float đã làm tròn theo scale.
    """
    if hasattr(value, "name") and hasattr(value, "value"):  # NamedSignalValue của cantools
        return value.name
    if isinstance(value, float):
        d = _decimals(signal)
        return int(round(value)) if d == 0 else round(value, d)
    return value


SNA = "SNA"


def is_enum(signal):
    """Tín hiệu kiểu liệt kê: bảng VAL_ có ít nhất một tên khác "SNA".

    Vd. Gear (P/R/N/D/SNA), Headlight, LockState → liệt kê: chỉ giá trị có tên mới hợp lệ.
    AccelPedal_pct, VehicleSpeed (VAL_ chỉ có 255/65535 = "SNA") → tín hiệu số: hợp lệ theo [min, max].
    """
    return any(str(name) != SNA for name in (signal.choices or {}).values())


def range_checked(signal, value):
    """Kiểm giá trị (đã qua to_json_value) theo DBC; không hợp lệ thì trả "SNA".

    - None (mất message) và chuỗi tên trong VAL_ ("D", "SNA"…) giữ nguyên.
    - Tín hiệu liệt kê mà nhận số (giá trị thô không có tên, vd. Gear 5) → "SNA".
    - Tín hiệu số ngoài [min, max] của DBC (vd. AccelPedal_pct 110.0, dải [0|100]) → "SNA".
      Biên min, max tính là trong dải. DBC không ghi dải ([0|0], cantools đọc thành None) → không kiểm.
    Lý do: E7 của ĐAKS 09/12 — gateway gửi nguyên 110.0 và 5 cho app.
    """
    if value is None or isinstance(value, str):
        return value
    if is_enum(signal):
        return SNA
    lo, hi = signal.minimum, signal.maximum
    if lo is not None and value < lo:
        return SNA
    if hi is not None and value > hi:
        return SNA
    return value


def open_bus(interface="virtual", channel="sim", **kwargs):
    """Mở bus python-can. Giả lập: interface 'virtual'; trên Jetson: 'socketcan' + 'can0'.

    Với 'virtual', mọi Bus mở cùng channel trong CÙNG một tiến trình thấy khung của nhau
    (không thấy khung chính mình gửi).
    """
    return can.Bus(interface=interface, channel=channel, **kwargs)

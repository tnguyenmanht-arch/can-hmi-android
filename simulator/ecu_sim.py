"""ECU giả gửi khung lên bus CAN ảo (python-can 'virtual'), mã hoá bằng cantools theo vehicle.dbc.

- SimEcu: lớp cơ sở. Tự lấy danh sách message mà nút này gửi, chu kỳ (GenMsgCycleTime),
  kiểu gửi (Cyclic / CyclicAndOnChange) và GenMsgDelayTime từ DBC.
- Ecu2Pedal: đọc "tay chân người lái" (PhysicalInputs) → khung Pedal.
- Ecu1Vcu: nhận Pedal, BodyStatus từ bus, chạy mô hình xe đơn giản → khung VehSpeed, VcuStatus,
  Battery. VcuStatus (DBC 1.0) gồm khoá điện, READY, mất Pedal/BodyStatus và mức cảnh báo cửa;
  tầng 2 (buzzer PA8 + LED PE2 theo DoorWarnLevel) được mô phỏng bằng dòng log.
ECU3 (thân xe, khoá cửa) nằm ở ecu3_sim.py.

Mỗi ECU chạy trong một luồng riêng và mở Bus riêng, nên ECU này nhận được khung của ECU kia
y như trên bus thật.
"""

import logging
import threading
from dataclasses import dataclass, field

import can

from dbc_util import cycle_s, delay_s, is_on_change, open_bus, timeout_s
import timing


@dataclass
class PhysicalInputs:
    """Trạng thái "thế giới thật" mà kịch bản điều khiển: chân ga, phanh, cần số, công tắc cửa...

    ECU đọc các giá trị này như đọc cảm biến/công tắc nối vào chân vi điều khiển.
    """
    accel_pct: float = 0.0         # độ đạp chân ga 0–100 %
    accel_sna: bool = False        # True: giả lập đứt dây biến trở → ECU2 gửi SNA
    brake: int = 0                 # 1 = đang đạp phanh
    gear_lever: str = "P"          # vị trí cần số người lái chọn: P/R/N/D
    doors: dict = field(default_factory=lambda: {"DoorFL": 0, "DoorFR": 0, "DoorRL": 0, "DoorRR": 0})
    turn_left: int = 0             # cần xi-nhan gạt trái
    turn_right: int = 0            # cần xi-nhan gạt phải
    headlight: str = "Off"         # Off / LowBeam / HighBeam (tên theo VAL_ của DBC)
    ignition: bool = False         # khoá điện ECU1 (công tắc số 1, PD3): True = ON
    start_button: bool = False     # nút K1 trên ECU1: True = đang nhấn

    def reset(self):
        """Đưa về trạng thái xe đỗ, mọi công tắc tắt; giữ nguyên khoá điện."""
        ignition = self.ignition
        self.__init__()
        self.ignition = ignition


class SimEcu(threading.Thread):
    """Lớp cơ sở cho một ECU giả.

    Lớp con định nghĩa:
      node          tên nút trong DBC (BU_)
      on_rx()       xử lý khung nhận được (đã giải mã)
      step()        logic chạy mỗi STEP_S giây
      tx_values()   giá trị tín hiệu của một message sắp gửi
    """

    node = None
    STEP_S = 0.005  # chu kỳ chạy logic; nhỏ hơn chu kỳ gửi nhỏ nhất trong DBC (20 ms)

    def __init__(self, db, inputs, interface="virtual", channel="sim"):
        super().__init__(name=self.node, daemon=True)
        self.db = db
        self.inputs = inputs
        self.log = logging.getLogger(self.node)
        self.bus = open_bus(interface, channel)
        # Message mà nút này gửi theo chu kỳ (bỏ qua message chỉ gửi theo sự kiện)
        self.tx_msgs = [m for m in db.messages if self.node in m.senders and cycle_s(db, m)]
        # Đặt cờ này → ECU ngừng gửi mọi khung (giả lập mất ECU, đứt dây CAN)
        self.silent = threading.Event()
        self._stop_evt = threading.Event()
        self._next_tx = {}
        self._last_tx_t = {}
        self._last_tx_vals = {}

    # ---- phần lớp con ghi đè ----
    def on_rx(self, name, signals, now):
        pass

    def step(self, now, dt):
        pass

    def tx_values(self, name):
        raise NotImplementedError

    # ---- vòng chạy chung ----
    def run(self):
        start = timing.now()
        for m in self.tx_msgs:
            self._next_tx[m.name] = start
        last_step = start
        next_step = start
        while not self._stop_evt.is_set():
            msg = self.bus.recv(timeout=max(0.0, next_step - timing.now()))
            if msg is not None:
                self._handle_rx(msg)
            now = timing.now()
            if now >= next_step:
                self.step(now, now - last_step)
                last_step = now
                self._send_due(now)
                next_step += self.STEP_S
                if next_step < now:  # bị trễ (máy bận) thì bỏ qua, không gửi dồn
                    next_step = now + self.STEP_S

    def stop(self):
        self._stop_evt.set()
        self.join(timeout=1.0)
        self.bus.shutdown()

    def _handle_rx(self, msg):
        if msg.is_error_frame or msg.is_remote_frame:
            return
        try:
            dbc_msg = self.db.get_message_by_frame_id(msg.arbitration_id)
        except KeyError:
            return  # ID không có trong DBC
        if self.node not in dbc_msg.receivers:
            return  # khung không dành cho nút này
        try:
            signals = dbc_msg.decode(msg.data, decode_choices=True)
        except Exception as exc:  # khung hỏng: bỏ, như ECU thật bỏ khung sai DLC
            self.log.warning("Không giải mã được 0x%03X: %s", msg.arbitration_id, exc)
            return
        self.on_rx(dbc_msg.name, signals, timing.now())

    def _send_due(self, now):
        for m in self.tx_msgs:
            values = self.tx_values(m.name)
            due = now >= self._next_tx[m.name]
            if due:
                self._next_tx[m.name] += cycle_s(self.db, m)
                if self._next_tx[m.name] < now:
                    self._next_tx[m.name] = now + cycle_s(self.db, m)
            elif is_on_change(m) and values != self._last_tx_vals.get(m.name):
                # Gửi ngay khi đổi, nhưng không nhanh hơn GenMsgDelayTime
                due = now - self._last_tx_t.get(m.name, 0.0) >= delay_s(self.db, m)
            if not due:
                continue
            self._last_tx_t[m.name] = now
            self._last_tx_vals[m.name] = values
            if self.silent.is_set():
                continue
            data = m.encode(values, strict=True)
            self.bus.send(can.Message(arbitration_id=m.frame_id, data=data, is_extended_id=False))


class Ecu2Pedal(SimEcu):
    """ECU2: biến trở chân ga, nút phanh, công tắc cần số → khung Pedal mỗi 20 ms."""

    node = "ECU2_Pedal"

    def tx_values(self, name):
        i = self.inputs
        if i.accel_sna:
            accel = "SNA"
        else:
            # ADC thật lượng tử theo bước 0,5 % của DBC
            accel = round(min(100.0, max(0.0, i.accel_pct)) * 2) / 2
        return {"AccelPedal_pct": accel, "Brake": int(i.brake), "Gear": i.gear_lever}


class Ecu1Vcu(SimEcu):
    """ECU1: mô hình xe điện đơn giản + pin; khoá điện/READY; cảnh báo cửa mở tại chỗ (tầng 2).

    Logic VcuStatus theo CM_ SG_ 272 của DBC 1.0 và docs/can-network-architecture.md (ĐAKS):
      IgnitionOn    khoá điện ON, ổn định ≥ 50 ms.
      ReadyState    vào khi khoá điện ON + Brake = 1 + bấm K1; ra khi khoá điện OFF hoặc bấm K1
                    lúc VehicleSpeed < 1 km/h. Chưa READY thì ga không có tác dụng.
      PedalLost     mất Pedal quá 100 ms → coi ga = 0.
      BodyLost      mất BodyStatus quá 500 ms.
      DoorWarnLevel Off / Reminder (cửa mở, khoá điện ON, ≤ 3 km/h) / Warning (cửa mở và > 3 km/h,
                    tắt khi < 2 km/h) / Unknown (mất ECU3).
    Chỗ DBC chưa nói rõ được đánh dấu "TẠM — chờ ĐAKS chốt".
    """

    node = "ECU1_VCU"

    # Hằng số mô hình xe (không phải xe thật, chỉ để số liệu trông hợp lý)
    A_MAX = 3.0            # gia tốc khi đạp ga 100 %, m/s²
    ROLL = 0.15            # cản lăn, m/s²
    AERO = 0.0012          # cản gió, 1/m (a = AERO·v²)
    BRAKE_DECEL = 6.0      # giảm tốc khi phanh, m/s²
    V_MAX_KMH = 150.0      # 150 km/h ↔ 12000 rpm
    V_MAX_R_KMH = 20.0     # tốc độ lùi tối đa
    RPM_PER_KMH = 80.0
    STOP_KMH = 1.0         # dưới ngưỡng này coi như đứng yên, cho phép vào P/R
    DOOR_WARN_KMH = 3.0      # vào Warning khi > 3 km/h (CM_ SG_ DoorWarnLevel)
    DOOR_WARN_OFF_KMH = 2.0  # ra khỏi Warning khi < 2 km/h (vùng trễ 2–3 km/h)
    READY_EXIT_KMH = 1.0     # bấm K1 dưới tốc độ này thì ra khỏi READY
    IGN_DEBOUNCE_S = 0.05    # PD3 ổn định ≥ 50 ms mới đổi IgnitionOn
    LOW_BATT_PCT = 20.0      # ngưỡng pin yếu (CM_ SG_ LowBattWarn)
    DRAIN_PCT_PER_S = 0.05   # tốc độ tụt pin khi đạp ga 100 % (cố ý nhanh để thấy số chạy)

    def __init__(self, db, inputs, interface="virtual", channel="sim", soc_pct=80.0):
        super().__init__(db, inputs, interface, channel)
        self.speed_kmh = 0.0      # độ lớn tốc độ
        self.gear_actual = "P"
        self.soc_pct = soc_pct
        self._pedal = None        # (accel, brake, gear) từ khung Pedal gần nhất
        self._pedal_t = -1e9
        self._pedal_timeout = timeout_s(db, db.get_message_by_name("Pedal"))
        self._doors = {}
        self._body_t = -1e9
        self._body_timeout = timeout_s(db, db.get_message_by_name("BodyStatus"))
        # Trạng thái VcuStatus
        self.ignition_on = False
        self._ign_raw = False
        self._ign_raw_t = 0.0
        self.ready = False
        self._k1_prev = False
        # TẠM — chờ ĐAKS chốt: chưa nhận khung nào từ lúc khởi động cũng tính là "mất"
        self.pedal_lost = True
        self.body_lost = True
        self.door_warn = "Off"

    @classmethod
    def pedal_to_hold(cls, v_kmh):
        """Độ đạp ga (%) để giữ tốc độ v trên đường bằng; kịch bản dùng như người lái có kinh nghiệm."""
        v = v_kmh / 3.6
        return (cls.ROLL + cls.AERO * v * v) / cls.A_MAX * 100.0

    def on_rx(self, name, signals, now):
        if name == "Pedal":
            self._pedal = (signals["AccelPedal_pct"], signals["Brake"], signals["Gear"])
            self._pedal_t = now
        elif name == "BodyStatus":
            self._doors = {k: v for k, v in signals.items() if k.startswith("Door")}
            self._body_t = now

    def step(self, now, dt):
        self.pedal_lost = self._pedal is None or now - self._pedal_t > self._pedal_timeout
        self.body_lost = now - self._body_t > self._body_timeout
        accel, brake, gear_req = 0.0, 0, None
        if not self.pedal_lost:
            accel, brake, gear_req = self._pedal
        # Ga SNA hoặc mất khung Pedal → coi như nhả ga (an toàn); giữ nguyên số
        if not isinstance(accel, (int, float)):
            accel = 0.0
        # TẠM — chờ ĐAKS chốt: đổi số không phụ thuộc READY (DBC không nói)
        if gear_req in ("P", "R", "N", "D"):
            self._change_gear(gear_req)
        self._update_ignition(now)
        self._update_ready(brake)
        if not self.ready:
            accel = 0.0  # chưa READY thì ga không có tác dụng

        v = self.speed_kmh / 3.6
        drive = 0.0
        if self.gear_actual == "D":
            drive = self.A_MAX * accel / 100.0
        elif self.gear_actual == "R":
            drive = 0.5 * self.A_MAX * accel / 100.0
        resist = self.AERO * v * v + (self.ROLL if v > 0 else 0.0) + (self.BRAKE_DECEL if brake else 0.0)
        if self.gear_actual == "P":
            resist += self.BRAKE_DECEL  # khoá trục ở P
        v = max(0.0, v + (drive - resist) * dt)
        v_max = self.V_MAX_R_KMH if self.gear_actual == "R" else self.V_MAX_KMH
        self.speed_kmh = min(v * 3.6, v_max)

        self.soc_pct = max(0.0, self.soc_pct - self.DRAIN_PCT_PER_S * accel / 100.0 * dt)
        self._update_door_warn()

    def _update_ignition(self, now):
        """Chống dội công tắc khoá điện: chỉ nhận mức mới khi ổn định ≥ 50 ms."""
        raw = bool(self.inputs.ignition)
        if raw != self._ign_raw:
            self._ign_raw, self._ign_raw_t = raw, now
        if raw != self.ignition_on and now - self._ign_raw_t >= self.IGN_DEBOUNCE_S:
            self.ignition_on = raw
            self.log.info("Khoá điện %s", "ON" if raw else "OFF")

    def _update_ready(self, brake):
        k1 = bool(self.inputs.start_button)
        pressed = k1 and not self._k1_prev  # bắt sườn nhấn của K1
        self._k1_prev = k1
        ready = self.ready
        if not self.ignition_on:
            ready = False
        elif pressed and not ready and brake == 1:
            ready = True
        elif pressed and ready and self.speed_kmh < self.READY_EXIT_KMH:
            ready = False
        elif pressed:
            # TẠM — chờ ĐAKS chốt: bấm K1 mà không đủ điều kiện thì bỏ qua, không báo lên bus (chỉ ghi log)
            self.log.info("Bấm K1 bị bỏ qua (READY=%d, Brake=%s, %.1f km/h)", self.ready, brake, self.speed_kmh)
        if ready != self.ready:
            self.ready = ready
            self.log.info("READY: %s", "VÀO" if ready else "RA")

    def _update_door_warn(self):
        door_open = any(v == 1 for v in self._doors.values())
        if self.body_lost:
            # TẠM — chờ ĐAKS chốt: mất ECU3 là Unknown kể cả khi khoá điện OFF
            level = "Unknown"
        elif door_open and (self.speed_kmh > self.DOOR_WARN_KMH or
                            (self.door_warn == "Warning" and self.speed_kmh >= self.DOOR_WARN_OFF_KMH)):
            # TẠM — chờ ĐAKS chốt: Warning không xét khoá điện (DBC chỉ ghi "cửa mở và > 3 km/h")
            level = "Warning"
        elif door_open and self.ignition_on:
            level = "Reminder"
        else:
            level = "Off"
        if level != self.door_warn:
            out = {"Off": "tắt", "Reminder": "LED PE2 sáng liền", "Warning": "buzzer PA8 + LED PE2 nháy 2 Hz",
                   "Unknown": "LED PE2 nháy 0,5 Hz, buzzer im"}[level]
            self.log.warning("Tầng 2 – DoorWarnLevel %s → %s (%s; %.1f km/h)", self.door_warn, level, out, self.speed_kmh)
            self.door_warn = level

    def _change_gear(self, req):
        if req == self.gear_actual:
            return
        stopped = self.speed_kmh < self.STOP_KMH
        # VCU không vào P/R khi xe đang chạy, không vào D khi đang lùi (CM_ SG_ GearActual)
        if req == "N" or stopped or (req == "D" and self.gear_actual == "N"):
            self.log.info("Vào số %s", req)
            self.gear_actual = req

    def tx_values(self, name):
        if name == "VcuStatus":
            # TẠM — chờ ĐAKS chốt: VCU vẫn gửi mọi khung khi khoá điện OFF; không bao giờ gửi DoorWarnLevel SNA
            return {"IgnitionOn": int(self.ignition_on), "ReadyState": int(self.ready),
                    "PedalLost": int(self.pedal_lost), "BodyLost": int(self.body_lost),
                    "DoorWarnLevel": self.door_warn}
        if name == "VehSpeed":
            rpm = self.speed_kmh * self.RPM_PER_KMH
            if self.gear_actual == "R":
                rpm = -rpm
            elif self.gear_actual in ("P", "N"):
                rpm = 0.0
            return {"VehicleSpeed": round(self.speed_kmh, 2), "MotorRpm": int(round(rpm)),
                    "GearActual": self.gear_actual}
        if name == "Battery":
            soc = round(self.soc_pct * 2) / 2
            volt = round(350.0 + 0.5 * self.soc_pct, 1)  # 350–400 V theo SOC, khớp ECU1 (spec ĐAKS, quyết định 08/12)
            return {"Soc_pct": soc, "BattVoltage": volt, "LowBattWarn": int(self.soc_pct < self.LOW_BATT_PCT)}
        raise KeyError(name)

"""ECU3 giả (thân xe): cửa, xi-nhan, đèn pha, khoá cửa trung tâm.

Gửi BodyStatus và LockStatus (mỗi 100 ms và gửi ngay khi đổi). Nhận VehSpeed và LockCommand.
Quy tắc khoá lấy theo CM_ BU_ ECU3_Body trong vehicle.dbc (ECU3 là bên quyết định cuối cùng):
  - Tự khoá một lần khi VehicleSpeed vượt lên trên 15 km/h; chỉ tự khoá lại sau khi xuống dưới
    10 km/h (DBC 1.0).
  - Từ chối lệnh MỞ từ app khi VehicleSpeed > 15 km/h (LockCmdResult = Rejected).
  - Nút trên ECU3 luôn mở được.
  - Mất VehSpeed (timeout hoặc SNA) thì không tự khoá và không chặn mở.
  - Mỗi lệnh có bộ đếm LockCmdCounter; ECU3 trả lại qua LockCmdCounterEcho kể cả khi từ chối.
Tuỳ chọn "im lặng" (ignore_commands): vẫn gửi trạng thái nhưng bỏ qua mọi LockCommand,
để thử app khi ECU3 không phản hồi lệnh.
"""

import threading

from dbc_util import timeout_s
from ecu_sim import SimEcu


class Ecu3Body(SimEcu):
    node = "ECU3_Body"

    AUTO_LOCK_KMH = 15.0         # ngưỡng tự khoá
    AUTO_LOCK_REARM_KMH = 10.0   # xuống dưới ngưỡng này mới cho tự khoá lần sau
    UNLOCK_REJECT_KMH = 15.0     # trên ngưỡng này từ chối lệnh mở từ app

    def __init__(self, db, inputs, interface="virtual", channel="sim"):
        super().__init__(db, inputs, interface, channel)
        self.ignore_commands = threading.Event()
        self.lock_state = "Unlocked"
        self.lock_source = "SNA"     # chưa đổi trạng thái lần nào
        self.cmd_echo = "SNA"        # chưa xử lý lệnh nào
        self.cmd_result = "SNA"
        self._speed = None           # km/h; None = không biết (SNA)
        self._speed_t = -1e9
        self._speed_timeout = timeout_s(db, db.get_message_by_name("VehSpeed"))
        self._armed = True           # True = lần vượt 15 km/h tới sẽ tự khoá
        self._button = threading.Event()
        self._cmd_lock = threading.Lock()
        self._pending_cmds = []

    # ---- gọi từ kịch bản ----
    def press_button(self):
        """Người ngồi trong xe bấm nút khoá/mở trên ECU3 (đảo trạng thái, luôn được phép)."""
        self._button.set()

    # ---- nhận khung ----
    def on_rx(self, name, signals, now):
        if name == "VehSpeed":
            v = signals["VehicleSpeed"]
            self._speed = v if isinstance(v, (int, float)) else None
            self._speed_t = now
        elif name == "LockCommand":
            if self.ignore_commands.is_set():
                self.log.warning("Im lặng: bỏ qua LockCommand %s #%s", signals["LockReq"], signals["LockCmdCounter"])
                return
            with self._cmd_lock:
                self._pending_cmds.append((signals["LockReq"], signals["LockCmdCounter"]))

    def _speed_known(self, now):
        return self._speed is not None and now - self._speed_t <= self._speed_timeout

    # ---- logic ----
    def step(self, now, dt):
        known = self._speed_known(now)

        if self._button.is_set():
            self._button.clear()
            new = "Unlocked" if self.lock_state == "Locked" else "Locked"
            self._set_lock(new, "Ecu3Button")

        # Tự khoá một lần khi vượt 15 km/h, nạp lại khi xuống dưới 10 km/h (vùng trễ chống khoá lặp
        # khi tốc độ dao động quanh 15; nút ECU3 vẫn mở được khi đang chạy)
        if known:
            if self._armed and self._speed > self.AUTO_LOCK_KMH:
                self._armed = False
                if self.lock_state == "Unlocked":
                    self._set_lock("Locked", "AutoSpeed")
            elif not self._armed and self._speed < self.AUTO_LOCK_REARM_KMH:
                self._armed = True

        with self._cmd_lock:
            cmds, self._pending_cmds = self._pending_cmds, []
        for req, counter in cmds:
            self._handle_cmd(req, counter, known)

    def _handle_cmd(self, req, counter, speed_known):
        if counter == "SNA" or req in ("SNA", "NoAction"):
            self.log.info("Bỏ qua LockCommand không hợp lệ: %s #%s", req, counter)
            return
        if counter == self.cmd_echo:
            return  # trùng bộ đếm: cùng một lần bấm, đã xử lý rồi
        target = "Locked" if req == "Lock" else "Unlocked"
        if (req == "Unlock" and speed_known and self._speed > self.UNLOCK_REJECT_KMH):
            result = "Rejected"
        elif self.lock_state == target:
            result = "AlreadyInState"
        else:
            self._set_lock(target, "App")
            result = "Done"
        self.cmd_echo = counter
        self.cmd_result = result
        speed = f"{self._speed:.1f} km/h" if speed_known else "không rõ tốc độ"
        self.log.info("LockCommand %s #%d → %s (%s)", req, counter, result, speed)

    def _set_lock(self, state, source):
        if state != self.lock_state:
            self.log.info("Khoá cửa: %s → %s (nguồn %s)", self.lock_state, state, source)
        self.lock_state = state
        self.lock_source = source

    # ---- gửi khung ----
    def tx_values(self, name):
        i = self.inputs
        if name == "BodyStatus":
            vals = {k: int(v) for k, v in i.doors.items()}
            vals.update(TurnLeft=int(i.turn_left), TurnRight=int(i.turn_right), Headlight=i.headlight)
            return vals
        if name == "LockStatus":
            return {"LockState": self.lock_state, "LockSource": self.lock_source,
                    "LockCmdCounterEcho": self.cmd_echo, "LockCmdResult": self.cmd_result}
        raise KeyError(name)

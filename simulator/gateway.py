"""Gateway giả (vai Jetson): bus CAN → giải mã DBC → JSON theo TÊN tín hiệu → WebSocket.

Gói gửi app (CLAUDE.md mục 4, version 1):
  {"version":1, "seq":..., "t_gw_ms":..., "signals":{tên: giá trị}, "ecu":{nút: "ok"|"timeout"}}
  - Gửi ảnh chụp toàn bộ tín hiệu mỗi 50 ms; tín hiệu cảnh báo/đèn báo đổi thì gửi ngay.
  - Giá trị có tên trong VAL_ gửi bằng tên (vd. "D", "Locked", "SNA").
  - Giá trị ngoài dải [min, max] của DBC, hoặc số không có tên ở tín hiệu liệt kê (vd. Gear 5)
    → gửi "SNA" (dbc_util.range_checked; spec gói tin mục 5).
  - Message quá GenMsgTimeoutTime (hoặc chưa nhận lần nào) → mọi tín hiệu của nó là null,
    và ECU gửi message đó báo "timeout".
Gói app gửi xuống: {"version":1, "cmd":"LockCommand", "value":"lock"|"unlock", "cmd_seq":n}
  - Gateway CHỈ gửi lên bus message có ID trong 0x500–0x5FF; mọi lệnh khác bị chặn và ghi log.

Log hiệu năng đường truyền (Q9): thêm --perf-log <file.csv> để ghi từng gói gửi đi (SNAP), từng
lệnh đưa lên bus (CMD) và từng lần ECU3 trả số đếm mới (ECHO). Phân tích bằng analyze_perf.py.

Không phụ thuộc phần giả lập: trên Jetson chạy
  python gateway.py --interface socketcan --channel can0
Trên laptop, gateway phải chạy chung tiến trình với ECU giả (bus 'virtual' chỉ sống trong
một tiến trình), nên dùng scenarios.py.
"""

import argparse
import asyncio
import json
import logging
import socket

import can
from websockets.asyncio.server import broadcast, serve
from websockets.exceptions import ConnectionClosed

from dbc_util import (DBC_PATH, GATEWAY_NODE, SNA, gw_tx_allowed, load_db, open_bus,
                      range_checked, timeout_s, to_json_value)
import timing

PROTOCOL_VERSION = 1

# Tín hiệu thuộc nhóm cảnh báo/đèn báo: đổi là gửi ngay, không chờ chu kỳ 50 ms (Q4a)
ALERT_SIGNALS = (
    "DoorFL", "DoorFR", "DoorRL", "DoorRR",   # cửa mở (F6, F9)
    "TurnLeft", "TurnRight", "Headlight",     # đèn báo (F5)
    "LowBattWarn",                            # pin yếu (F4)
    "LockState", "LockCmdResult", "LockCmdCounterEcho",  # phản hồi khoá (F10, Q8)
    "IgnitionOn", "ReadyState", "PedalLost", "BodyLost", "DoorWarnLevel",  # VcuStatus 0x110 (DBC 1.0)
)

log = logging.getLogger("GATEWAY")

# Cột của file log hiệu năng phía gateway (Q9). Mỗi dòng một sự kiện:
#   SNAP : vừa gửi một gói cho app        (seq, event = 1 nếu gửi ngay vì cảnh báo đổi, bytes)
#   CMD  : vừa đưa lệnh khoá lên bus      (cmd_seq, counter = cmd_seq % 15)
#   ECHO : ECU3 vừa trả số đếm mới (0x310) (echo, result)
# t_wall_ms = giờ hệ thống của gateway (cùng đồng hồ với t_gw_ms trong gói); t_mono_ms = đồng hồ đơn điệu
PERF_HEADER = "kind,t_wall_ms,t_mono_ms,seq,event,bytes,cmd_seq,counter,echo,result"


class PerfLog:
    """Ghi log hiệu năng ra CSV; path = None thì không ghi gì."""

    def __init__(self, path=None):
        self.f = None
        if path:
            # buffering=1: ghi từng dòng xuống file, tắt đột ngột (Ctrl+C) cũng không mất
            self.f = open(path, "w", encoding="utf-8", newline="", buffering=1)
            self.f.write(PERF_HEADER + "\n")
            log.info("Ghi log hiệu năng: %s", path)

    def row(self, kind, **cols):
        if self.f is None:
            return
        values = {"t_wall_ms": timing.wall_ms(), "t_mono_ms": round(timing.now() * 1000, 3), **cols}
        line = ",".join(str(values.get(c, "")) for c in PERF_HEADER.split(",")[1:])
        self.f.write(f"{kind},{line}\n")

    def close(self):
        if self.f is not None:
            self.f.close()
            self.f = None


def lock_command(pkt):
    """Ánh xạ lệnh khoá của app sang tín hiệu message LockCommand (0x500)."""
    value = str(pkt.get("value", "")).lower()
    req = {"lock": "Lock", "unlock": "Unlock"}.get(value)
    if req is None:
        raise ValueError(f"value phải là 'lock' hoặc 'unlock', nhận {pkt.get('value')!r}")
    seq = pkt.get("cmd_seq")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
        raise ValueError(f"cmd_seq phải là số nguyên ≥ 0, nhận {seq!r}")
    # LockCmdCounter 4 bit đếm 0–14 (15 = SNA), nên lấy cmd_seq mod 15
    return {"LockReq": req, "LockCmdCounter": seq % 15}


# Tên lệnh (= tên message trong DBC) → hàm dựng tín hiệu
COMMAND_ADAPTERS = {"LockCommand": lock_command}


class Gateway:
    def __init__(self, db, bus, period_s=0.05, perf_log=None):
        self.db = db
        self.bus = bus
        self.period_s = period_s
        self.perf = PerfLog(perf_log)
        self._last_echo = None   # số đếm ECU3 trả gần nhất, để ghi ECHO chỉ khi đổi
        # Message gateway nhận: mọi message không do gateway gửi
        self.rx_msgs = [m for m in db.messages if GATEWAY_NODE not in m.senders]
        # Chỉ chuyển tín hiệu có JETSON_GW trong danh sách nhận
        self.rx_signals = {m.name: [s for s in m.signals if GATEWAY_NODE in s.receivers]
                           for m in self.rx_msgs}
        self.timeouts = {m.name: timeout_s(db, m) for m in self.rx_msgs}
        self.ecu_nodes = [n.name for n in db.nodes
                          if any(n.name in m.senders for m in self.rx_msgs)]
        self.alert_signals = [s for s in ALERT_SIGNALS
                              if any(s == x.name for sigs in self.rx_signals.values() for x in sigs)]
        missing = set(ALERT_SIGNALS) - set(self.alert_signals)
        if missing:
            log.warning("Tín hiệu cảnh báo không có trong DBC: %s", sorted(missing))
        self.last = {}           # tên message → (giá trị đã đổi sang JSON, thời điểm nhận monotonic)
        self.clients = set()
        self.seq = 0
        self._last_alert_key = None
        self.max_gap_ms = {}     # tên message → khoảng cách lớn nhất giữa hai khung (ms), xoá mỗi lần in
        self.out_of_range = {}   # tên tín hiệu → giá trị ngoài dải đang bị thay bằng "SNA"
        self.stats ={"rx": 0, "tx_ws": 0, "tx_ws_event": 0, "cmd_ok": 0, "cmd_blocked": 0,
                     "out_of_range": 0}

    # ---- chiều bus → app ----
    def on_frame(self, msg):
        if msg.is_error_frame or msg.is_remote_frame:
            return
        try:
            dbc_msg = self.db.get_message_by_frame_id(msg.arbitration_id)
        except KeyError:
            return
        if dbc_msg.name not in self.rx_signals:
            return
        try:
            decoded = dbc_msg.decode(msg.data, decode_choices=True)
        except Exception as exc:
            log.warning("Không giải mã được 0x%03X: %s", msg.arbitration_id, exc)
            return
        values = {}
        for s in self.rx_signals[dbc_msg.name]:
            raw = to_json_value(s, decoded[s.name])
            values[s.name] = range_checked(s, raw)
            self._note_range(s.name, raw, values[s.name])
        now = timing.now()
        prev = self.last.get(dbc_msg.name)
        if prev is not None:
            # Khoảng cách lớn nhất giữa hai khung liên tiếp, để biết timeout là thật hay do máy chậm
            gap_ms = round((now - prev[1]) * 1000)
            self.max_gap_ms[dbc_msg.name] = max(self.max_gap_ms.get(dbc_msg.name, 0), gap_ms)
        self.last[dbc_msg.name] = (values, now)
        self.stats["rx"] += 1
        # ECU3 trả số đếm mới → ghi mốc để tách đoạn gateway → ECU3 → gateway trong trễ khứ hồi lệnh (Q9d)
        if dbc_msg.name == "LockStatus":
            echo = values.get("LockCmdCounterEcho")
            if echo != self._last_echo:
                self._last_echo = echo
                self.perf.row("ECHO", echo=echo, result=values.get("LockCmdResult"))

    def _note_range(self, name, raw, sent):
        """Ghi log khi tín hiệu bắt đầu / hết ngoài dải (một dòng mỗi lần đổi, không mỗi khung)."""
        if sent == SNA and raw != SNA:
            self.stats["out_of_range"] += 1
            if name not in self.out_of_range:
                log.warning("%s = %r ngoài dải DBC → gửi \"SNA\"", name, raw)
            self.out_of_range[name] = raw
        elif name in self.out_of_range:
            del self.out_of_range[name]
            log.info("%s hết ngoài dải, giá trị gửi: %r", name, sent)

    def _alive(self, name, now):
        entry = self.last.get(name)
        if entry is None:
            return False
        t = self.timeouts[name]
        return t is None or now - entry[1] <= t

    def snapshot(self):
        now = timing.now()
        signals = {}
        for m in self.rx_msgs:
            alive = self._alive(m.name, now)
            values = self.last[m.name][0] if alive else {}
            for s in self.rx_signals[m.name]:
                signals[s.name] = values.get(s.name) if alive else None
        ecu = {}
        for node in self.ecu_nodes:
            ok = all(self._alive(m.name, now) for m in self.rx_msgs
                     if node in m.senders and self.timeouts[m.name] is not None)
            ecu[node] = "ok" if ok else "timeout"
        return signals, ecu

    def _alert_key(self, signals, ecu):
        """Khoá so sánh: đổi khoá này là có cảnh báo mới/hết → gửi ngay."""
        no_data = tuple(sorted(k for k, v in signals.items() if v is None or v == "SNA"))
        return (tuple(signals.get(s) for s in self.alert_signals), tuple(ecu.items()), no_data)

    def send_snapshot(self, event=False):
        signals, ecu = self.snapshot()
        self._last_alert_key = self._alert_key(signals, ecu)
        self.seq += 1
        # t_gw_ms lấy từ timing.wall_ms(): mịn dưới 1 ms (time.time() trên Windows nhảy bước 15,6 ms)
        pkt = {"version": PROTOCOL_VERSION, "seq": self.seq, "t_gw_ms": timing.wall_ms(),
               "signals": signals, "ecu": ecu}
        text = json.dumps(pkt, separators=(",", ":"), ensure_ascii=False)
        broadcast(self.clients, text)
        self.perf.row("SNAP", seq=self.seq, event=int(event), bytes=len(text.encode("utf-8")))
        self.stats["tx_ws"] += 1
        if event:
            self.stats["tx_ws_event"] += 1

    def check_alert(self):
        signals, ecu = self.snapshot()
        if self._alert_key(signals, ecu) != self._last_alert_key:
            self.send_snapshot(event=True)

    # ---- chiều app → bus ----
    def handle_command(self, text, peer="?"):
        """Kiểm và dịch một lệnh JSON từ app. Trả (True, mô tả) hoặc (False, lý do bị chặn)."""
        ok, info = self._translate_and_send(text)
        if ok:
            self.stats["cmd_ok"] += 1
            log.info("Lệnh từ %s → bus: %s", peer, info)
        else:
            self.stats["cmd_blocked"] += 1
            log.warning("CHẶN lệnh từ %s: %s | %s", peer, info, text[:200])
        return ok, info

    def _translate_and_send(self, text):
        try:
            pkt = json.loads(text)
        except json.JSONDecodeError as exc:
            return False, f"JSON hỏng ({exc})"
        if not isinstance(pkt, dict):
            return False, "gói không phải object JSON"
        if pkt.get("version") != PROTOCOL_VERSION:
            return False, f"version {pkt.get('version')!r} không hỗ trợ"
        name = pkt.get("cmd")
        try:
            dbc_msg = self.db.get_message_by_name(name)
        except (KeyError, TypeError):
            return False, f"cmd {name!r} không có trong DBC"
        if not gw_tx_allowed(dbc_msg.frame_id):
            return False, f"ID 0x{dbc_msg.frame_id:03X} ({name}) ngoài dải 0x500–0x5FF"
        if GATEWAY_NODE not in dbc_msg.senders:
            return False, f"{name} không do {GATEWAY_NODE} gửi theo DBC"
        adapter = COMMAND_ADAPTERS.get(name)
        if adapter is None:
            return False, f"chưa có ánh xạ cho lệnh {name}"
        try:
            signals = adapter(pkt)
            data = dbc_msg.encode(signals, strict=True)
        except Exception as exc:
            return False, f"tham số sai: {exc}"
        self._bus_send(dbc_msg.frame_id, data)
        if name == "LockCommand":
            self.perf.row("CMD", cmd_seq=pkt.get("cmd_seq"), counter=signals.get("LockCmdCounter"))
        return True, f"0x{dbc_msg.frame_id:03X} {name} {signals} data={data.hex()}"

    def _bus_send(self, frame_id, data):
        # Chốt chặn cuối: dù code phía trên có lỗi, không ID nào ngoài dải được lên bus
        if not gw_tx_allowed(frame_id):
            raise PermissionError(f"ID 0x{frame_id:03X} ngoài dải cho phép")
        self.bus.send(can.Message(arbitration_id=frame_id, data=data, is_extended_id=False))

    # ---- vòng chạy asyncio ----
    async def _ws_handler(self, ws):
        peer = "%s:%s" % ws.remote_address[:2]
        self.clients.add(ws)
        log.info("App kết nối: %s (đang có %d client)", peer, len(self.clients))
        try:
            async for text in ws:
                if isinstance(text, bytes):
                    text = text.decode("utf-8", "replace")
                self.handle_command(text, peer)
        except ConnectionClosed:
            pass
        finally:
            self.clients.discard(ws)
            log.info("App ngắt: %s (còn %d client)", peer, len(self.clients))

    async def _rx_loop(self, reader):
        async for msg in reader:
            self.on_frame(msg)
            self.check_alert()

    async def _tx_loop(self):
        # Tick 5 ms: phát hiện timeout sớm (Q5) và gửi ảnh chụp đúng nhịp 50 ms
        next_t = timing.now()
        while True:
            now = timing.now()
            if now >= next_t:
                self.send_snapshot()
                next_t += self.period_s
                if next_t < now:
                    next_t = now + self.period_s
            else:
                self.check_alert()
            await asyncio.sleep(0.005)

    async def _stats_loop(self, every_s=10.0):
        while True:
            await asyncio.sleep(every_s)
            _, ecu = self.snapshot()
            log.info("Thống kê: %s | client=%d | ecu=%s | khe lớn nhất (ms)=%s",
                     self.stats, len(self.clients), ecu, self.max_gap_ms)
            self.max_gap_ms = {}

    async def run(self, host="0.0.0.0", port=8765):
        loop = asyncio.get_running_loop()
        reader = can.AsyncBufferedReader()
        notifier = can.Notifier(self.bus, [reader], loop=loop)
        try:
            async with serve(self._ws_handler, host, port, compression=None):
                log.info("WebSocket đang nghe ws://%s:%d — IP máy này: %s", host, port, ", ".join(local_ips()))
                await asyncio.gather(self._rx_loop(reader), self._tx_loop(), self._stats_loop())
        finally:
            notifier.stop()


def local_ips():
    """Các địa chỉ IPv4 của máy, để biết điện thoại cần trỏ vào đâu."""
    try:
        ips = {ip for ip in socket.gethostbyname_ex(socket.gethostname())[2] if not ip.startswith("127.")}
    except OSError:
        ips = set()
    return sorted(ips) or ["127.0.0.1"]


def add_gateway_args(p):
    p.add_argument("--interface", default="virtual", help="python-can interface: virtual (giả lập) | socketcan (Jetson)")
    p.add_argument("--channel", default="sim", help="kênh CAN: 'sim' cho bus ảo, 'can0' trên Jetson")
    p.add_argument("--host", default="0.0.0.0", help="địa chỉ nghe WebSocket")
    p.add_argument("--port", type=int, default=8765, help="cổng WebSocket")
    p.add_argument("--period-ms", type=int, default=50, help="chu kỳ gửi ảnh chụp, ms")
    p.add_argument("--dbc", default=str(DBC_PATH), help="đường dẫn vehicle.dbc")
    p.add_argument("--perf-log", default=None, help="ghi log hiệu năng (Q9) ra file CSV này; bỏ trống = không ghi")


def main():
    p = argparse.ArgumentParser(description="Gateway CAN → WebSocket JSON (chạy riêng, vd. trên Jetson)")
    add_gateway_args(p)
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)-10s %(message)s", datefmt="%H:%M:%S")
    if args.interface == "virtual":
        log.warning("Bus 'virtual' chỉ thấy ECU giả trong cùng tiến trình; trên laptop hãy chạy scenarios.py")
    db = load_db(args.dbc)
    bus = open_bus(args.interface, args.channel)
    gw = Gateway(db, bus, args.period_ms / 1000.0, perf_log=args.perf_log)
    try:
        timing.run(gw.run(args.host, args.port))
    except KeyboardInterrupt:
        pass
    finally:
        gw.perf.close()
        bus.shutdown()


if __name__ == "__main__":
    main()

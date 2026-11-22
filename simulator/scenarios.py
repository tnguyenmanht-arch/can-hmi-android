"""Chạy bộ giả lập: 3 ECU giả + gateway trên cùng một bus CAN ảo, theo một kịch bản.

  python scenarios.py <kịch_bản> [--once] [--duration S] [--ecu ECU2_Pedal] ...

Kịch bản điều khiển "thế giới thật" (chân ga, phanh, cần số, công tắc cửa, nút ECU3),
không ghi thẳng vào gói JSON: mọi giá trị app thấy đều đi qua khung CAN → gateway.
Mặc định kịch bản lặp lại cho tới khi Ctrl+C.
"""

import argparse
import asyncio
import logging

from dbc_util import load_db, open_bus
from ecu3_sim import Ecu3Body
from ecu_sim import Ecu1Vcu, Ecu2Pedal, PhysicalInputs
from gateway import Gateway, add_gateway_args
import timing

log = logging.getLogger("KICH_BAN")


class Sim:
    """Gom các ECU, gateway và các thao tác của "người lái" cho kịch bản dùng."""

    def __init__(self, args):
        self.args = args
        self.db = load_db(args.dbc)
        self.inputs = PhysicalInputs()
        bus_args = (args.interface, args.channel)
        self.ecu1 = Ecu1Vcu(self.db, self.inputs, *bus_args, soc_pct=args.soc)
        self.ecu2 = Ecu2Pedal(self.db, self.inputs, *bus_args)
        self.ecu3 = Ecu3Body(self.db, self.inputs, *bus_args)
        self.ecus = {e.node: e for e in (self.ecu1, self.ecu2, self.ecu3)}
        self.gw_bus = open_bus(*bus_args)
        self.gateway = Gateway(self.db, self.gw_bus, args.period_ms / 1000.0, perf_log=args.perf_log)
        self.target_kmh = None  # tốc độ "người lái" đang cố giữ; None = tự điều khiển chân

    def start(self):
        for e in self.ecus.values():
            e.start()

    def stop(self):
        for e in self.ecus.values():
            e.stop()
        self.gateway.perf.close()   # đóng file log hiệu năng (nếu có --perf-log)
        self.gw_bus.shutdown()

    # ---- thao tác cho kịch bản ----
    def say(self, text):
        log.info("%s", text)

    @property
    def speed(self):
        """Tốc độ người lái đọc trên đồng hồ (lấy từ mô hình ECU1)."""
        return self.ecu1.speed_kmh

    def reset_world(self):
        """Đầu mỗi vòng: xe đỗ, mọi công tắc tắt, mọi ECU hoạt động bình thường."""
        self.target_kmh = None
        self.inputs.reset()
        for e in self.ecus.values():
            e.silent.clear()
        if self.args.ecu3_im_lang:
            self.ecu3.ignore_commands.set()
        else:
            self.ecu3.ignore_commands.clear()

    async def wait(self, seconds):
        await asyncio.sleep(seconds)

    async def gear(self, g):
        """Đạp phanh, gạt cần số, chờ VCU vào số (tối đa 2 s), nhả phanh."""
        self.inputs.brake = 1
        self.inputs.gear_lever = g
        t_end = timing.now() + 2.0
        while self.ecu1.gear_actual != g and timing.now() < t_end:
            await asyncio.sleep(0.02)
        self.inputs.brake = 0

    async def drive_to(self, kmh, timeout=30.0):
        """Đạp ga/phanh tới khi tốc độ gần kmh."""
        self.target_kmh = kmh
        t_end = timing.now() + timeout
        while abs(self.speed - kmh) > 1.0 and timing.now() < t_end:
            await asyncio.sleep(0.05)

    async def hold(self, seconds):
        """Giữ tốc độ target_kmh trong một khoảng thời gian (driver_loop tự chỉnh ga)."""
        await asyncio.sleep(seconds)

    async def press_start(self):
        """Nhấn rồi thả nút K1 trên ECU1."""
        self.inputs.start_button = True
        await asyncio.sleep(0.15)
        self.inputs.start_button = False
        await asyncio.sleep(0.05)

    async def power_on(self):
        """Bật khoá điện, đạp phanh + bấm K1, chờ READY (tối đa 2 s), nhả phanh. Đã READY thì thôi."""
        if self.ecu1.ready:
            return
        self.inputs.ignition = True
        await asyncio.sleep(0.15)   # > 50 ms chống dội khoá điện
        self.inputs.brake = 1
        await asyncio.sleep(0.1)    # chờ khung Pedal có Brake = 1 tới ECU1
        await self.press_start()
        t_end = timing.now() + 2.0
        while not self.ecu1.ready and timing.now() < t_end:
            await asyncio.sleep(0.02)
        self.inputs.brake = 0
        if not self.ecu1.ready:
            log.warning("Không vào được READY")

    async def stop_car(self):
        self.target_kmh = None
        self.inputs.accel_pct = 0.0
        self.inputs.brake = 1
        while self.speed > 0.0:
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.3)

    async def driver_loop(self):
        """Người lái giữ tốc độ target_kmh: ga theo tốc độ cần giữ + bù sai lệch; lệch nhiều thì phanh."""
        while True:
            if self.target_kmh is not None:
                err = self.target_kmh - self.speed
                pedal = Ecu1Vcu.pedal_to_hold(self.target_kmh) + 6.0 * err
                self.inputs.accel_pct = min(100.0, max(0.0, pedal))
                self.inputs.brake = 1 if err < -4.0 else 0
            await asyncio.sleep(0.02)


# ======================= các kịch bản =======================
# Mỗi kịch bản bắt đầu với xe đỗ và kết thúc với xe đỗ ở P.
# Trừ khoi_dong, đầu mỗi vòng runner tự bật khoá điện và vào READY (giữ hành vi như trước DBC 1.0).

async def tang_toc_phanh(sim):
    sim.say("Tăng tốc 0 → 60 km/h, giữ 5 s, phanh dừng")
    await sim.gear("D")
    await sim.drive_to(60)
    sim.say(f"Đạt {sim.speed:.1f} km/h, giữ tốc độ")
    await sim.hold(5)
    sim.say("Phanh")
    await sim.stop_car()
    await sim.gear("P")
    await sim.wait(2)


async def mo_cua_khi_chay(sim):
    sim.say("Đỗ xe, mở rồi đóng cửa trước trái: chỉ nhắc nhẹ (DoorWarnLevel Reminder, ≤ 3 km/h)")
    sim.inputs.doors["DoorFL"] = 1
    await sim.wait(3)
    sim.inputs.doors["DoorFL"] = 0
    await sim.gear("D")
    await sim.drive_to(30)
    sim.say("Đang 30 km/h: mở DoorFL → DoorWarnLevel Warning (buzzer ECU1), app phải hiện lại cảnh báo")
    sim.inputs.doors["DoorFL"] = 1
    await sim.hold(4)
    sim.say("Mở thêm DoorRR")
    sim.inputs.doors["DoorRR"] = 1
    await sim.hold(3)
    sim.say("Đóng cả hai cửa → hết cảnh báo")
    sim.inputs.doors["DoorFL"] = 0
    sim.inputs.doors["DoorRR"] = 0
    await sim.hold(3)
    await sim.stop_car()
    await sim.gear("P")
    await sim.wait(2)


async def mat_ecu(sim):
    ecu = sim.ecus[sim.args.ecu]
    await sim.gear("D")
    await sim.drive_to(40)
    await sim.hold(3)
    sim.say(f"{ecu.node} NGỪNG GỬI trong {sim.args.lost_s:.0f} s → app phải hiện 'không có dữ liệu'")
    ecu.silent.set()
    await sim.wait(sim.args.lost_s)
    ecu.silent.clear()
    sim.say(f"{ecu.node} gửi lại")
    await sim.hold(3)
    await sim.stop_car()
    await sim.gear("P")
    await sim.wait(2)


async def nhieu_canh_bao(sim):
    sim.say("Pin xuống 19 % → LowBattWarn")
    sim.ecu1.soc_pct = 19.0
    sim.inputs.headlight = "LowBeam"
    await sim.gear("D")
    await sim.drive_to(25)
    sim.say("Mở DoorFL khi chạy + bật xi-nhan trái")
    sim.inputs.doors["DoorFL"] = 1
    sim.inputs.turn_left = 1
    await sim.hold(3)
    sim.say("Chân ga báo SNA (đứt dây biến trở) 3 s")
    sim.inputs.accel_sna = True
    await sim.wait(3)
    sim.inputs.accel_sna = False
    sim.say("ECU2_Pedal mất 3 s (cùng lúc cửa mở, pin yếu)")
    sim.ecu2.silent.set()
    await sim.wait(3)
    sim.ecu2.silent.clear()
    await sim.drive_to(25)
    sim.say("Đóng cửa, tắt xi-nhan; pin yếu vẫn còn")
    sim.inputs.doors["DoorFL"] = 0
    sim.inputs.turn_left = 0
    await sim.hold(3)
    # Phía phải + cửa sau + đèn pha: để kiểm hình xe vẽ đúng cả bên phải (app vẽ bên phải bằng cách lật ngang)
    sim.say("Xi-nhan phải + đèn pha + mở DoorRR 3 s")
    sim.inputs.turn_right = 1
    sim.inputs.headlight = "HighBeam"
    sim.inputs.doors["DoorRR"] = 1
    await sim.hold(3)
    sim.inputs.turn_right = 0
    sim.inputs.headlight = "LowBeam"
    sim.inputs.doors["DoorRR"] = 0
    await sim.stop_car()
    await sim.gear("P")
    sim.say("Sạc lại pin về 80 %")
    sim.ecu1.soc_pct = 80.0
    await sim.wait(2)


async def khoa_mo_khoa(sim):
    sim.say("Xe đỗ. Bấm Khoá/Mở trên app (hoặc: python test_client.py --send lock). "
            "Mỗi 15 s người trong xe bấm nút ECU3 một lần")
    await sim.wait(15)
    sim.say("Bấm nút ECU3 (LockSource = Ecu3Button)")
    sim.ecu3.press_button()
    await sim.wait(15)


async def tu_khoa_15kmh(sim):
    if sim.ecu3.lock_state == "Locked":
        sim.ecu3.press_button()  # bắt đầu ở trạng thái mở
    await sim.gear("D")
    await sim.drive_to(10)
    sim.say("10 km/h: chưa tự khoá")
    await sim.hold(3)
    await sim.drive_to(25)
    sim.say("25 km/h: đã vượt 15 → tự khoá (AutoSpeed). Bấm Mở trên app → phải thấy Rejected")
    await sim.hold(10)
    await sim.drive_to(10)
    sim.say("10 km/h: bấm Mở trên app → Done")
    await sim.hold(8)
    await sim.stop_car()
    await sim.gear("P")
    if sim.ecu3.lock_state == "Locked":
        sim.say("Đỗ: mở bằng nút ECU3")
        sim.ecu3.press_button()
    await sim.wait(2)


async def ecu3_im_lang(sim):
    sim.say("ECU3 IM LẶNG 20 s: vẫn gửi trạng thái nhưng bỏ qua LockCommand → "
            "app phải báo 'khoá không phản hồi' sau 1,0 s (Q8)")
    sim.ecu3.ignore_commands.set()
    await sim.wait(20)
    sim.ecu3.ignore_commands.clear()
    sim.say("ECU3 trả lời lại lệnh trong 10 s")
    await sim.wait(10)


async def khoi_dong(sim):
    sim.say("Khoá điện OFF (IgnitionOn = 0, ReadyState = 0)")
    sim.inputs.ignition = False
    await sim.wait(3)
    sim.say("Khoá điện ON, chưa READY: vào D, đạp ga 50 % → xe phải đứng yên")
    sim.inputs.ignition = True
    await sim.wait(1)
    await sim.gear("D")
    sim.inputs.accel_pct = 50.0
    await sim.wait(2)
    sim.inputs.accel_pct = 0.0
    sim.say("Bấm Start KHÔNG đạp phanh → vẫn chưa READY")
    await sim.press_start()
    await sim.wait(1)
    sim.say("Đạp phanh + bấm Start → READY")
    sim.inputs.brake = 1
    await sim.wait(0.2)
    await sim.press_start()
    sim.inputs.brake = 0
    await sim.wait(2)
    sim.say("Đỗ, mở DoorFL → DoorWarnLevel Reminder")
    sim.inputs.doors["DoorFL"] = 1
    await sim.wait(3)
    sim.say("Chạy 20 km/h với cửa mở → Warning (> 3 km/h)")
    await sim.drive_to(20)
    await sim.hold(3)
    sim.say("Phanh dừng, cửa vẫn mở → Warning tắt khi < 2 km/h, về Reminder")
    await sim.stop_car()
    await sim.wait(2)
    sim.say("Đóng cửa → Off")
    sim.inputs.doors["DoorFL"] = 0
    await sim.wait(2)
    sim.say("ECU3 mất 3 s → BodyLost = 1, DoorWarnLevel Unknown")
    sim.ecu3.silent.set()
    await sim.wait(3)
    sim.ecu3.silent.clear()
    await sim.wait(2)
    await sim.gear("P")
    sim.say("Bấm Start lúc xe đứng → ra khỏi READY; tắt khoá điện")
    await sim.press_start()
    await sim.wait(1)
    sim.inputs.ignition = False
    await sim.wait(2)


SCENARIOS = {f.__name__: f for f in (
    tang_toc_phanh, mo_cua_khi_chay, mat_ecu, nhieu_canh_bao, khoa_mo_khoa, tu_khoa_15kmh, ecu3_im_lang,
    khoi_dong)}

# Kịch bản tự lo khoá điện/READY; các kịch bản còn lại được bật sẵn ở đầu mỗi vòng
MANUAL_POWER = {"khoi_dong"}


async def run(sim):
    scenario = SCENARIOS[sim.args.scenario]

    async def scenario_loop():
        lap = 0
        while True:
            lap += 1
            sim.reset_world()
            sim.say(f"=== {scenario.__name__} – vòng {lap} ===")
            if scenario.__name__ not in MANUAL_POWER:
                await sim.power_on()
            await scenario(sim)
            if sim.args.once:
                sim.say("Xong (--once)")
                return

    tasks = [asyncio.create_task(sim.gateway.run(sim.args.host, sim.args.port)),
             asyncio.create_task(sim.driver_loop()),
             asyncio.create_task(scenario_loop())]
    done_when = [tasks[0], tasks[2]]  # gateway lỗi hoặc kịch bản xong
    timeout = sim.args.duration if sim.args.duration > 0 else None
    done, _ = await asyncio.wait(done_when, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
    if sim.args.once and tasks[2] in done:
        await asyncio.sleep(1.0)  # để client nhận nốt vài gói cuối
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    for t in done:
        if not t.cancelled() and t.exception():
            raise t.exception()


def main():
    p = argparse.ArgumentParser(description="Bộ giả lập mạng ECU + gateway cho app CanHmi")
    p.add_argument("scenario", choices=SCENARIOS.keys(), help="kịch bản")
    p.add_argument("--once", action="store_true", help="chạy kịch bản một vòng rồi thoát")
    p.add_argument("--duration", type=float, default=0, help="tự thoát sau S giây (0 = chạy mãi)")
    p.add_argument("--ecu", choices=["ECU1_VCU", "ECU2_Pedal", "ECU3_Body"], default="ECU2_Pedal",
                   help="ECU bị mất trong kịch bản mat_ecu")
    p.add_argument("--lost-s", type=float, default=5.0, help="thời gian mất ECU trong mat_ecu, giây")
    p.add_argument("--soc", type=float, default=80.0, help="%% pin lúc đầu")
    p.add_argument("--ecu3-im-lang", action="store_true",
                   help="ECU3 bỏ qua mọi LockCommand trong suốt kịch bản bất kỳ")
    p.add_argument("-v", "--verbose", action="store_true", help="log chi tiết (DEBUG)")
    add_gateway_args(p)
    args = p.parse_args()
    if args.interface != "virtual":
        p.error("scenarios.py chỉ chạy với bus ảo; trên bus thật hãy chạy gateway.py")

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s.%(msecs)03d %(name)-10s %(message)s", datefmt="%H:%M:%S")
    sim = Sim(args)
    sim.start()
    try:
        timing.run(run(sim))
    except KeyboardInterrupt:
        log.info("Dừng (Ctrl+C)")
    finally:
        sim.stop()


if __name__ == "__main__":
    main()

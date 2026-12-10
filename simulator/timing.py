"""Đồng hồ và vòng asyncio chính xác cho giả lập.

Vấn đề đo được (Python 3.12, Windows): time.monotonic() — cũng là đồng hồ của asyncio — dùng
GetTickCount64, bước 15,6 ms. asyncio.sleep() ngắn hơn một bước trả về ngay, vòng lặp quay rỗng
và giữ GIL, làm các luồng ECU bị bỏ đói tới hơn 100 ms → gateway báo timeout giả.
Cách sửa: mọi mốc thời gian dùng time.perf_counter(); event loop cũng lấy giờ từ perf_counter.
Trên Linux (Jetson) cách này vô hại.
"""

import asyncio
import sys
import time

# Đồng hồ đơn điệu độ phân giải cao, dùng thay time.monotonic() trong toàn bộ simulator
now = time.perf_counter

# Giờ hệ thống (ms từ 1/1/1970) độ phân giải cao, dùng cho t_gw_ms và log hiệu năng (Q9).
# - Linux (Jetson): hỏi thẳng time.time(). Đồng hồ này mịn sẵn, và phải hỏi mỗi lần: dịch vụ can-gateway chạy
#   trước khi Jetson đồng bộ NTP, neo mốc lúc khởi động thì t_gw_ms sai mãi (09/12/2026 sai 17,2 giờ).
# - Windows, Python 3.12: time.time() nhảy bước khoảng 15,6 ms → đo dao động trễ sai. Phải neo mốc: lấy giờ hệ
#   thống MỘT lần lúc khởi động rồi cộng thời gian trôi theo perf_counter. Không theo kịp nếu giờ bị chỉnh giữa chừng.

def _make_wall_ms(platform):
    """Trả về hàm giờ hệ thống hợp với hệ điều hành (tách ra để unit test được cả hai nhánh)."""
    if platform != "win32":
        return lambda: int(time.time() * 1000)
    wall0, perf0 = time.time(), time.perf_counter()
    return lambda: int((wall0 + (time.perf_counter() - perf0)) * 1000)


# Giờ hệ thống hiện tại, mili giây (số nguyên)
wall_ms = _make_wall_ms(sys.platform)


def _precise_loop_class():
    base = asyncio.ProactorEventLoop if sys.platform == "win32" else asyncio.SelectorEventLoop

    class PreciseEventLoop(base):
        def __init__(self):
            super().__init__()
            # Thuộc tính nội bộ của asyncio: sai số đồng hồ của loop, mặc định lấy từ monotonic
            self._clock_resolution = time.get_clock_info("perf_counter").resolution

        def time(self):
            return time.perf_counter()

    return PreciseEventLoop


def run(coro):
    """Như asyncio.run() nhưng dùng event loop chạy theo perf_counter."""
    loop = _precise_loop_class()()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        try:
            pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
            for t in pending:
                t.cancel()
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.run_until_complete(loop.shutdown_asyncgens())
        finally:
            asyncio.set_event_loop(None)
            loop.close()

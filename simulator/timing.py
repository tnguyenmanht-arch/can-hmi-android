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

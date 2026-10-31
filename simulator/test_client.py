"""Client WebSocket để kiểm gateway mà không cần app: in JSON nhận được, gửi thử lệnh khoá.

  python test_client.py                          # in mọi gói
  python test_client.py --changes                # chỉ in tín hiệu đổi so với gói trước
  python test_client.py --count 100 --summary    # nhận 100 gói rồi in thống kê
  python test_client.py --send unlock --send-at 2 --changes
  python test_client.py --raw "{\"version\":1,\"cmd\":\"Pedal\",\"value\":1}"   # thử lệnh bị chặn
"""

import argparse
import asyncio
import json
import time

from websockets.asyncio.client import connect


def fmt_changes(prev, pkt):
    """Liệt kê tín hiệu/ECU đổi so với gói trước."""
    out = []
    for group in ("signals", "ecu"):
        old, new = (prev or {}).get(group, {}), pkt.get(group, {})
        for k, v in new.items():
            if prev is None or old.get(k) != v:
                out.append(f"{k}={json.dumps(v, ensure_ascii=False)}")
    return " ".join(out)


async def open_ws(args):
    """Kết nối; với --wait thì thử lại tới khi gateway lên (tối đa --wait giây)."""
    t_end = time.monotonic() + args.wait
    while True:
        try:
            return await connect(args.url, compression=None, open_timeout=5)
        except OSError:
            if time.monotonic() >= t_end:
                raise
            await asyncio.sleep(0.2)


async def main_async(args):
    stats = {"n": 0, "gaps": 0, "lat_ms": []}
    async with await open_ws(args) as ws:
        print(f"# Đã kết nối {args.url}")

        async def sender():
            seq = args.cmd_seq
            for i, value in enumerate(args.send):
                await asyncio.sleep(args.send_at if i == 0 else args.send_gap)
                cmd = {"version": 1, "cmd": "LockCommand", "value": value, "cmd_seq": seq}
                await ws.send(json.dumps(cmd))
                print(f"# GỬI {json.dumps(cmd)}")
                seq += 1
            for i, raw in enumerate(args.raw):
                await asyncio.sleep(args.send_at if i == 0 and not args.send else args.send_gap)
                await ws.send(raw)
                print(f"# GỬI (raw) {raw}")

        send_task = asyncio.create_task(sender())
        prev = None
        t_start = time.monotonic()
        async for text in ws:
            t_rx = time.time() * 1000
            pkt = json.loads(text)
            stats["n"] += 1
            if prev is not None and pkt["seq"] != prev["seq"] + 1:
                stats["gaps"] += 1
                print(f"# MẤT GÓI: seq {prev['seq']} → {pkt['seq']}")
            stats["lat_ms"].append(t_rx - pkt["t_gw_ms"])
            if args.changes:
                diff = fmt_changes(prev, pkt)
                if diff:
                    print(f"seq={pkt['seq']} {diff}")
            elif stats["n"] % args.every == 0:
                print(json.dumps(pkt, ensure_ascii=False, indent=2 if args.pretty else None))
            prev = pkt
            if args.count and stats["n"] >= args.count:
                break
        send_task.cancel()
        elapsed = time.monotonic() - t_start

    if args.summary and stats["n"]:
        lat = sorted(stats["lat_ms"])
        p95 = lat[min(len(lat) - 1, int(0.95 * len(lat)))]
        print(f"# Thống kê: {stats['n']} gói trong {elapsed:.1f} s ({stats['n'] / elapsed:.1f} gói/s), "
              f"mất gói {stats['gaps']} lần, trễ gateway→client p50 {lat[len(lat) // 2]:.1f} ms, "
              f"p95 {p95:.1f} ms (chỉ đúng khi client và gateway cùng một máy)")


def main():
    p = argparse.ArgumentParser(description="Client thử cho gateway WebSocket")
    p.add_argument("--url", default="ws://127.0.0.1:8765")
    p.add_argument("--wait", type=float, default=0, help="chờ gateway lên tối đa S giây")
    p.add_argument("--count", type=int, default=0, help="nhận N gói rồi thoát (0 = mãi)")
    p.add_argument("--every", type=int, default=1, help="chỉ in 1 trong mỗi K gói")
    p.add_argument("--pretty", action="store_true", help="in JSON nhiều dòng")
    p.add_argument("--changes", action="store_true", help="chỉ in tín hiệu đổi")
    p.add_argument("--summary", action="store_true", help="in thống kê khi thoát")
    p.add_argument("--send", action="append", default=[], choices=["lock", "unlock"],
                   help="gửi lệnh khoá (lặp lại được: --send lock --send unlock)")
    p.add_argument("--send-at", type=float, default=1.0, help="gửi lệnh đầu sau S giây")
    p.add_argument("--send-gap", type=float, default=2.0, help="khoảng cách giữa các lệnh, giây")
    p.add_argument("--cmd-seq", type=int, default=0, help="cmd_seq của lệnh đầu")
    p.add_argument("--raw", action="append", default=[], help="gửi nguyên văn một chuỗi (thử lệnh bị chặn)")
    args = p.parse_args()
    try:
        asyncio.run(main_async(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

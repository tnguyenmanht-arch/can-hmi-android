"""Trễ từ bus CAN tới app (A6): phần "bus → app" của Q4, và M-03 của ĐAKS (khung 0x080 → app).

Ghép 3 log theo số thứ tự gói (seq):
    candump.log  giờ từng khung trên bus           (đồng hồ Jetson)
    gw.csv       dòng SNAP: gói seq gửi lúc nào    (đồng hồ Jetson, gateway chạy với --perf-log)
    perf_*.csv   dòng PKT: app nhận gói seq lúc nào (đồng hồ điện thoại → trừ lệch đồng hồ)

Cách tính: mỗi lần một tín hiệu ĐỔI GIÁ TRỊ trên bus ở giờ t
    → gói đầu tiên gateway gửi sau t là gói mang giá trị mới (ảnh chụp luôn gồm mọi tín hiệu) → được seq
    → app nhận gói seq đó lúc nào → trễ = giờ app nhận (đã đổi về đồng hồ Jetson) − t.

Giới hạn cần ghi vào báo cáo:
  - Đây là bus → APP NHẬN GÓI. Q4 là bus → MÀN HÌNH, còn thêm vẽ + màn hình (1–3 khung 16,7 ms):
    kết luận Q4 chính thức phải quay camera 240 fps.
  - Khung tới sát trước lúc gateway chụp (< GUARD_MS) có thể chưa kịp vào gói đó. Với tín hiệu chu kỳ
    ta tính luôn sang gói kế tiếp (thiên về trễ LỚN hơn thật, không bao giờ đẹp hơn thật).

Chạy:
  python a6_latency.py perf_x.csv --gw gw.csv --candump candump.log --segments 1 \\
         --offset-file truoc.json sau.json --report q4_m03.md
"""

import argparse
import bisect
import re
import sys
from collections import defaultdict
from pathlib import Path

import clock_offset
from analyze_perf import fmt, num, percentile, read_csv, split_segments
from dbc_util import GATEWAY_NODE, load_db, range_checked, to_json_value
from gateway import ALERT_SIGNALS

GUARD_MS = 2.0          # xem docstring; gateway xử lý một khung dưới khoảng 1,3 ms (E5 của ĐAKS)
MAX_WAIT_MS = 200.0     # quá mức này mà gateway chưa gửi gói nào → gateway không chạy lúc đó, bỏ mẫu
Q4A_MS, Q4B_MS = 100.0, 150.0
M03_MESSAGE = "Pedal"   # 0x080

# Dạng candump -L: "(1796808416.952963) can0 100#6C0B230903000000"
CANDUMP_RE = re.compile(r"^\((\d+\.\d+)\)\s+\S+\s+([0-9A-Fa-f]+)#([0-9A-Fa-f]*)")


def read_candump(lines):
    """Log candump -L → [(giờ ms, ID, dữ liệu)], chỉ khung dữ liệu ID 11 bit (bỏ khung lỗi, dòng hỏng)."""
    out = []
    for ln in lines:
        m = CANDUMP_RE.match(ln)
        if m and len(m.group(2)) == 3 and len(m.group(3)) % 2 == 0:
            out.append((float(m.group(1)) * 1000, int(m.group(2), 16), bytes.fromhex(m.group(3))))
    return out


def signal_changes(db, frames):
    """{tên tín hiệu: [giờ ms mỗi lần đổi giá trị trên bus]} — đổi giá trị đúng như gateway làm."""
    changes, last = defaultdict(list), {}
    for t, frame_id, data in frames:
        try:
            msg = db.get_message_by_frame_id(frame_id)
            decoded = msg.decode(data, decode_choices=True)
        except Exception:               # ID lạ, khung thiếu byte: gateway cũng bỏ qua
            continue
        for s in msg.signals:
            if GATEWAY_NODE not in s.receivers:
                continue
            v = range_checked(s, to_json_value(s, decoded[s.name]))
            if s.name in last and last[s.name] != v:
                changes[s.name].append(t)
            last[s.name] = v
    return changes


def read_snaps(gw_rows):
    """Dòng SNAP → [(giờ gửi ms theo đồng hồ Jetson, seq)], mịn dưới 1 ms.
    t_wall_ms bị cắt xuống 1 ms; t_mono_ms có 3 số lẻ và chạy song song với nó → suy ra phần lẻ."""
    rows = [(num(r["t_wall_ms"]), num(r["t_mono_ms"]), num(r["seq"])) for r in gw_rows if r["kind"] == "SNAP"]
    rows = [r for r in rows if None not in r]
    if not rows:
        return []
    diff = [w - m for w, m, _ in rows]
    base = (max(diff) + min(diff) + 1) / 2      # giờ thật = t_mono + base, base nằm giữa hai cận này
    return sorted((m + base, int(s)) for _, m, s in rows)


def app_arrivals(segments):
    """{seq: (giờ app nhận theo đồng hồ điện thoại, t_gw_ms)} của các đoạn đã chọn."""
    return {int(num(r["seq"])): (num(r["t_wall_ms"]), num(r["t_gw_ms"]))
            for seg in segments for r in seg if num(r["t_gw_ms"]) is not None}


def latencies(changes, snaps, arrivals, offset):
    """Mỗi lần đổi giá trị → một mẫu (bus→gateway gửi, gateway gửi→app nhận), ms.
    Trả ({tín hiệu: [mẫu]}, số lần đổi mà app không nhận gói tương ứng trong lúc đo)."""
    t_snap = [t for t, _ in snaps]
    seqs = sorted(arrivals)
    out, missing = defaultdict(list), 0
    for name, times in changes.items():
        guard = 0.0 if name in ALERT_SIGNALS else GUARD_MS   # cảnh báo: gateway gửi ngay sau khung
        for t in times:
            i = bisect.bisect_left(t_snap, t + guard)
            if t < t_snap[0]:
                continue                                      # trước gói đầu tiên: gateway chưa chạy
            if i == len(snaps) or t_snap[i] - t > MAX_WAIT_MS:
                continue                                      # gateway không chạy lúc này
            ts, seq = snaps[i]
            hit = arrivals.get(seq)
            if hit is None or abs(hit[1] - ts) > 1000:        # cùng seq nhưng của lần chạy gateway khác
                if seqs and seqs[0] < seq < seqs[-1]:
                    missing += 1
                continue
            out[name].append((ts - t, hit[0] - offset(hit[1]) - ts))
    return out, missing


def clock_check(changes, snaps):
    """Giờ candump và gw.csv có cùng gốc không: sau mỗi lần cảnh báo đổi, gateway phải gửi gói trong vài ms.
    Trả trung vị (ms), hoặc None nếu không khớp lần nào."""
    t_snap = [t for t, _ in snaps]
    lag = []
    for name in ALERT_SIGNALS:
        for t in changes.get(name, []):
            i = bisect.bisect_left(t_snap, t)
            if i < len(snaps) and t_snap[i] - t <= MAX_WAIT_MS:
                lag.append(t_snap[i] - t)
    return percentile(lag, 50)


def stat(xs):
    if not xs:
        return "| 0 | — | — | — |"
    return f"| {len(xs)} | {fmt(percentile(xs, 50))} | {fmt(percentile(xs, 95))} | {fmt(max(xs))} |"


def report(samples, missing, lag, line):
    total = lambda names: [a + b for n in names for a, b in samples.get(n, [])]
    alert = [n for n in samples if n in ALERT_SIGNALS]
    cyc = [n for n in samples if n not in ALERT_SIGNALS]
    pedal = [s.name for s in load_db().get_message_by_name(M03_MESSAGE).signals if s.name in samples]
    every = [x for n in samples for x in samples[n]]
    out = ["# Trễ bus CAN → app (Q4 phần bus → app, M-03)\n",
           f"Lệch đồng hồ điện thoại − Jetson: {fmt(line.first.offset_ms)} → {fmt(line.last.offset_ms)} ms, "
           f"sai số ≤ ±{fmt(line.err_ms)} ms ({line.n} lần đo). **Mọi số dưới đây có cùng sai số này.**\n"]
    if line.warning():
        out.append(f"**Cảnh báo:** {line.warning()}.\n")
    if lag is not None and lag > 20:
        out.append(f"**Cảnh báo:** cảnh báo trên bus → gói gateway trung vị {fmt(lag)} ms (bình thường dưới 5 ms): "
                   "giờ candump và gw.csv có thể lệch nhau.\n")
    if any(b < -line.err_ms for _, b in every):
        out.append("**Cảnh báo:** có mẫu gateway → app âm quá sai số: lệch đồng hồ sai.\n")
    out += ["## Tổng hợp (ms)\n", "| Nhóm | Số mẫu | p50 | p95 | max |", "| --- | --- | --- | --- | --- |",
            "| Q4a: cảnh báo, đèn báo " + stat(total(alert)), "| Q4b: giá trị chu kỳ " + stat(total(cyc)),
            "| M-03: khung 0x080 → app " + stat(total(pedal)), ""]
    for name, names, lim in (("Q4a", alert, Q4A_MS), ("Q4b", cyc, Q4B_MS)):
        xs = total(names)
        if xs:
            p95 = percentile(xs, 95)
            out.append(f"- {name}: bus → app dùng {fmt(p95)} / {lim:.0f} ms (p95); còn {fmt(lim - p95)} ms cho vẽ + màn hình"
                       f" (1–3 khung, tối đa khoảng 50 ms). Kết luận {name} chính thức: camera.")
    out.append(f"- Lần đổi giá trị mà app không nhận được gói tương ứng (mất kết nối): {missing}.")
    out += ["\n## Tách đoạn (ms)\n", "| Đoạn | Số mẫu | p50 | p95 | max |", "| --- | --- | --- | --- | --- |"]
    for label, names in (("cảnh báo", alert), ("chu kỳ", cyc)):
        out.append(f"| Bus → gateway gửi ({label}) " + stat([a for n in names for a, _ in samples[n]]))
    out.append("| Gateway gửi → app nhận (Wi-Fi + app) " + stat([b for _, b in every]))
    out += ["\n## Từng tín hiệu: bus → app (ms)\n", "| Tín hiệu | Số mẫu | p50 | p95 | max |", "| --- | --- | --- | --- | --- |"]
    out += [f"| `{n}` " + stat(total([n])) for n in sorted(samples)]
    return "\n".join(out)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Trễ bus CAN → app (Q4 phần bus → app, M-03)")
    p.add_argument("app_csv", help="file perf_*.csv lấy từ điện thoại")
    p.add_argument("--gw", required=True, help="gw.csv (gateway.py --perf-log)")
    p.add_argument("--candump", required=True, help="log candump -L")
    p.add_argument("--offset-file", nargs="+", required=True, metavar="JSON", help="lệch đồng hồ trước / sau")
    p.add_argument("--segments", type=lambda s: [int(x) for x in s.split(",")], help="đoạn kết nối cần tính, vd 1")
    p.add_argument("--report", help="ghi kết quả ra file Markdown")
    args = p.parse_args()

    segs = split_segments(read_csv(args.app_csv))
    if args.segments:
        if not all(1 <= k <= len(segs) for k in args.segments):
            sys.exit(f"File chỉ có {len(segs)} đoạn (xem analyze_perf.py --list-segments).")
        segs = [segs[k - 1] for k in args.segments]
    with open(args.candump, encoding="ascii", errors="replace") as f:
        changes = signal_changes(load_db(), read_candump(f))
    snaps = read_snaps(read_csv(args.gw))
    line = clock_offset.load_line(args.offset_file)
    samples, missing = latencies(changes, snaps, app_arrivals(segs), line.at)
    if not samples:
        sys.exit("Không ghép được mẫu nào: ba log không trùng thời gian, hoặc đồng hồ gateway sai "
                 "(gateway khởi động trước khi Jetson đồng bộ NTP → chạy lại gateway rồi đo lại).")
    text = report(samples, missing, clock_check(changes, snaps), line)
    print(text)
    if args.report:
        Path(args.report).write_text(text + "\n", encoding="utf-8")
        print(f"\nĐã ghi báo cáo: {args.report}")


if __name__ == "__main__":
    main()

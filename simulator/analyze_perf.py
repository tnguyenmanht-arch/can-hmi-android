"""Phân tích log hiệu năng đường truyền (tiêu chí Q9) của app CanHmi và gateway.

Đầu vào:
  - File CSV của app: lấy từ điện thoại bằng
        adb pull /sdcard/Android/data/vn.edu.hust.canhmi/files/perf/
  - (Tuỳ chọn) file CSV của gateway: chạy scenarios.py / gateway.py với --perf-log gw.csv

Cách chạy:
  python analyze_perf.py perf_20261114_101500.csv --gw gw.csv
  python analyze_perf.py app.csv --gw gw.csv --offset-ms 37 --report ket_qua.md --plot hinh/
  python analyze_perf.py --measure-offset      # đo lệch đồng hồ điện thoại − máy tính qua adb

Chỉ số (định nghĩa và nguồn ngưỡng: docs/dacn-co-so-thong-so.md, mục Q9):
  Q9a tỉ lệ mất gói              ≤ 1e-3   (ITU-T Y.1541 lớp 0, IPLR)
  Q9b dao động trễ gateway→app   ≤ 50 ms  (Y.1541 lớp 0, IPDV: phân vị 99,9 % trừ trễ nhỏ nhất)
  Q9c trễ một chiều gateway→app  ≤ 100 ms (Y.1541 lớp 0, IPTD trung bình) — cần --offset-ms
  Q9d trễ khứ hồi lệnh khoá      p95 ≤ 1000 ms (khớp Q8b)
  Q9e khoảng cách gói, băng thông, thời gian kết nối lại — chỉ ghi số đo

Chỉ dùng thư viện chuẩn của Python; vẽ hình (--plot) cần matplotlib nếu đã cài.
"""

import argparse
import csv
import math
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

# Ngưỡng đạt (xem docstring)
LOSS_MAX = 1e-3
IPDV_MAX_MS = 50.0
OWD_MEAN_MAX_MS = 100.0
RTT_P95_MAX_MS = 1000.0
MIN_PACKETS = 10_000          # số gói tối thiểu để kết luận Q9a / Q9b
MIN_COMMANDS = 50             # số lệnh tối thiểu để kết luận Q9d
DRIFT_WINDOW_S = 10.0         # cửa sổ lấy trễ nhỏ nhất khi bù trôi đồng hồ


# ---------- tiện ích thống kê ----------

def percentile(values, p):
    """Phân vị p (0–100), nội suy tuyến tính như numpy; danh sách rỗng → None."""
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (k - lo)


def summary(values):
    """n, nhỏ nhất, trung bình, p50, p95, p99, p99,9, lớn nhất."""
    if not values:
        return None
    return {"n": len(values), "min": min(values), "mean": sum(values) / len(values),
            "p50": percentile(values, 50), "p95": percentile(values, 95), "p99": percentile(values, 99),
            "p99.9": percentile(values, 99.9), "max": max(values)}


def fmt(x, nd=1):
    """Số → chữ, dấu thập phân kiểu Việt Nam (phẩy); None → "—"."""
    return "—" if x is None else f"{x:.{nd}f}".replace(".", ",")


def fmt_summary(s, unit="ms"):
    if s is None:
        return "không có dữ liệu"
    return (f"n={s['n']}  min={fmt(s['min'])}  tb={fmt(s['mean'])}  p50={fmt(s['p50'])}  "
            f"p95={fmt(s['p95'])}  p99={fmt(s['p99'])}  p99,9={fmt(s['p99.9'])}  max={fmt(s['max'])} {unit}")


def linear_fit(xs, ys):
    """Hồi quy tuyến tính y = a + b·x; ít hơn 2 điểm thì trả (min y, 0)."""
    n = len(xs)
    if n < 2:
        return (min(ys) if ys else 0.0), 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return my, 0.0
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


# ---------- đọc file ----------

def num(v):
    """Ô CSV → số; ô trống → None."""
    if v is None or v == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------- phân tích log app ----------

def split_segments(app_rows):
    """Chia các gói PKT thành từng đoạn kết nối liên tục.
    Cắt đoạn khi: có LINK_DOWN, hoặc seq nhỏ lại (gateway khởi động lại)."""
    segments, cur, prev_seq = [], [], None
    for r in app_rows:
        kind = r["kind"]
        if kind == "LINK_DOWN":
            if cur:
                segments.append(cur)
            cur, prev_seq = [], None
        elif kind == "PKT":
            seq = num(r["seq"])
            if seq is None:
                continue                      # gói hỏng: không có seq
            if prev_seq is not None and seq <= prev_seq:
                segments.append(cur)          # gateway khởi động lại
                cur = []
            cur.append(r)
            prev_seq = seq
    if cur:
        segments.append(cur)
    return [s for s in segments if s]


def loss_stats(segments):
    """Q9a: đếm seq thiếu trong từng đoạn; gói thiếu giữa hai đoạn (lúc mất kết nối) tính riêng."""
    received = lost = 0
    outage_lost = 0
    for i, seg in enumerate(segments):
        seqs = [int(num(r["seq"])) for r in seg]
        received += len(seqs)
        for a, b in zip(seqs, seqs[1:]):
            if b > a + 1:
                lost += b - a - 1
        if i > 0:
            prev_last = int(num(segments[i - 1][-1]["seq"]))
            if seqs[0] > prev_last + 1:
                outage_lost += seqs[0] - prev_last - 1
    expected = received + lost
    return {"received": received, "lost": lost, "expected": expected,
            "ratio": (lost / expected) if expected else None, "outage_lost": outage_lost}


def gap_stats(segments):
    """Q9e: khoảng cách giữa hai gói liên tiếp tại app (ms), trong từng đoạn."""
    gaps = []
    for seg in segments:
        t = [num(r["t_mono_ms"]) for r in seg]
        gaps += [b - a for a, b in zip(t, t[1:])]
    return gaps


def raw_delays(segments):
    """Trễ thô từng gói = giờ nhận ở điện thoại − t_gw_ms (còn chứa lệch đồng hồ hai máy)."""
    out = []   # (t_gw_ms, trễ thô)
    for seg in segments:
        for r in seg:
            tw, tg = num(r["t_wall_ms"]), num(r["t_gw_ms"])
            if tw is not None and tg is not None:
                out.append((tg, tw - tg))
    return out


def ipdv(delays):
    """Q9b: dao động trễ kiểu Y.1541 — trễ trừ trễ nhỏ nhất.
    Lệch đồng hồ cố định tự triệt tiêu. Trôi đồng hồ (hai máy chạy nhanh chậm khác nhau)
    được bù bằng đường thẳng đi qua trễ nhỏ nhất của từng cửa sổ 10 s."""
    if len(delays) < 2:
        return None, None
    t0 = delays[0][0]
    windows = defaultdict(list)
    for tg, d in delays:
        windows[int((tg - t0) / 1000 / DRIFT_WINDOW_S)].append((tg, d))
    xs, ys = [], []
    for pts in windows.values():
        tg, d = min(pts, key=lambda p: p[1])
        xs.append(tg - t0)
        ys.append(d)
    a, b = linear_fit(xs, ys)
    detrended = [d - (a + b * (tg - t0)) for tg, d in delays]
    m = min(detrended)
    drift_ppm = b * 1e6
    return [d - m for d in detrended], drift_ppm


def reconnect_times(app_rows):
    """Q9e: từ LINK_DOWN tới LINK_UP kế tiếp (s)."""
    out, down_at = [], None
    for r in app_rows:
        if r["kind"] == "LINK_DOWN":
            down_at = num(r["t_mono_ms"])
        elif r["kind"] == "LINK_UP" and down_at is not None:
            out.append((num(r["t_mono_ms"]) - down_at) / 1000.0)
            down_at = None
    return out


def bandwidth(segments):
    """Q9e: tổng byte và gói chia cho thời gian các đoạn kết nối."""
    total_b = total_n = 0
    dur_ms = 0.0
    for seg in segments:
        b = [num(r["bytes"]) or 0 for r in seg]
        total_b += sum(b)
        total_n += len(seg)
        if len(seg) > 1:
            dur_ms += num(seg[-1]["t_mono_ms"]) - num(seg[0]["t_mono_ms"])
    if dur_ms <= 0:
        return None
    s = dur_ms / 1000.0
    return {"kB_s": total_b / 1024 / s, "pkt_s": total_n / s, "avg_bytes": total_b / total_n, "duration_s": s}


def lock_stats(app_rows):
    """Q9d: các dòng LOCK_END → trễ khứ hồi theo kết quả."""
    ends = [r for r in app_rows if r["kind"] == "LOCK_END"]
    by_result = defaultdict(list)
    for r in ends:
        by_result[r["result"]].append(num(r["dt_ms"]))
    answered = by_result["DONE"] + by_result["REJECTED"] + by_result["ALREADY_IN_STATE"]
    rtt_by_seq = {int(num(r["cmd_seq"])): num(r["dt_ms"]) for r in ends
                  if r["result"] in ("DONE", "REJECTED", "ALREADY_IN_STATE") and num(r["cmd_seq"]) is not None}
    return answered, by_result, rtt_by_seq


# ---------- phân tích log gateway ----------

def gateway_stats(gw_rows):
    """Khoảng cách gửi ở gateway (chỉ gói theo chu kỳ) và đoạn gateway → ECU3 → gateway của từng lệnh."""
    snaps = [r for r in gw_rows if r["kind"] == "SNAP"]
    periodic = [num(r["t_mono_ms"]) for r in snaps if r["event"] == "0"]
    send_gaps = [b - a for a, b in zip(periodic, periodic[1:])]
    n_event = sum(1 for r in snaps if r["event"] == "1")

    # Ghép CMD với ECHO kế tiếp có cùng số đếm
    seg_by_seq = {}
    pending = []   # (cmd_seq, counter, t_mono)
    for r in gw_rows:
        if r["kind"] == "CMD":
            pending.append((int(num(r["cmd_seq"])), int(num(r["counter"])), num(r["t_mono_ms"])))
        elif r["kind"] == "ECHO" and num(r["echo"]) is not None:
            echo = int(num(r["echo"]))
            for item in list(pending):
                if item[1] == echo:
                    seg_by_seq[item[0]] = num(r["t_mono_ms"]) - item[2]
                    pending.remove(item)
                    break
    return {"send_gaps": send_gaps, "n_snap": len(snaps), "n_event": n_event, "ecu_seg": seg_by_seq}


# ---------- đo lệch đồng hồ qua adb ----------

def measure_offset(samples=20):
    """Lệch đồng hồ = giờ điện thoại − giờ máy tính (ms), lấy mẫu có thời gian khứ hồi adb ngắn nhất.
    Cần adb trong PATH và điện thoại đang cắm. Kết quả dùng cho --offset-ms."""
    best = None
    for _ in range(samples):
        t1 = time.time() * 1000
        out = subprocess.run(["adb", "shell", "date", "+%s%3N"], capture_output=True, text=True).stdout.strip()
        t2 = time.time() * 1000
        if not out.isdigit() or len(out) != 13:
            sys.exit(f"Điện thoại trả '{out}', không phải mili giây. Dùng cách đồng bộ NTP trong tài liệu Q9.")
        rtt = t2 - t1
        off = int(out) - (t1 + t2) / 2
        if best is None or rtt < best[0]:
            best = (rtt, off)
    print(f"Lệch đồng hồ điện thoại − máy tính: {best[1]:.1f} ms (sai số ≤ ±{best[0] / 2:.1f} ms)")
    print(f"Dùng: --offset-ms {best[1]:.0f}")


# ---------- báo cáo ----------

def verdict(ok):
    return "—" if ok is None else ("ĐẠT" if ok else "KHÔNG ĐẠT")


def analyze(args):
    app = read_csv(args.app_csv)
    segs = split_segments(app)
    lines = []
    out = lines.append

    out(f"# Kết quả đo hiệu năng đường truyền (Q9)\n")
    out(f"File app: `{Path(args.app_csv).name}`" + (f" · file gateway: `{Path(args.gw).name}`" if args.gw else ""))
    out("")

    # Q9a
    L = loss_stats(segs)
    q9a_ok = None if L["ratio"] is None else (L["ratio"] <= LOSS_MAX)
    # Q9b
    delays = raw_delays(segs)
    dv, drift = ipdv(delays)
    dv_s = summary(dv)
    q9b_ok = None if dv_s is None else (dv_s["p99.9"] <= IPDV_MAX_MS)
    # Q9c
    owd_s = None
    if args.offset_ms is not None and delays:
        owd_s = summary([d - args.offset_ms for _, d in delays])
    q9c_ok = None if owd_s is None else (owd_s["mean"] <= OWD_MEAN_MAX_MS)
    # Q9d
    answered, by_result, rtt_by_seq = lock_stats(app)
    rtt_s = summary(answered)
    q9d_ok = None if rtt_s is None else (rtt_s["p95"] <= RTT_P95_MAX_MS)
    # Q9e
    gaps = gap_stats(segs)
    gap_s = summary(gaps)
    bw = bandwidth(segs)
    rec = reconnect_times(app)

    few_pkts = L["received"] < MIN_PACKETS
    few_cmds = (rtt_s is None) or rtt_s["n"] < MIN_COMMANDS

    out("## Tổng hợp\n")
    out("| Tiêu chí | Ngưỡng | Đo được | Kết luận |")
    out("| --- | --- | --- | --- |")
    out(f"| Q9a Tỉ lệ mất gói | ≤ 0,1 % | {fmt(L['ratio'] * 100 if L['ratio'] is not None else None, 3)} % "
        f"({L['lost']}/{L['expected']} gói) | {verdict(q9a_ok)}{' (chưa đủ 10 000 gói)' if few_pkts else ''} |")
    out(f"| Q9b Dao động trễ gateway→app (p99,9 − min) | ≤ 50 ms | "
        f"{fmt(dv_s['p99.9'] if dv_s else None)} ms | {verdict(q9b_ok)}{' (chưa đủ 10 000 gói)' if few_pkts else ''} |")
    out(f"| Q9c Trễ một chiều gateway→app (trung bình) | ≤ 100 ms | "
        f"{fmt(owd_s['mean'] if owd_s else None)} ms | "
        f"{verdict(q9c_ok) if owd_s else 'chưa đo (cần --offset-ms)'} |")
    out(f"| Q9d Trễ khứ hồi lệnh khoá (p95) | ≤ 1000 ms | "
        f"{fmt(rtt_s['p95'] if rtt_s else None)} ms ({rtt_s['n'] if rtt_s else 0} lệnh) | "
        f"{verdict(q9d_ok)}{' (chưa đủ 50 lệnh)' if few_cmds else ''} |")
    out("")

    out("## Chi tiết\n")
    out(f"- Gói nhận: {L['received']} trong {len(segs)} đoạn kết nối; mất trong lúc đang kết nối: {L['lost']}; "
        f"không nhận được trong lúc mất kết nối: {L['outage_lost']} (không tính vào Q9a).")
    out(f"- Q9b dao động trễ (ms): {fmt_summary(dv_s)}")
    if drift is not None:
        out(f"  - Trôi đồng hồ hai máy đã bù: {drift:.0f} ppm (bình thường dưới khoảng 100 ppm).")
    if owd_s:
        out(f"- Q9c trễ một chiều (ms, lệch đồng hồ {args.offset_ms:g} ms): {fmt_summary(owd_s)}")
    out(f"- Q9d trễ khứ hồi lệnh có trả lời (ms): {fmt_summary(rtt_s)}")
    counts = ", ".join(f"{k}: {len(v)}" for k, v in sorted(by_result.items())) or "không có lệnh nào"
    out(f"  - Số lệnh theo kết quả: {counts}")
    out(f"- Q9e khoảng cách giữa hai gói tại app (ms): {fmt_summary(gap_s)}")
    if gap_s:
        suggest = math.ceil(gap_s["p99.9"] / 50.0) * 50
        out(f"  - Gợi ý ngưỡng mất kết nối theo spec mục 9 (trên p99,9, làm tròn lên bội 50 ms): "
            f"{suggest} ms (đang dùng 500 ms). Lớn nhất đo được: {fmt(gap_s['max'])} ms.")
    if bw:
        out(f"- Q9e băng thông: {bw['kB_s']:.1f} kB/s, {bw['pkt_s']:.1f} gói/s, "
            f"trung bình {bw['avg_bytes']:.0f} byte/gói, tổng thời gian đo {bw['duration_s'] / 60:.1f} phút.")
    out(f"- Q9e thời gian kết nối lại (s, từ lúc báo mất tới lúc có lại): "
        f"{', '.join(f'{x:.2f}' for x in rec) if rec else 'không có lần mất kết nối nào'}")

    if args.gw:
        g = gateway_stats(read_csv(args.gw))
        out("\n## Phía gateway\n")
        out(f"- Gói gửi: {g['n_snap']} (trong đó {g['n_event']} gói gửi ngay vì cảnh báo đổi).")
        out(f"- Khoảng cách gửi theo chu kỳ (ms): {fmt_summary(summary(g['send_gaps']))}")
        out("  - So với khoảng cách nhận ở app để biết dao động do gateway hay do mạng.")
        seg = g["ecu_seg"]
        if seg:
            out(f"- Đoạn gateway → CAN → ECU3 → gateway (ms): {fmt_summary(summary(list(seg.values())))}")
            both = [(rtt_by_seq[k], seg[k]) for k in rtt_by_seq if k in seg]
            if both:
                net = [r - s for r, s in both]
                out(f"- Phần còn lại của trễ khứ hồi (app ↔ gateway qua mạng + xử lý trong app, ms): "
                    f"{fmt_summary(summary(net))}")

    report = "\n".join(lines)
    print(report)
    if args.report:
        Path(args.report).write_text(report + "\n", encoding="utf-8")
        print(f"\nĐã ghi báo cáo: {args.report}")
    if args.plot:
        plot(args.plot, gaps, dv, answered)


def plot(folder, gaps, dv, rtts):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Chưa cài matplotlib nên bỏ qua phần vẽ hình (cài: pip install matplotlib).")
        return
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, data, title, xlabel in (
        ("q9e_khoang_cach_goi.png", gaps, "Khoảng cách giữa hai gói tại app", "ms"),
        ("q9b_dao_dong_tre.png", dv, "Dao động trễ gateway → app (trễ − trễ nhỏ nhất)", "ms"),
        ("q9d_tre_khu_hoi_lenh.png", rtts, "Trễ khứ hồi lệnh khoá", "ms"),
    ):
        if not data:
            continue
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.hist(data, bins=60)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("số mẫu")
        ax.set_yscale("log")
        fig.tight_layout()
        fig.savefig(folder / name, dpi=150)
        plt.close(fig)
    print(f"Đã vẽ hình vào {folder}/")


def main():
    p = argparse.ArgumentParser(description="Phân tích log hiệu năng đường truyền (Q9)")
    p.add_argument("app_csv", nargs="?", help="file perf_*.csv lấy từ điện thoại")
    p.add_argument("--gw", help="file log gateway (--perf-log khi chạy scenarios.py / gateway.py)")
    p.add_argument("--offset-ms", type=float, default=None,
                   help="lệch đồng hồ điện thoại − gateway (ms), để tính Q9c")
    p.add_argument("--report", help="ghi kết quả ra file Markdown")
    p.add_argument("--plot", help="thư mục lưu hình (cần matplotlib)")
    p.add_argument("--measure-offset", action="store_true",
                   help="đo lệch đồng hồ điện thoại − máy tính qua adb rồi thoát")
    args = p.parse_args()
    if args.measure_offset:
        measure_offset()
        return
    if not args.app_csv:
        p.error("cần file CSV của app")
    analyze(args)


if __name__ == "__main__":
    main()

"""Phân tích log hiệu năng đường truyền (tiêu chí Q9) của app CanHmi và gateway.

Đầu vào:
  - File CSV của app: lấy từ điện thoại bằng
        adb pull /sdcard/Android/data/vn.edu.hust.canhmi/files/perf/
  - (Tuỳ chọn) file CSV của gateway: chạy scenarios.py / gateway.py với --perf-log gw.csv

Cách chạy:
  python analyze_perf.py perf_20261114_101500.csv --gw gw.csv
  python analyze_perf.py app.csv --gw gw.csv --offset-ms 37 --report ket_qua.md --plot hinh/
  python analyze_perf.py --measure-offset      # đo lệch đồng hồ điện thoại − máy tính qua adb
  Gateway chạy trên Jetson (docs/do-kiem/a6-runbook.md):
  python analyze_perf.py --measure-offset --ssh nmt@192.168.1.8 --save truoc.json
  python analyze_perf.py app.csv --gw gw.csv --list-segments      # log có mấy đoạn kết nối
  python analyze_perf.py app.csv --gw gw.csv --segments 1 --offset-file truoc.json sau.json

Chỉ số (định nghĩa và nguồn ngưỡng: docs/dacn-co-so-thong-so.md, mục Q9):
  Q9a tỉ lệ mất gói              ≤ 1e-3   (ITU-T Y.1541 lớp 0, IPLR)
  Q9b dao động trễ gateway→app   ≤ 50 ms  (Y.1541 lớp 0, IPDV: phân vị 99,9 % trừ trễ nhỏ nhất)
  Q9c trễ một chiều gateway→app  ≤ 100 ms (Y.1541 lớp 0, IPTD trung bình) — cần --offset-ms
  Q9d trễ khứ hồi lệnh khoá      p95 ≤ 1000 ms (khớp Q8b)
  Q8b mọi lệnh khoá có xác nhận của ECU3 trong ≤ 1,0 s (lệnh không phản hồi tính là không đạt)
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

import clock_offset

# Ngưỡng đạt (xem docstring)
LOSS_MAX = 1e-3
IPDV_MAX_MS = 50.0
OWD_MEAN_MAX_MS = 100.0
RTT_P95_MAX_MS = 1000.0
MIN_PACKETS = 10_000          # số gói tối thiểu để kết luận Q9a / Q9b
MIN_COMMANDS = 50             # số lệnh tối thiểu để kết luận Q9d
DRIFT_WINDOW_S = 10.0         # cửa sổ lấy trễ nhỏ nhất khi bù trôi đồng hồ
LOCK_TAIL_MS = 1500.0         # lệnh khoá kết thúc sau gói cuối của đoạn tối đa chừng này vẫn thuộc đoạn đó
ECHO_MAX_MS = 2000.0          # ECHO tới muộn hơn mức này không thể là của lệnh đang chờ (app đã báo lỗi ở 1,0 s)
NEG_DELAY_MS = 10.0           # trễ một chiều âm quá mức này (cộng sai số) → lệch đồng hồ sai, không kết luận
CLOCK_JUMP_MS = 50.0          # giờ hệ thống điện thoại nhảy quá mức này so với đồng hồ đơn điệu → cảnh báo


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


def ipdv_by_segment(segments):
    """Q9b cho log có đổi mạng: trễ nhỏ nhất và trôi đồng hồ tính RIÊNG từng đoạn rồi mới gộp.
    Gộp chung thì sai: mỗi mạng có trễ nhỏ nhất riêng, và gateway chạy lại thì t_gw_ms đổi gốc giờ
    (đã gặp: gateway chạy bằng dịch vụ trên Jetson lệch 17 giờ vì khởi động trước khi có NTP).
    Trả (mọi giá trị dao động trễ, danh sách trôi ppm theo đoạn)."""
    values, drifts = [], []
    for seg in segments:
        dv, ppm = ipdv(raw_delays([seg]))
        if dv is not None:
            values += dv
            drifts.append(ppm)
    return values, drifts


def rows_in_segments(app_rows, segments):
    """Các dòng LOCK_* thuộc những đoạn đã chọn (so theo đồng hồ đơn điệu của điện thoại)."""
    spans = [(num(s[0]["t_mono_ms"]), num(s[-1]["t_mono_ms"]) + LOCK_TAIL_MS) for s in segments]
    out = []
    for r in app_rows:
        t = num(r["t_mono_ms"])
        if r["kind"].startswith("LOCK_") and t is not None and any(a <= t <= b for a, b in spans):
            out.append(r)
    return out


def gw_rows_in_segments(gw_rows, segments):
    """Các dòng log gateway cùng thời gian với những đoạn đã chọn (so t_wall_ms của gateway với t_gw_ms)."""
    spans = [(num(s[0]["t_gw_ms"]), num(s[-1]["t_gw_ms"]) + LOCK_TAIL_MS) for s in segments]
    return [r for r in gw_rows
            if num(r["t_wall_ms"]) is not None and any(a <= num(r["t_wall_ms"]) <= b for a, b in spans)]


def clock_jumps(segments):
    """Giờ hệ thống điện thoại có bị chỉnh giữa chừng không: (t_wall − t_mono) phải gần như không đổi.
    Lấy trung vị từng cửa sổ 10 s rồi so các cửa sổ liền nhau. Trả danh sách bước nhảy (ms)."""
    wins = defaultdict(list)
    for seg in segments:
        for r in seg:
            m, w = num(r["t_mono_ms"]), num(r["t_wall_ms"])
            if m is not None and w is not None:
                wins[int(m / 1000 / DRIFT_WINDOW_S)].append(w - m)
    med = [percentile(wins[k], 50) for k in sorted(wins)]
    # Nhảy giờ giữa cửa sổ làm cửa sổ đó mang giá trị trung gian (một bước bị chẻ làm hai)
    # → cộng dồn các bước liền nhau đáng kể (> 5 ms; trôi thạch anh chỉ cỡ 1 ms mỗi cửa sổ) rồi mới so ngưỡng
    jumps, run = [], 0.0
    for d in [b - a for a, b in zip(med, med[1:])] + [0.0]:
        if abs(d) > 5.0:
            run += d
        else:
            if abs(run) > CLOCK_JUMP_MS:
                jumps.append(run)
            run = 0.0
    return jumps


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


def lock_confirm_stats(lock_rows):
    """Q8b: bao nhiêu lệnh được ECU3 xác nhận trong ≤ 1,0 s.
    Lệnh bị bấm đè (bấm tiếp khi đang chờ) không có LOCK_END → đếm riêng, không tính đạt hay không."""
    sent = {int(num(r["cmd_seq"])) for r in lock_rows if r["kind"] == "LOCK_SENT"}
    ends = [r for r in lock_rows if r["kind"] == "LOCK_END"]
    ok = sum(1 for r in ends if r["result"] in ("DONE", "REJECTED", "ALREADY_IN_STATE")
             and num(r["dt_ms"]) <= RTT_P95_MAX_MS)
    ended = {int(num(r["cmd_seq"])) for r in ends}
    return {"total": len(ends), "ok": ok, "overwritten": len(sent - ended)}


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
            # Lệnh chờ quá lâu thì bỏ: số đếm quay vòng 15, để lại sẽ ghép nhầm với lệnh thứ 15 sau đó
            pending = [x for x in pending if num(r["t_mono_ms"]) - x[2] <= ECHO_MAX_MS]
            for item in list(pending):
                if item[1] == echo:
                    seg_by_seq[item[0]] = num(r["t_mono_ms"]) - item[2]
                    pending.remove(item)
                    break
    return {"send_gaps": send_gaps, "n_snap": len(snaps), "n_event": n_event, "ecu_seg": seg_by_seq}


# ---------- đo lệch đồng hồ qua adb ----------

def measure_offset(samples=20, adb=None):
    """Lệch đồng hồ = giờ điện thoại − giờ máy tính (ms), lấy mẫu có thời gian khứ hồi adb ngắn nhất.
    Cần adb trong PATH và điện thoại đang cắm. Kết quả dùng cho --offset-ms."""
    adb = clock_offset.find_adb(adb)
    best = None
    for _ in range(samples):
        t1 = time.time() * 1000
        out = subprocess.run([adb, "shell", "date", "+%s%3N"], capture_output=True, text=True).stdout.strip()
        t2 = time.time() * 1000
        if not out.isdigit() or len(out) != 13:
            sys.exit(f"Điện thoại trả '{out}', không phải mili giây. Dùng cách đồng bộ NTP trong tài liệu Q9.")
        rtt = t2 - t1
        off = int(out) - (t1 + t2) / 2
        if best is None or rtt < best[0]:
            best = (rtt, off)
    print(f"Lệch đồng hồ điện thoại − máy tính: {best[1]:.1f} ms (sai số ≤ ±{best[0] / 2:.1f} ms)")
    print(f"Dùng: --offset-ms {best[1]:.0f}")


def measure_offset_jetson(ssh_host, save=None, adb=None):
    """Lệch điện thoại − Jetson: hỏi giờ Jetson qua ssh, điện thoại qua adb (xem clock_offset.py)."""
    point, ph, je = clock_offset.measure(ssh_host, adb)
    print(f"RTT nhỏ nhất: Jetson (ssh) {je.rtt:.1f} ms, điện thoại (adb) {ph.rtt:.1f} ms")
    print(f"Lệch đồng hồ điện thoại − Jetson: {point.offset_ms:.1f} ms (sai số ≤ ±{point.err_ms:.1f} ms)")
    slew = clock_offset.jetson_slew(ssh_host)
    if slew is None:
        print("CẢNH BÁO: không đọc được trạng thái chỉnh giờ của Jetson")
    elif slew.wait_s:
        print(f"CHƯA ĐO ĐƯỢC: Jetson đang tự chỉnh giờ, còn {abs(slew.left_ms):.1f} ms. "
              f"Chờ {max(1, math.ceil(slew.wait_s / 60))} phút rồi đo lại")
    else:
        print("Đồng hồ Jetson đã yên")
    if save:
        clock_offset.save_point(save, point)
        print(f"Đã ghi {save}")


# ---------- báo cáo ----------

def segment_table(segments):
    """Bảng các đoạn kết nối, để biết đoạn nào là hotspot / Wi-Fi nhà (so với giờ ghi trong runbook)."""
    rows = ["| Đoạn | Bắt đầu (giờ điện thoại) | Dài (s) | Số gói | seq đầu–cuối |", "| --- | --- | --- | --- | --- |"]
    for k, s in enumerate(segments, 1):
        start = time.strftime("%d/%m %H:%M:%S", time.localtime(num(s[0]["t_wall_ms"]) / 1000))
        dur = (num(s[-1]["t_mono_ms"]) - num(s[0]["t_mono_ms"])) / 1000
        rows.append(f"| {k} | {start} | {fmt(dur)} | {len(s)} | {s[0]['seq']}–{s[-1]['seq']} |")
    return rows


def verdict(ok):
    return "—" if ok is None else ("ĐẠT" if ok else "KHÔNG ĐẠT")


def analyze(args):
    app = read_csv(args.app_csv)
    all_segs = split_segments(app)
    if not all_segs:
        sys.exit("Không có gói PKT nào trong file app.")
    if args.list_segments:
        print("\n".join(segment_table(all_segs)))
        return
    segs = all_segs
    if args.segments:
        wrong = [k for k in args.segments if not 1 <= k <= len(all_segs)]
        if wrong:
            sys.exit(f"Không có đoạn {wrong}; file có {len(all_segs)} đoạn (xem --list-segments).")
        segs = [all_segs[k - 1] for k in args.segments]
    lock_rows = rows_in_segments(app, segs)
    offset = None                       # hàm: t_gw_ms → lệch đồng hồ (ms)
    offset_err, offset_text, offset_warn = 0.0, "", None
    if args.offset_file:
        line = clock_offset.load_line(args.offset_file)
        offset, offset_err, offset_warn = line.at, line.err_ms, line.warning()
        offset_text = (f"lệch đồng hồ {fmt(line.first.offset_ms)} → {fmt(line.last.offset_ms)} ms, "
                       f"sai số ≤ ±{fmt(line.err_ms)} ms, {line.n} lần đo")
    elif args.offset_ms is not None:
        offset, offset_text = (lambda _t: args.offset_ms), f"lệch đồng hồ {args.offset_ms:g} ms"
    lines = []
    out = lines.append

    out(f"# Kết quả đo hiệu năng đường truyền (Q9)\n")
    out(f"File app: `{Path(args.app_csv).name}`" + (f" · file gateway: `{Path(args.gw).name}`" if args.gw else ""))
    out("")
    if len(all_segs) > 1:
        chosen = ", ".join(map(str, args.segments)) if args.segments else "tất cả"
        out(f"File có {len(all_segs)} đoạn kết nối (đổi mạng hoặc mất kết nối); tính trên đoạn: **{chosen}**.\n")
        lines.extend(segment_table(all_segs))
        out("")
        if not args.segments:
            out("**Chú ý:** các đoạn có thể thuộc mạng khác nhau. Chọn đoạn cần tính bằng `--segments`.\n")
    for j in clock_jumps(segs):
        out(f"**Cảnh báo:** giờ hệ thống điện thoại nhảy {fmt(j)} ms giữa lượt → Q9b, Q9c không đáng tin.\n")
    if offset_warn:
        out(f"**Cảnh báo:** {offset_warn}.\n")

    # Q9a
    L = loss_stats(segs)
    q9a_ok = None if L["ratio"] is None else (L["ratio"] <= LOSS_MAX)
    # Q9b
    delays = raw_delays(segs)
    dv, drifts = ipdv_by_segment(segs)
    dv_s = summary(dv)
    q9b_ok = None if dv_s is None else (dv_s["p99.9"] <= IPDV_MAX_MS)
    # Q9c
    owd_s = None
    if offset is not None and delays:
        owd_s = summary([d - offset(tg) for tg, d in delays])
    # Gói không thể tới trước khi gửi: trễ âm nghĩa là lệch đồng hồ sai (hoặc lẫn gateway khác) → không kết luận
    owd_bad = owd_s is not None and owd_s["min"] < -(NEG_DELAY_MS + offset_err)
    q9c_ok = None if owd_s is None or owd_bad else (owd_s["mean"] <= OWD_MEAN_MAX_MS)
    # Q9d
    answered, by_result, rtt_by_seq = lock_stats(lock_rows)
    confirm = lock_confirm_stats(lock_rows)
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
        f"{'KHÔNG KẾT LUẬN (trễ âm: lệch đồng hồ sai)' if owd_bad else verdict(q9c_ok) if owd_s else 'chưa đo (cần --offset-file)'} |")
    out(f"| Q9d Trễ khứ hồi lệnh khoá (p95) | ≤ 1000 ms | "
        f"{fmt(rtt_s['p95'] if rtt_s else None)} ms ({rtt_s['n'] if rtt_s else 0} lệnh) | "
        f"{verdict(q9d_ok)}{' (chưa đủ 50 lệnh)' if few_cmds else ''} |")
    q8b_ok = None if confirm["total"] == 0 else confirm["ok"] == confirm["total"]
    out(f"| Q8b ECU3 xác nhận lệnh trong ≤ 1,0 s | mọi lệnh | {confirm['ok']}/{confirm['total']} lệnh | "
        f"{verdict(q8b_ok)}{' (chưa đủ 50 lệnh)' if few_cmds else ''} |")
    out("")

    out("## Chi tiết\n")
    out(f"- Gói nhận: {L['received']} trong {len(segs)} đoạn kết nối; mất trong lúc đang kết nối: {L['lost']}; "
        f"không nhận được trong lúc mất kết nối: {L['outage_lost']} (không tính vào Q9a).")
    out(f"- Q9b dao động trễ (ms): {fmt_summary(dv_s)}")
    if drifts:
        out(f"  - Trôi đồng hồ hai máy đã bù (theo đoạn): {', '.join(f'{x:.0f}' for x in drifts)} ppm "
            f"(bình thường dưới khoảng 100 ppm; đoạn ngắn dưới 1 phút thì số này không đáng tin).")
    if owd_s:
        out(f"- Q9c trễ một chiều (ms, {offset_text}): {fmt_summary(owd_s)}")
    out(f"- Q9d trễ khứ hồi lệnh có trả lời (ms): {fmt_summary(rtt_s)}")
    counts = ", ".join(f"{k}: {len(v)}" for k, v in sorted(by_result.items())) or "không có lệnh nào"
    out(f"  - Số lệnh theo kết quả: {counts}")
    if confirm["overwritten"]:
        out(f"  - Lệnh bị bấm đè khi đang chờ: {confirm['overwritten']} (không tính vào Q8b, Q9d).")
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
        gw_rows = gw_rows_in_segments(read_csv(args.gw), segs)
        g = gateway_stats(gw_rows)
        out("\n## Phía gateway\n")
        if not gw_rows:
            out("- **Log gateway không trùng thời gian với đoạn đã chọn** (sai file, hoặc app nối tới gateway khác).")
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
    p.add_argument("--offset-file", nargs="+", metavar="JSON",
                   help="file lệch đồng hồ do --measure-offset --save ghi (trước và sau lượt đo); bù cả trôi")
    p.add_argument("--segments", type=lambda s: [int(x) for x in s.split(",")], metavar="1,2",
                   help="chỉ tính các đoạn kết nối này (log có đổi mạng giữa chừng)")
    p.add_argument("--list-segments", action="store_true", help="in các đoạn kết nối trong file rồi thoát")
    p.add_argument("--ssh", metavar="USER@IP", help="với --measure-offset: đo lệch so với Jetson qua ssh")
    p.add_argument("--save", metavar="JSON", help="với --measure-offset --ssh: ghi kết quả ra file")
    p.add_argument("--adb", help="đường dẫn adb nếu không có trong PATH")
    p.add_argument("--report", help="ghi kết quả ra file Markdown")
    p.add_argument("--plot", help="thư mục lưu hình (cần matplotlib)")
    p.add_argument("--measure-offset", action="store_true",
                   help="đo lệch đồng hồ điện thoại − máy tính qua adb rồi thoát")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # in tiếng Việt qua ống lệnh trên Windows không báo lỗi mã hoá
    args = p.parse_args()
    if args.measure_offset:
        try:
            if args.ssh:
                measure_offset_jetson(args.ssh, args.save, args.adb)
            else:
                measure_offset(adb=args.adb)
        except RuntimeError as exc:
            sys.exit(f"Không đo được: {exc}")
        return
    if not args.app_csv:
        p.error("cần file CSV của app")
    analyze(args)


if __name__ == "__main__":
    main()

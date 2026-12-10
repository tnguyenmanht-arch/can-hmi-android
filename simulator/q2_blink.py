"""Q2 — đo nhịp nháy đèn xi-nhan trên app, từ video quay màn hình (adb screenrecord).

    adb shell screenrecord --time-limit 25 /sdcard/q2_trai.mp4
    python q2_blink.py ../docs/do-kiem/a6-q2/q2_trai.mp4 --box 140 125 240 200
    python q2_blink.py ../docs/do-kiem/a6-q2/q2_phai.mp4 --box 2050 125 2180 200

--box là khung chữ nhật quanh mũi tên xi-nhan (trái, trên, phải, dưới; điểm ảnh, màn hình 2340x1080).

screenrecord chỉ ghi khung khi màn hình ĐỔI, nên khung không đều. Vì vậy dùng thời điểm thật ghi kèm
từng khung trong file mp4 (pts), không lấy số thứ tự khung chia cho 60.
Khung đầu tiên bị bỏ: lúc đó bộ ghi mới khởi động và không biết đèn đã ở trạng thái ấy từ bao giờ.

Cần thêm thư viện đọc video, không có trong requirements.txt: pip install av numpy
"""

import argparse
import csv
import statistics as st
from pathlib import Path

LIMIT = (60.0, 120.0)   # 90 ± 30 lần/phút (UN ECE R48)


def read_frames(path, box):
    """Danh sách (thời điểm giây, độ sáng trung bình 0–255 trong khung box)."""
    import av               # nạp ở đây để phần tính bên dưới không cần thư viện này
    x0, y0, x1, y1 = box
    frames = []
    with av.open(str(path)) as c:
        s = c.streams.video[0]
        for f in c.decode(s):
            gray = f.to_ndarray(format="gray")[y0:y1, x0:x1]
            frames.append((float(f.pts * s.time_base), float(gray.mean())))
    return frames


def edges(frames):
    """Các lần đèn đổi trạng thái: (thời điểm, sáng?). Ngưỡng ở giữa độ sáng nhỏ nhất và lớn nhất."""
    lum = [v for _, v in frames]
    mid = (min(lum) + max(lum)) / 2
    out, prev = [], frames[0][1] > mid
    for t, v in frames[1:]:
        on = v > mid
        if on != prev:
            out.append((t, on))
            prev = on
    return out


def stats(frames):
    e = edges(frames)
    rise = [t for t, on in e if on]
    on_ms = [(b[0] - a[0]) * 1000 for a, b in zip(e, e[1:]) if a[1]]
    off_ms = [(b[0] - a[0]) * 1000 for a, b in zip(e, e[1:]) if not a[1]]
    period = [(b - a) * 1000 for a, b in zip(rise, rise[1:])]
    lum = [v for _, v in frames]
    return {"n": len(rise), "t0": rise[0], "t1": rise[-1],
            "rate": 60 * (len(rise) - 1) / (rise[-1] - rise[0]),
            "on": on_ms, "off": off_ms, "period": period, "lum": (min(lum), max(lum))}


def main():
    p = argparse.ArgumentParser(description="Đo nhịp nháy xi-nhan từ video quay màn hình")
    p.add_argument("video", type=Path)
    p.add_argument("--box", type=int, nargs=4, required=True, metavar=("TRAI", "TREN", "PHAI", "DUOI"))
    p.add_argument("--csv", type=Path, help="ghi thời điểm + độ sáng từng khung")
    a = p.parse_args()
    frames = read_frames(a.video, a.box)
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["t_s", "do_sang"])
            w.writerows((f"{t:.6f}", f"{v:.2f}") for t, v in frames)
    r = stats(frames)
    print(f"{a.video.name}: {len(frames)} khung, độ sáng tắt {r['lum'][0]:.1f} / sáng {r['lum'][1]:.1f}")
    print(f"  số lần sáng N = {r['n']}, lần đầu {r['t0']:.3f} s, lần cuối {r['t1']:.3f} s")
    print(f"  nhịp = {r['rate']:.2f} lần/phút = {r['rate'] / 60:.3f} Hz")
    for name, key in (("sáng", "on"), ("tắt", "off"), ("chu kỳ", "period")):
        v = r[key]
        print(f"  {name}: n={len(v)} tb={st.mean(v):.1f} min={min(v):.1f} max={max(v):.1f} độ lệch chuẩn={st.pstdev(v):.1f} ms")
    lo, hi = 60000 / max(r["period"]), 60000 / min(r["period"])
    print(f"  nhịp tính theo từng chu kỳ: {lo:.1f} – {hi:.1f} lần/phút")
    ok = LIMIT[0] <= lo and hi <= LIMIT[1]
    print(f"  Q2 (90 ± 30 lần/phút): {'ĐẠT' if ok else 'KHÔNG ĐẠT'}")


if __name__ == "__main__":
    main()

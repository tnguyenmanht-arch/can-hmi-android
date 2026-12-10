"""Q7 — đo tương phản chữ/nền (WCAG) trên ảnh chụp màn hình thật của app.

Lấy ảnh và vị trí chữ (điện thoại cắm cáp, app đang mở):
    adb exec-out screencap -p > dem.png
    adb exec-out uiautomator dump /dev/tty > dem.xml
Chạy:
    python q7_contrast.py dem.png dem.xml --theme dem --report dem.md

Mỗi dòng chữ: lấy MÀU CHỮ ở lõi nét (bỏ viền răng cưa) và màu NỀN XẤU NHẤT quanh chữ, tức điểm nền
có tương phản thấp nhất với chữ (ban đêm là chỗ nền sáng nhất, ban ngày là chỗ nền tối nhất).
Chỉ dùng thư viện chuẩn của Python.
"""

import argparse
import re
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

NORMAL_MIN = 4.5        # chữ thường (WCAG 1.4.3)
CRITICAL_MIN = 7.0      # chữ quan trọng (WCAG 1.4.6; FAA HFDS ưu tiên 7:1)
TELLTALE_MIN = 3.0      # đèn báo: ký hiệu đồ hoạ, không phải chữ (WCAG 2.1 SC 1.4.11)

MARGIN = 6              # nới khung chữ ra chừng này điểm ảnh để lấy nền
GLOW = 3                # điểm ảnh cách chữ dưới mức này có thể là viền răng cưa → không coi là nền
INK_DIFF = 24           # khác màu nền quá mức này (kênh lệch nhiều nhất) thì là chữ
CORE = 0.75             # lõi nét: khác nền ít nhất chừng này so với điểm khác nhất

# Nhãn vẽ bằng Canvas nên uiautomator không thấy: (chữ, khung). Đúng cho màn hình 2340×1080 của SM-A576B.
CANVAS_LABELS = [("80 (nhãn cung tốc độ)", (424, 358, 468, 394)), ("100 (nhãn cung pin)", (1948, 678, 2002, 703))]

# Màu đèn báo và dải cảnh báo trong DashTheme.kt: tính riêng, vì lúc chụp các đèn này có thể đang tắt
THEMES = {
    "dem": {"green": "3DDC84", "blue": "4DA3FF", "amber": "FFB020", "red": "FF7A7C", "text": "F2F5FA", "dim": "9AA7BD"},
    "ngay": {"green": "127A3C", "blue": "1D63BF", "amber": "9E5200", "red": "C62828", "text": "0E1626", "dim": "4A5568"},
}
STRIP_ALPHA = 0.16      # dải cảnh báo: nền = màu cảnh báo, độ đục 16 % (HmiScreen.WarningStrip)


# ---------- phần tính (thuần, có unit test) ----------

def luminance(rgb):
    """Độ chói tương đối theo WCAG."""
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """Tỉ số tương phản WCAG, 1…21."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def blend(top, alpha, bottom):
    """Màu top độ đục alpha phủ lên bottom."""
    return tuple(round(t * alpha + b * (1 - alpha)) for t, b in zip(top, bottom))


def hex_rgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(c):
    return "#%02X%02X%02X" % tuple(c)


class Image:
    """Ảnh PNG 8 bit, RGB hoặc RGBA, không xen dòng (đúng loại screencap sinh ra)."""

    def __init__(self, data):
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError("không phải file PNG")
        pos, idat = 8, b""
        while pos < len(data):
            size = int.from_bytes(data[pos:pos + 4], "big")
            kind, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + size]
            pos += 12 + size
            if kind == b"IHDR":
                self.w, self.h = int.from_bytes(body[:4], "big"), int.from_bytes(body[4:8], "big")
                depth, ctype, _, _, interlace = body[8:13]
                if depth != 8 or ctype not in (2, 6) or interlace:
                    raise ValueError(f"PNG loại chưa hỗ trợ (bit {depth}, màu {ctype}, xen dòng {interlace})")
                self.bpp = 4 if ctype == 6 else 3
            elif kind == b"IDAT":
                idat += body
        self.rows = self._unfilter(zlib.decompress(idat))

    def _unfilter(self, raw):
        stride, bpp, rows, prev = self.w * self.bpp, self.bpp, [], bytes(self.w * self.bpp)
        for y in range(self.h):
            f = raw[y * (stride + 1)]
            cur = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
            if f == 1:
                for i in range(bpp, stride):
                    cur[i] = (cur[i] + cur[i - bpp]) & 255
            elif f == 2:
                for i in range(stride):
                    cur[i] = (cur[i] + prev[i]) & 255
            elif f == 3:
                for i in range(stride):
                    left = cur[i - bpp] if i >= bpp else 0
                    cur[i] = (cur[i] + ((left + prev[i]) >> 1)) & 255
            elif f == 4:
                for i in range(stride):
                    a = cur[i - bpp] if i >= bpp else 0
                    b, c = prev[i], (prev[i - bpp] if i >= bpp else 0)
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            rows.append(bytes(cur))
            prev = cur
        return rows

    def px(self, x, y):
        i = x * self.bpp
        return tuple(self.rows[y][i:i + 3])


@dataclass
class Measure:
    ink: tuple          # màu chữ
    bg: tuple           # màu nền xấu nhất
    ratio: float


def measure(img, box):
    """Tương phản của dòng chữ nằm trong box; không thấy chữ thì None."""
    x1, y1 = max(0, box[0] - MARGIN), max(0, box[1] - MARGIN)
    x2, y2 = min(img.w, box[2] + MARGIN), min(img.h, box[3] + MARGIN)
    px = {(x, y): img.px(x, y) for y in range(y1, y2) for x in range(x1, x2)}
    base = Counter(px.values()).most_common(1)[0][0]
    # Nền chuyển màu dần nên màu hay gặp nhất chỉ là gần đúng; viền khung chữ cho màu nền chắc hơn
    edge = Counter(c for (x, y), c in px.items() if x in (x1, x2 - 1) or y in (y1, y2 - 1))
    base = edge.most_common(1)[0][0] if edge else base
    far = {p: max(abs(a - b) for a, b in zip(c, base)) for p, c in px.items()}
    top = max(far.values())
    if top <= INK_DIFF:
        return None
    ink = Counter(px[p] for p, d in far.items() if d >= CORE * top).most_common(1)[0][0]
    blocked = set()
    for (x, y), d in far.items():
        if d > INK_DIFF:
            blocked.update((x + dx, y + dy) for dx in range(-GLOW, GLOW + 1) for dy in range(-GLOW, GLOW + 1))
    bgs = {c for p, c in px.items() if p not in blocked} or {base}
    bg = min(bgs, key=lambda c: contrast(ink, c))
    return Measure(ink, bg, contrast(ink, bg))


def worst_bg(img, box, colour):
    """Điểm ảnh trong box có tương phản thấp nhất với colour (dùng cho vùng nền trống)."""
    return min({img.px(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2])},
               key=lambda c: contrast(colour, c))


def parse_xml(text):
    """File uiautomator dump → [(chữ, khung)] các dòng chữ của app."""
    text = text[text.index("<?xml"):text.rindex(">") + 1]
    out = []
    for n in ET.fromstring(text).iter("node"):
        t = n.get("text", "").strip()
        if t:
            out.append((t, tuple(int(v) for v in re.findall(r"\d+", n.get("bounds")))))
    return out


# ---------- áp vào màn hình HMI ----------

def classify(text, active_gear):
    """(loại, ngưỡng). Ngưỡng None = chỉ ghi số."""
    if text in ("P", "R", "N", "D"):
        return ("số đang vào", CRITICAL_MIN) if text == active_gear else ("số không vào (cố ý mờ)", None)
    if re.fullmatch(r"\d+|—", text):
        return "tốc độ", CRITICAL_MIN
    return "chữ thường", NORMAL_MIN


def row(name, kind, m, limit):
    ok = "—" if limit is None else ("đạt" if m.ratio >= limit else "**không đạt**")
    lim = "—" if limit is None else f"{limit:g}:1"
    return f"| {name} | {kind} | `{rgb_hex(m.ink)}` | `{rgb_hex(m.bg)}` | {m.ratio:.1f}:1 | {lim} | {ok} |".replace(".", ",")


HEAD = ["| Chữ | Loại | Màu chữ | Nền xấu nhất | Tương phản | Ngưỡng | Kết luận |", "|---|---|---|---|---|---|---|"]


def report(img, texts, theme):
    c = {k: hex_rgb(v) for k, v in THEMES[theme].items()}
    lines = ["### Đo trên ảnh chụp", ""] + HEAD

    # Số đang vào = chữ có tương phản cao nhất trong bốn chữ P R N D
    gears = {t: measure(img, b) for t, b in texts if t in ("P", "R", "N", "D")}
    active = max((t for t in gears if gears[t]), key=lambda t: gears[t].ratio, default=None)
    for t, box in texts + (CANVAS_LABELS if (img.w, img.h) == (2340, 1080) else []):
        m = measure(img, box)
        if m:
            kind, limit = classify(t, active)
            lines.append(row(t, kind, m, limit))

    # Đèn báo và dải cảnh báo: màu từ DashTheme.kt, nền đo trên ảnh
    boxes = dict(texts)
    if "READY" in boxes and "Gateway" in boxes:
        a, b = boxes["READY"], boxes["Gateway"]
        bar = (a[2] + 40, a[1], b[0] - 70, a[3])              # hàng đèn báo, đoạn trống giữa READY và chấm gateway
        lines += ["", "### Đèn báo (màu trong code, nền đo trên ảnh)", ""] + HEAD
        for name, key in (("xi-nhan, đèn cốt", "green"), ("đèn pha", "blue"), ("pin yếu", "amber"), ("cửa mở", "red")):
            bg = worst_bg(img, bar, c[key])
            lines.append(row(name, "đèn báo", Measure(c[key], bg, contrast(c[key], bg)), TELLTALE_MIN))
    cards = [b for t, b in texts if t == "Không có cảnh báo"]
    if cards:
        x1, y1, x2, _ = cards[0]
        gap = (x1, y1 - 38, x2, y1 - 30)                      # khe nền trống ngay trên dải cảnh báo
        lines += ["", "### Dải cảnh báo khi có cảnh báo (tính: màu cảnh báo 16 % phủ lên nền đo được)", ""] + HEAD
        for name, key in (("chữ trên dải đỏ", "red"), ("chữ trên dải vàng", "amber")):
            bg = min((blend(c[key], STRIP_ALPHA, img.px(x, gap[1] + 4)) for x in range(gap[0], gap[2])),
                     key=lambda k: contrast(c["text"], k))
            lines.append(row(name, "dải cảnh báo", Measure(c["text"], bg, contrast(c["text"], bg)), CRITICAL_MIN))
            lines.append(row(f"số đếm (1/2, +2) trên dải {'đỏ' if key == 'red' else 'vàng'}", "chữ thường",
                             Measure(c["dim"], bg, contrast(c["dim"], bg)), NORMAL_MIN))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Q7: tương phản chữ/nền trên ảnh chụp màn hình app")
    ap.add_argument("png")
    ap.add_argument("xml")
    ap.add_argument("--theme", choices=sorted(THEMES), required=True)
    ap.add_argument("--report", help="ghi kết quả ra file Markdown")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    text = report(Image(Path(args.png).read_bytes()),
                  parse_xml(Path(args.xml).read_text(encoding="utf-8")), args.theme)
    print(text)
    if args.report:
        Path(args.report).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Đo lệch đồng hồ ĐIỆN THOẠI − JETSON, để tính trễ một chiều (Q9c) và trễ bus → app (Q4, M-03).

Vì sao cần: t_gw_ms và giờ candump theo đồng hồ Jetson, giờ nhận gói theo đồng hồ điện thoại.
Hai máy không hỏi giờ nhau trực tiếp được, nên laptop đứng giữa hỏi cả hai:
    laptop --ssh--> Jetson     : echo $EPOCHREALTIME
    laptop --adb--> điện thoại : echo $EPOCHREALTIME   (shell không có biến này thì date +%s%3N)
Mỗi lần hỏi: ghi giờ laptop lúc gửi (t1), giờ máy kia trả về, giờ laptop lúc nhận (t2).
Coi máy kia đọc giờ ở giữa t1 và t2 → lệch = giờ máy kia − (t1 + t2)/2, sai không quá (t2 − t1)/2.
Hỏi nhiều lần, giữ lần có t2 − t1 (RTT) nhỏ nhất.

Lệch điện thoại − Jetson = (điện thoại − laptop) − (Jetson − laptop): đồng hồ laptop tự triệt tiêu,
nên laptop chạy sai giờ cũng không sao.

Đo TRƯỚC và SAU lượt đo, rồi nối hai điểm bằng đường thẳng để bù trôi đồng hồ (OffsetLine).
Giữa hai lần đo KHÔNG được để NTP chỉnh giờ (xem docs/do-kiem/a6-runbook.md).

Chạy qua: python analyze_perf.py --measure-offset --ssh nmt@192.168.1.8 --save truoc.json
"""

import json
import math
import os
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

# Chạy trên máy kia: nhận một dòng thì trả giờ một lần. Giữ MỘT phiên mở cho mọi mẫu: nếu mỗi mẫu mở một
# phiên mới thì thời gian bắt tay nằm hết ở chiều đi, lệnh date chạy gần cuối → điểm giữa RTT bị lệch.
# $EPOCHREALTIME là biến có sẵn của shell (bash 5 trên Jetson, mksh trên Android), đọc không phải khởi chạy
# chương trình con như date. Đo 10/12/2026 qua adb: RTT 3–6 ms, còn date 25–45 ms.
REMOTE_LOOP = ('while read x; do if [ -n "$EPOCHREALTIME" ]; then echo "$EPOCHREALTIME"; '
               'else date +%s%3N; fi; done')

WARMUP = 3              # bỏ vài mẫu đầu (còn lẫn thời gian mở phiên)
ROUND_ERR_MS = 1.0      # giờ trong log app chỉ mịn 1 ms (date dự phòng cũng vậy) → cộng thêm 1 ms
MAX_DRIFT_PPM = 100.0   # thạch anh thường lệch dưới mức này; hơn thì nghi đồng hồ bị chỉnh (NTP)


# ---------- phần tính (thuần, có unit test) ----------

@dataclass(frozen=True)
class Sample:
    """Một lần hỏi giờ (ms): t1 = laptop lúc gửi, remote = giờ máy kia, t2 = laptop lúc nhận."""
    t1: float
    remote: float
    t2: float

    @property
    def rtt(self):
        return self.t2 - self.t1

    @property
    def offset(self):
        """Giờ máy kia − giờ laptop, lấy điểm giữa RTT."""
        return self.remote - (self.t1 + self.t2) / 2


def best(samples):
    """Mẫu có RTT nhỏ nhất (điểm giữa đáng tin nhất)."""
    if not samples:
        raise ValueError("không có mẫu nào")
    return min(samples, key=lambda s: s.rtt)


def parse_ms(line):
    """Dòng máy kia trả về → mili giây; sai dạng thì None. Hai dạng:
    $EPOCHREALTIME '1796876255.285143' (bash dùng dấu phẩy nếu locale là tiếng Việt), date '1796876255285'."""
    s = line.strip()
    m = re.fullmatch(r"([0-9]{10})[.,]([0-9]{6})", s)
    if m:
        return int(m[1]) * 1000 + int(m[2]) / 1000
    return int(s) if re.fullmatch(r"[0-9]{13}", s) else None


@dataclass(frozen=True)
class OffsetPoint:
    """Một lần đo lệch: tại giờ Jetson t_ms, điện thoại − Jetson = offset_ms (± err_ms)."""
    t_ms: float
    offset_ms: float
    err_ms: float


def combine(phone_samples, jetson_samples):
    """Ghép hai loạt mẫu thành lệch điện thoại − Jetson."""
    p, j = best(phone_samples), best(jetson_samples)
    return OffsetPoint(t_ms=j.remote, offset_ms=p.offset - j.offset,
                       err_ms=p.rtt / 2 + j.rtt / 2 + ROUND_ERR_MS)


class OffsetLine:
    """Lệch đồng hồ theo thời gian: một điểm → hằng số; nhiều điểm → thẳng từ điểm đầu tới điểm cuối."""

    def __init__(self, points):
        if not points:
            raise ValueError("cần ít nhất một lần đo lệch")
        pts = sorted(points, key=lambda p: p.t_ms)
        self.first, self.last = pts[0], pts[-1]
        dt = self.last.t_ms - self.first.t_ms
        self.slope = (self.last.offset_ms - self.first.offset_ms) / dt if dt > 0 else 0.0
        self.err_ms = max(p.err_ms for p in pts)
        self.n = len(pts)

    def at(self, t_ms):
        """Lệch tại giờ Jetson t_ms."""
        return self.first.offset_ms + self.slope * (t_ms - self.first.t_ms)

    @property
    def drift_ppm(self):
        return self.slope * 1e6

    def warning(self):
        """Câu cảnh báo nếu hai lần đo không hợp lý với trôi thạch anh; None = ổn."""
        diff = abs(self.last.offset_ms - self.first.offset_ms)
        noise = self.first.err_ms + self.last.err_ms
        if diff > noise and abs(self.drift_ppm) > MAX_DRIFT_PPM:
            return (f"hai lần đo lệch nhau {diff:.0f} ms ({self.drift_ppm:.0f} ppm), quá mức trôi thạch anh: "
                    "có thể NTP đã chỉnh giờ giữa chừng → Q9c, Q4, M-03 của lượt này không đáng tin")
        return None


# Sau mỗi lần NTP thấy lệch, nhân Linux của Jetson KÉO DẦN đồng hồ về chứ không nhảy ngay: phần còn lại giảm
# theo hàm mũ. `timedatectl set-ntp false` không dừng việc này. Đang kéo thì trôi không còn là đường thẳng,
# OffsetLine bù sai. Đo 10/12/2026: còn 12,4 → 8,1 → 5,2 ms sau mỗi 55 s, đúng hằng số 128 s.
SLEW_OK_MS = 1.0        # còn dưới mức này thì coi như đã yên
STA_PLL, STA_NANO = 0x0001, 0x2000      # cờ của adjtimex (linux/timex.h)


@dataclass(frozen=True)
class Slew:
    """Nhân còn phải chỉnh left_ms (dấu như adjtimex), giảm theo exp(−t / tau_s)."""
    left_ms: float
    tau_s: float

    @property
    def wait_s(self):
        """Chờ bao lâu nữa thì còn dưới SLEW_OK_MS; 0 = đã yên."""
        left = abs(self.left_ms)
        return 0.0 if left <= SLEW_OK_MS else self.tau_s * math.log(left / SLEW_OK_MS)


def parse_slew(line):
    """Dòng 'status offset constant' do REMOTE_SLEW in ra → Slew; sai dạng thì None."""
    try:
        status, offset, constant = (int(x) for x in line.split())
    except ValueError:
        return None
    if not status & STA_PLL:            # nhân không ở chế độ kéo dần
        return Slew(0.0, 1.0)
    left_ms = offset / (1e6 if status & STA_NANO else 1e3)      # ns hoặc µs
    return Slew(left_ms, 2.0 ** (2 + constant))                 # nhân: mỗi giây chỉnh offset >> (SHIFT_PLL + constant)


def save_point(path, point):
    Path(path).write_text(json.dumps({"t_ms": point.t_ms, "offset_ms": point.offset_ms,
                                      "err_ms": point.err_ms}, indent=1), encoding="utf-8")


def load_line(paths):
    """Đọc các file --save đã ghi → OffsetLine."""
    return OffsetLine([OffsetPoint(**json.loads(Path(p).read_text(encoding="utf-8"))) for p in paths])


# ---------- phần hỏi giờ (chạy ssh / adb) ----------

def laptop_ms():
    """Đồng hồ laptop cho phép đo. Dùng perf_counter vì time.time() trên Windows nhảy bước 15,6 ms."""
    return time.perf_counter() * 1000


def find_adb(explicit=None):
    """adb: tham số → PATH → chỗ Android Studio cài trên Windows."""
    sdk = Path(os.environ.get("LOCALAPPDATA", "")) / "Android/Sdk/platform-tools/adb.exe"
    adb = explicit or shutil.which("adb") or (str(sdk) if sdk.exists() else None)
    if adb is None:
        raise RuntimeError("không thấy adb; chỉ đường dẫn bằng --adb")
    return adb


def ssh_cmd(host):
    # BatchMode: không hỏi mật khẩu (treo phép đo); cần đăng nhập ssh bằng khoá
    return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", host, REMOTE_LOOP]


def adb_cmd(adb):
    return [adb, "shell", "-T", REMOTE_LOOP]


# Chạy trên Jetson bằng python3: ĐỌC trạng thái chỉnh giờ của nhân (adjtimex, modes = 0 nên không đổi gì, không cần sudo)
REMOTE_SLEW = """
import ctypes
class T(ctypes.Structure):
    _fields_ = [("modes", ctypes.c_uint), ("offset", ctypes.c_long), ("freq", ctypes.c_long),
                ("maxerror", ctypes.c_long), ("esterror", ctypes.c_long), ("status", ctypes.c_int),
                ("constant", ctypes.c_long), ("rest", ctypes.c_long * 60)]
t = T()
ctypes.CDLL(None).adjtimex(ctypes.byref(t))
print(t.status, t.offset, t.constant)
"""


def jetson_slew(ssh_host):
    """Jetson có đang tự chỉnh giờ không; không đọc được thì None."""
    cmd = ssh_cmd(ssh_host)[:-1] + ["python3 -"]
    try:
        out = subprocess.run(cmd, input=REMOTE_SLEW, capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    return parse_slew(out)


def sample_remote(cmd, n=100, gap_s=0.03, timeout_s=60):
    """Mở một phiên, hỏi giờ n lần. Trả danh sách Sample; lỗi thì RuntimeError kèm lý do."""
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="replace", bufsize=1)
    watchdog = threading.Timer(timeout_s, proc.kill)   # máy kia treo thì không chờ mãi
    watchdog.start()
    samples = []
    try:
        for i in range(n + WARMUP):
            t1 = laptop_ms()
            proc.stdin.write("x\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            t2 = laptop_ms()
            ms = parse_ms(line)
            if ms is None:
                proc.kill()
                why = line.strip() or proc.stderr.read().strip() or "không trả lời"
                raise RuntimeError(f"{cmd[0]}: {why}")
            if i >= WARMUP:
                samples.append(Sample(t1, ms, t2))
            time.sleep(gap_s)
    except OSError as exc:            # phiên đóng giữa chừng (Broken pipe)
        raise RuntimeError(f"{cmd[0]}: {proc.stderr.read().strip() or exc}") from exc
    finally:
        watchdog.cancel()
        proc.kill()
        proc.communicate()
    return samples


def measure(ssh_host, adb=None, n=100):
    """Đo một lần lệch điện thoại − Jetson. Trả (OffsetPoint, mẫu tốt nhất điện thoại, mẫu tốt nhất Jetson)."""
    jetson = sample_remote(ssh_cmd(ssh_host), n)
    phone = sample_remote(adb_cmd(find_adb(adb)), n)
    return combine(phone, jetson), best(phone), best(jetson)

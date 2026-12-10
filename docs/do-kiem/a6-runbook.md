# Runbook A6 — buổi đo Q4 / Q8 / Q9 (và M-03 của ĐAKS)

Soạn 10/12/2026, đã chạy cùng ngày: kết quả lượt A ở `docs/do-kiem/a6-ket-qua-1012.md` (lượt B không đủ mẫu).

| Lượt | Mạng | Dài | Vai trò |
|---|---|---|---|
| **A** | Hotspot Jetson `CanHmi-Jetson` | 15 phút | Số liệu chính (đúng đường demo) |
| **B** | Wi-Fi nhà TTTB | 10 phút | So sánh |

Cả buổi khoảng 1 giờ. Lượt B làm ngay sau A, dùng lại phần chuẩn bị.

**Đo được trong buổi này:** Q8b, Q9a–e, M-03, và phần **bus → app** của Q4.
**Không đo được:** Q4 trọn (bus → *màn hình*) và Q8a (chạm → "Đang xử lý…"). Hai cái này **ước lượng cận trên** từ số đo bus → app, không quay camera (Thắng quyết 10/12; cách tính: `a6-thu-cong.md` mục 5).

Ai gõ: **T** = Thắng · **C** = Claude Code làm được khi Thắng bảo (không cần sudo). Thắng tự gõ cả cũng được.
**Chỉ 5 lệnh cần sudo, đều do T gõ:** A1 (hai lệnh), A4, và mục 4 (hai lệnh).

---

## 1. Chuẩn bị (một lần)

| # | Ai | Việc |
|---|---|---|
| 1 | T | Ba ECU đã cấp nguồn, bus chạy. Jetson và laptop ở TTTB |
| 2 | T | App trên điện thoại là bản `main` (từ `092ed9c`). Nên cài bản **release**, cùng loại với lần đo Q6; ghi lại loại đã dùng |
| 3 | T | Điện thoại: **tắt "Ngày giờ tự động"**; hẹn giờ tắt màn hình = 10 phút; tắt tiết kiệm pin; **4G để bật** như lúc demo |
| 4 | T | Cắm cáp USB điện thoại ↔ laptop, bật gỡ lỗi USB |
| 5 | T | Đặt điện thoại cách Jetson như lúc demo; ghi khoảng cách |

Cáp USB chỉ cần khi đo lệch đồng hồ (A3, A8) và lấy log (A9); lúc chạy kịch bản rút ra cũng được.

Tắt "Ngày giờ tự động" vì trễ được tính bằng cách trừ giờ hai máy: đồng hồ bị chỉnh giữa lượt là hỏng số.

**Mở PowerShell trên laptop**, giữ cửa sổ này suốt buổi:
```powershell
cd D:\AndroidStudioProjects\can-hmi-android\simulator
$py  = ".\.venv\Scripts\python.exe"
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$J   = "nmt@192.168.1.8"
$out = "perf\a6_A"                 # lượt B đổi thành perf\a6_B
New-Item -ItemType Directory -Force $out | Out-Null
& $adb devices                     # phải thấy một dòng có chữ "device"
ssh $J "timedatectl show -p NTPSynchronized --value"     # phải ra: yes
```
Ra `no` thì **dừng**: chờ Jetson có Internet và đồng bộ giờ rồi mới làm tiếp.

---

## 2. Lượt A — hotspot 15 phút

### A1. Khoá đồng hồ Jetson, dừng dịch vụ — T, **sudo** — làm sớm, trước A3 khoảng 10 phút
Trên Jetson (`ssh nmt@192.168.1.8`):
```bash
sudo timedatectl set-ntp false
sudo systemctl stop can-gateway
```
- Tắt NTP vì hotspot tắt xong Jetson có Internet lại, NTP sẽ chỉnh giờ ngay trước lúc đo lệch lần "sau".
- Phải chạy gateway tay, vì bản dịch vụ **không có `--perf-log`** và **giờ của nó sai** (09/12 sai 17,2 giờ, 10/12 sai 11,4 giờ).
- Làm sớm vì tắt NTP **không dừng ngay** lần chỉnh đang dở: Jetson còn kéo đồng hồ về từ từ thêm vài phút (10/12: bắt gặp đang kéo, lệch đổi 35 ms trong 5 phút). A3 sẽ báo khi nào yên.

### A2. Chạy gateway và candump — C hoặc T
Trên Jetson:
```bash
mkdir -p ~/a6 && mkdir ~/a6/A && cd ~/can-hmi-gateway      # báo "File exists" → đổi tên thư mục cũ trước
nohup .venv/bin/python gateway.py --interface socketcan --channel can0 --perf-log ~/a6/A/gw.csv > ~/a6/A/gateway.log 2>&1 < /dev/null &
echo $! > ~/a6/A/gw.pid
nohup candump -L can0,0:0,#FFFFFFFF > ~/a6/A/candump.log 2> ~/a6/A/candump.err < /dev/null &
echo $! > ~/a6/A/candump.pid
```
Chờ 12 giây rồi kiểm:
```bash
grep "Thống kê" ~/a6/A/gateway.log | tail -1 | grep -o "ecu={[^}]*}"    # cả ba ECU phải là 'ok'
wc -l ~/a6/A/gw.csv ~/a6/A/candump.log                                    # cả hai phải có dòng
```

### A3. Đo lệch đồng hồ lần "trước" — C hoặc T
Trên laptop:
```powershell
& $py analyze_perf.py --measure-offset --ssh $J --save $out\truoc.json
```
**Đạt khi có đủ hai điều**, thiếu thì chạy lại lệnh này:
- Sai số ≤ ±10 ms (thử 10/12: khoảng ±4–5 ms).
- Dòng cuối là "Đồng hồ Jetson đã yên". Nếu là "CHƯA ĐO ĐƯỢC" thì chờ đúng số phút nó ghi. **Chưa yên thì chưa sang A4.**

### A4. Bật hotspot, tự tắt sau 15 phút — T, **sudo**
Trên Jetson:
```bash
sudo -v; sudo nohup sh -c 'nmcli con up hmi-hotspot; sleep 900; nmcli con down hmi-hotspot' > /tmp/hotspot-a6.log 2>&1 &
```
**Ghi giờ.** Cửa sổ ssh sẽ treo: đóng đi, đó là bình thường. Laptop cứ ở TTTB.

### A5. Điện thoại vào hotspot, mở app — T
1. **Vuốt tắt app** trong màn hình đa nhiệm (để lần mở sau tạo file log mới).
2. Vào Wi-Fi `CanHmi-Jetson`. Hỏi "không có Internet" thì chọn **giữ kết nối**.
3. **Sau đó** mới mở app, thấy số liệu chạy. Mở app sau khi vào hotspot thì log gọn, hotspot là đoạn 1.

### A6. Kịch bản 13 phút — T

| Phút | Làm | Để đo |
|---|---|---|
| 0–1 | Để yên | Nền |
| 1–6 | Xe **đứng yên**. Bấm Khoá / Mở luân phiên, **10 giây một lần → 30 lần** | Q8b, Q9d |
| 6–10 | Vào D, **vặn ga lên xuống liên tục**; gạt xi-nhan trái/phải **10 lần mỗi bên**, đèn cốt/pha **10 lần** | Q4, M-03 |
| | Khi tốc độ > 15 km/h: bấm **Mở 5 lần** (ECU3 từ chối là đúng, vẫn tính là có trả lời) | Q8b |
| 10–13 | Đứng yên. Bấm Khoá / Mở **25 lần** | Q8b, Q9d |

Tổng 60 lần bấm (cần ≥ 50).
- **Chờ hết "Đang xử lý…" rồi mới bấm tiếp.** Bấm đè thì lệnh trước không được tính.
- Không mở app ở máy khác, không chạy `test_client.py`: nhiều máy cùng gửi lệnh có thể trùng số đếm, ECU3 bỏ qua lệnh.
- Không để màn hình tắt, không rời app.
- Bấm lần cuối xong, **để app mở thêm 10 giây** (app ghi log theo lô khoảng 2,5 s).

### A7. Chờ hotspot tắt — T
Hết 15 phút Jetson tự về TTTB, điện thoại cũng về TTTB. App nối lại `192.168.1.8`: đoạn này nằm cuối log, lúc tính sẽ bỏ. Trên laptop, chờ tới khi lệnh này trả giờ:
```powershell
ssh $J date
```

### A8. Đo lệch lần "sau" — C hoặc T — **làm ngay**
```powershell
& $py analyze_perf.py --measure-offset --ssh $J --save $out\sau.json
```

### A9. Dừng ghi, lấy log — C hoặc T
Trên Jetson:
```bash
kill $(cat ~/a6/A/gw.pid) $(cat ~/a6/A/candump.pid); sleep 1; wc -l ~/a6/A/gw.csv ~/a6/A/candump.log
```
Trên laptop:
```powershell
scp "${J}:a6/A/gw.csv" "${J}:a6/A/candump.log" "${J}:a6/A/gateway.log" $out
$P = "/sdcard/Android/data/vn.edu.hust.canhmi/files/perf"
$f = (& $adb shell ls -t $P | Select-Object -First 1).Trim()
& $adb pull "$P/$f" "$out\app.csv"
& $py analyze_perf.py $out\app.csv --list-segments
```
**Kiểm trước khi sang B:** một đoạn dài khoảng 13 phút trở lên, ≥ 10 000 gói. Nhớ số của đoạn đó.

---

## 3. Lượt B — Wi-Fi nhà 10 phút

Đồng hồ Jetson vẫn khoá, dịch vụ vẫn dừng. Không có sudo.

1. Laptop: `$out = "perf\a6_B"; New-Item -ItemType Directory -Force $out | Out-Null`
2. **A2** với mọi `~/a6/A` đổi thành `~/a6/B`.
3. **A3** (đo lệch "trước").
4. Điện thoại ở TTTB: vuốt tắt app, mở lại. App thử `10.42.0.1` trước rồi mới tới `192.168.1.8`, chờ vài giây.
5. Kịch bản **10 phút**, bằng A6 nhưng rút gọn: 0–4 bấm 25 lần · 4–7 vặn ga, gạt xi-nhan, đèn · 7–10 bấm 25 lần.
6. **A8** (đo lệch "sau"), rồi **A9** với `~/a6/B` và `a6/B`.

---

## 4. Trả lại như cũ — T, **sudo** — đừng quên

Làm cuối buổi, **kể cả khi dừng giữa chừng**. Đúng thứ tự:

| # | Ở đâu | Việc |
|---|---|---|
| 1 | Jetson | `sudo timedatectl set-ntp true` |
| 2 | Jetson | `timedatectl show -p NTPSynchronized --value` — gõ lại tới khi ra `yes` |
| 3 | Điện thoại | Bật lại **"Ngày giờ tự động"**, và tiết kiệm pin nếu đã tắt |
| 4 | Jetson | `sudo systemctl start can-gateway` |
| 5 | Jetson | `systemctl is-active can-gateway` — phải ra `active` |

Bước 2 phải xong trước bước 4, vì gateway trên Jetson lấy giờ một lần lúc khởi động.

---

## 5. Tính kết quả — C

Trên laptop, trong `simulator`, làm cho từng lượt. `1` là số đoạn xem ở A9:
```powershell
$out = "perf\a6_A"; $seg = 1
& $py analyze_perf.py $out\app.csv --gw $out\gw.csv --segments $seg --offset-file $out\truoc.json $out\sau.json --report $out\q9.md
& $py a6_latency.py  $out\app.csv --gw $out\gw.csv --candump $out\candump.log --segments $seg --offset-file $out\truoc.json $out\sau.json --report $out\q4_m03.md
```

### 5.1. Kiểm số có dùng được không — trước khi đọc kết quả

| Kiểm | Đạt khi | Không đạt thì |
|---|---|---|
| Dòng "Cảnh báo" trong hai báo cáo | Không có | Làm theo câu cảnh báo; thường là đồng hồ bị chỉnh → đo lại lượt |
| Sai số lệch đồng hồ | ≤ ±10 ms | Vẫn dùng được Q9a, b, d, e, Q8b; **bỏ** Q9c, Q4, M-03 |
| Trôi ở Q9b so với trôi từ `truoc.json` → `sau.json` | Chênh dưới khoảng 30 ppm | Hai cách tính độc lập không khớp → nghi đồng hồ, xem lại |
| Số gói / số lệnh | ≥ 10 000 / ≥ 50 | Ghi "chưa đủ mẫu", không kết luận |

### 5.2. Từng tiêu chí

| Tiêu chí | Ngưỡng | Cách tính | Lấy ở |
|---|---|---|---|
| **Q4a** cảnh báo, đèn báo | p95 ≤ 100 ms *tới màn hình* | Xem 5.3. Buổi này chỉ ra phần bus → app | `q4_m03.md` |
| **Q4b** giá trị chu kỳ | p95 ≤ 150 ms *tới màn hình* | Như trên | `q4_m03.md` |
| **M-03** ECU2 → app | Không có ngưỡng, báo số đo cho ĐAKS | Như trên, chỉ lấy tín hiệu của khung `0x080` | `q4_m03.md` |
| **Q8b** ECU3 xác nhận | Mọi lệnh ≤ 1,0 s | Đếm `LOCK_END` có kết quả `DONE` / `REJECTED` / `ALREADY_IN_STATE` và `dt_ms` ≤ 1000. `NO_RESPONSE`, `LINK_LOST`, `SEND_FAILED` là không đạt | `q9.md` |
| **Q9a** mất gói | ≤ 0,1 % | Số `seq` thiếu / số `seq` kỳ vọng, chỉ lúc đang kết nối | `q9.md` |
| **Q9b** dao động trễ | ≤ 50 ms | p99,9 của (trễ − trễ nhỏ nhất), đã bù trôi; không cần biết lệch đồng hồ | `q9.md` |
| **Q9c** trễ một chiều | Trung bình ≤ 100 ms | (giờ app nhận − `t_gw_ms`) − lệch đồng hồ nội suy giữa "trước" và "sau" | `q9.md` |
| **Q9d** khứ hồi lệnh khoá | p95 ≤ 1,0 s | `dt_ms` của lệnh có trả lời: từ lúc bấm tới lúc nhận echo khớp | `q9.md` |
| **Q9e** khoảng cách gói, băng thông, nối lại | Chỉ ghi số | Khoảng cách gói p99,9 dùng để chốt lại ngưỡng mất kết nối 500 ms | `q9.md` |

Q9a gần như chắc chắn bằng 0: WebSocket chạy trên TCP nên mạng kém thì gói **tới trễ** chứ không mất. Mạng kém sẽ thấy ở Q9b và Q9e. Nên nói rõ điều này trong báo cáo.

### 5.3. Q4 và M-03: ghép ba log theo `seq`

```
candump.log            gw.csv                   app.csv (PerfLog)
khung 0x080 đổi ga  →  SNAP đầu tiên sau đó  →  PKT cùng seq
giờ t (Jetson)         được seq = 5210          giờ app nhận (điện thoại) − lệch đồng hồ
                                                      ↓
                       trễ = giờ app nhận (đổi về giờ Jetson) − t
```
- Chỉ tính lúc tín hiệu **đổi giá trị**, vì khung lặp lại giá trị cũ thì không biết app "thấy" lúc nào.
- Ghép được qua `seq` vì mỗi gói là ảnh chụp *mọi* tín hiệu: gói đầu tiên sau khung chắc chắn mang giá trị mới.
- Tín hiệu chu kỳ đổi sát trước lúc gateway chụp (< 2 ms) thì tính sang gói sau: thiên về trễ **lớn hơn** thật.
- Đã kiểm bằng log bus thật buổi E5 (ĐAKS, 09/12): cảnh báo chọn đúng gói 260/260; chu kỳ đúng 98,3 % của 26 153 lần, phần còn lại đều tính dư, p95 48,5 ms so với 47,6 ms thật.

**Cách viết vào báo cáo:** "phần bus → app chiếm X ms trên ngân sách 100 ms". Kết luận Q4 thì viết **"đạt theo ước lượng, chưa đo trực tiếp bằng camera"**, không viết "Q4 đạt" trơn.

### 5.4. Bảng điền kết quả

| Tiêu chí | Ngưỡng | A (hotspot) | B (Wi-Fi nhà) | Kết luận (theo A) |
|---|---|---|---|---|
| Q4a bus → app, p95 | 100 ms tới màn hình | | | ước lượng: + 2 khung hình |
| Q4b bus → app, p95 | 150 ms tới màn hình | | | ước lượng: + 2 khung hình |
| M-03 p50 / p95 / max | — | | | gửi ĐAKS |
| Q8b | mọi lệnh ≤ 1,0 s | | | |
| Q9a | ≤ 0,1 % | | | |
| Q9b | ≤ 50 ms | | | |
| Q9c trung bình | ≤ 100 ms | | | |
| Q9d p95 | ≤ 1,0 s | | | |
| Q9e khoảng cách gói p99,9 / max | — | | | |
| Q9e băng thông | — | | | |

Ghi kèm: ngày giờ, bản app (release / debug, commit), khoảng cách điện thoại – Jetson, sai số lệch đồng hồ.

Đưa log vào repo: nén `gw.csv`, `candump.log`, `app.csv` thành `.gz` trước (`.gitignore` đang bỏ qua `*.log`).

---

## 6. Khi gặp sự cố

| Hiện tượng | Xử lý |
|---|---|
| `Không đo được: ... no devices` | Cắm lại cáp, bấm cho phép gỡ lỗi USB trên điện thoại |
| `Không đo được: ssh: ...` | `ssh $J date` xem có vào được không; IP Jetson có thể đã đổi (xem trong router) |
| Gateway không chạy, log báo cổng 8765 đang dùng | Dịch vụ chưa dừng: làm lại A1 |
| Trên 20 phút mà A3 vẫn "CHƯA ĐO ĐƯỢC" | NTP chưa tắt: `timedatectl show -p NTP --value` phải ra `no`; ra `yes` thì làm lại A1 |
| Một ECU không `ok` ở A2 | Kiểm nguồn và dây bus. **Không đo** khi thiếu ECU |
| App không nối được hotspot | Kiểm đã giữ kết nối Wi-Fi chưa; Logcat lọc `WsTransport` |
| Hết 15 phút mà không ssh được Jetson | Chờ thêm 1 phút; vẫn không thì gõ trên Jetson: `sudo nmcli con up TTTB` |
| `KHÔNG KẾT LUẬN (trễ âm)` | Chọn sai `--segments`, sai file json, hoặc gateway chưa chạy tay |
| `Không ghép được mẫu nào` | Ba log không cùng lượt, hoặc gateway chạy trước khi Jetson đồng bộ giờ |

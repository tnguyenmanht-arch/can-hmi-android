# Kết quả đo A6 — ngày 10/12/2026 (Q4, Q8, Q9, M-03)

**Tóm tắt: trong 5 tiêu chí kết luận được (Q8b, Q9a–d), 4 đạt. Q9b (dao động trễ) không đạt: 117,7 ms so với ngưỡng 50 ms.** Q4 và Q8a chưa kết luận, chờ quay camera.

## 1. Bảng kết quả

| Tiêu chí | Ngưỡng | Đo được (lượt A, hotspot) | Kết luận |
|---|---|---|---|
| Q4a cảnh báo, đèn báo: bus → app, p95 | 100 ms *tới màn hình* | 11,8 ms (n = 263) | chờ camera |
| Q4b giá trị chu kỳ: bus → app, p95 | 150 ms *tới màn hình* | 51,5 ms (n = 18 525) | chờ camera |
| M-03 p50 / p95 / max | không có ngưỡng | **28,1 / 49,9 / 96,3 ms** (n = 1 045) | chuyển ĐAKS |
| Q8a phản hồi tại chỗ | ≤ 100 ms | không đo | chờ camera |
| Q8b ECU3 xác nhận | mọi lệnh ≤ 1,0 s | 82/82 lệnh, chậm nhất 45 ms | **Đạt** |
| Q9a mất gói | ≤ 0,1 % | 0 % (0/17 646) | **Đạt** |
| Q9b dao động trễ (p99,9 − min) | ≤ 50 ms | **117,7 ms** | **Không đạt** |
| Q9c trễ một chiều, trung bình | ≤ 100 ms | 3,9 ms (± 4,2 ms) | **Đạt** |
| Q9d khứ hồi lệnh khoá, p95 | ≤ 1,0 s | 25,0 ms (n = 82) | **Đạt** |
| Q9e khoảng cách gói p99,9 / max | ghi số | 115,4 / 207 ms | — |
| Q9e băng thông | ghi số | 10,3 kB/s; 20,2 gói/s; 520 byte/gói | — |
| Q9e kết nối lại | ghi số | 6,1 s (hotspot tắt → app nối lại qua Wi-Fi nhà) | — |

**Không đo đối chứng Wi-Fi nhà:** lượt B chỉ ghi được 52 s (1 049 gói), không đủ 10 000 gói để kết luận nên không dùng.

## 2. Điều kiện đo

| Mục | Giá trị |
|---|---|
| Thời gian | 11:38:31 – 11:53:03 (872 s), đoạn kết nối số 5 trong `app.csv` |
| Mạng | Hotspot Jetson `CanHmi-Jetson`, Wi-Fi 2,4 GHz kênh 6 |
| Bus | CAN thật 500 kbit/s; ECU1, ECU2, ECU3 đều `ok` |
| Gateway | Jetson Orin Nano, chạy tay với `--perf-log` |
| Điện thoại | Samsung SM-A576B, Android 17, app bản release (cài 11:32) |
| Lệch đồng hồ điện thoại − Jetson | −4,8 ms (trước) → −0,5 ms (sau), sai số ≤ ± 4,2 ms |
| Khoảng cách điện thoại – Jetson | 0,04 m |

### Số liệu dùng được không (runbook mục 5.1)

| Kiểm | Kết quả |
|---|---|
| Cảnh báo trong hai báo cáo | Không có |
| Sai số lệch đồng hồ ≤ ± 10 ms | Đạt (± 4,2 ms) |
| Hai cách tính trôi đồng hồ khớp nhau | Đạt: 5 ppm (từ log gói) và 3,7 ppm (từ hai lần đo lệch) |
| Đủ mẫu | Đạt: 17 646 gói (cần 10 000), 82 lệnh (cần 50) |
| NTP của Jetson tắt suốt lượt đo | Đạt: tắt 11:34:23, bật lại 12:03:22 (nhật ký Jetson) |

## 3. Vì sao Q9b không đạt

Q9b cho phép tối đa 0,1 % số gói trễ hơn 50 ms so với gói nhanh nhất. Đo được **73 gói (0,41 %)**, gồm hai loại:

| Loại | Số gói | Trễ |
|---|---|---|
| Lúc mới nối hotspot (13 s đầu) | 40, trong đó 23 gói ngay giây đầu | tối đa 855 ms |
| Rải rác trong 14 phút còn lại | 33 | tối đa 128 ms |

Bỏ phần đầu thì **vẫn không đạt**, nên kết luận không phụ thuộc vào lúc mới nối:

| Phần dữ liệu | Số gói | p99 | p99,9 (Q9b) | Gói > 50 ms |
|---|---|---|---|---|
| **Toàn bộ (kết quả chính thức)** | 17 646 | 29,7 ms | **117,7 ms** | 0,41 % |
| Bỏ 1 s đầu | 17 608 | 27,0 ms | 67,2 ms | 0,28 % |
| Bỏ 10 s đầu | 17 428 | 25,7 ms | 62,4 ms | 0,22 % |
| Bỏ 60 s đầu | 16 410 | 24,8 ms | 60,9 ms | 0,20 % |

- **Không phải do gateway:** nó gửi rất đều, khoảng cách hai gói chu kỳ lớn nhất chỉ 56 ms. Trễ sinh ra sau đó, ở đoạn Wi-Fi hoặc trong điện thoại.
- **Nguyên nhân rất có khả năng: chế độ tiết kiệm điện của Wi-Fi.** Kiểm trên Jetson lúc 12:13 ngày 10/12: `iw dev wlP1p1s0 get power_save` = **on**. Trễ đột biến rải rác (tối đa 128 ms) hợp với kiểu trễ do tiết kiệm điện: gói phải chờ tới lượt thức của máy nhận.
- **Chưa chứng minh được.** Lúc kiểm, Jetson đã về Wi-Fi nhà (làm máy khách); lúc đo, nó là điểm phát. Tiết kiệm điện là cơ chế của máy khách, nên trong lượt đo **điện thoại** mới là phía đáng ngờ hơn, mà điện thoại thì chưa kiểm. Nhiễu 2,4 GHz cũng chưa loại trừ.
- **Không phải do ở xa:** hai máy chỉ cách nhau 0,04 m. Vì vậy số liệu cũng chỉ đại diện cho trường hợp đặt sát nhau.
- **Q9a = 0 % không có nghĩa là mạng hoàn hảo:** WebSocket chạy trên TCP, gói hỏng được gửi lại nên thành gói *trễ*. Chất lượng mạng thể hiện ở Q9b.

**Ảnh hưởng thực tế nhỏ:** 99 % gói dao động dưới 30 ms. Khoảng trống dài nhất giữa hai gói là 207 ms, dưới ngưỡng mất kết nối 500 ms, nên app không báo mất dữ liệu nhầm lần nào trong lượt đo.

**Quyết định (Thắng, 10/12): không đo lại.** Kết luận chính thức là **không đạt**, ngưỡng giữ nguyên 50 ms.

Hướng cải tiến, chưa thử:
1. Tắt tiết kiệm điện Wi-Fi của Jetson: đặt `802-11-wireless.powersave 2` cho profile `hmi-hotspot` (đang là 0, mặc định).
2. Chuyển hotspot sang **5 GHz** để tránh băng 2,4 GHz đông.
3. Phía điện thoại: app giữ khoá Wi-Fi độ trễ thấp (`WIFI_MODE_FULL_LOW_LATENCY` của Android), để điện thoại không tiết kiệm điện Wi-Fi khi app đang mở.

## 4. Trễ bus → app (Q4 phần log, M-03)

Từ lúc khung CAN xuất hiện trên bus tới lúc app nhận gói chứa giá trị mới. **Chưa gồm vẽ và màn hình.** Mọi số có sai số ± 4,2 ms.

| Nhóm | Số mẫu | p50 | p95 | max | Ngân sách còn lại cho vẽ + màn hình |
|---|---|---|---|---|---|
| Q4a cảnh báo, đèn báo | 263 | 1,4 ms | 11,8 ms | 61,7 ms | 88,2 ms |
| Q4b giá trị chu kỳ | 18 525 | 28,2 ms | 51,5 ms | 126,3 ms | 98,5 ms |
| M-03 khung `0x080` của ECU2 | 1 045 | 28,1 ms | 49,9 ms | 96,3 ms | — |

Trễ nằm ở đâu (p95):

| Đoạn | p50 | p95 | max |
|---|---|---|---|
| Bus → gateway, cảnh báo (gửi ngay) | 0,7 ms | 0,9 ms | 1,1 ms |
| Bus → gateway, chu kỳ (chờ nhịp 50 ms) | 26,1 ms | 48,6 ms | 51,3 ms |
| Gateway → app (Wi-Fi + app) | 1,2 ms | 11,0 ms | 78,9 ms |

Với giá trị chu kỳ, trễ gần như toàn bộ là **chờ nhịp gửi 50 ms** của gateway, không phải do mạng.

Nhóm Q4a gồm xi-nhan, đèn, khoá cửa và READY. **Không có lần nào mở cửa**, nên cảnh báo cửa (`DoorWarnLevel`) chưa có số đo riêng.

## 5. Lệnh khoá cửa (Q8b, Q9d)

82 lệnh: 77 thực hiện, 5 bị ECU3 từ chối (bấm mở khi xe chạy, đúng thiết kế). Không lệnh nào mất phản hồi.

| Đoạn | p50 | p95 | max |
|---|---|---|---|
| Cả vòng: bấm → app nhận xác nhận | 12,5 ms | 25,0 ms | 45,0 ms |
| Gateway → CAN → ECU3 → gateway | 6,2 ms | 13,3 ms | 20,5 ms |
| Phần còn lại (Wi-Fi hai chiều + app) | 5,3 ms | 16,1 ms | 38,8 ms |

## 6. Ngưỡng mất kết nối 500 ms

Theo phương pháp đã ghi (lớn hơn p99,9 của khoảng cách gói, làm tròn lên bội 50 ms) thì ra **150 ms**. Nhưng trong 872 s có **6 khoảng trống dài hơn 150 ms** (4 lần lúc mới nối), vượt xa mục tiêu báo nhầm dưới 1 lần/giờ. Vì vậy **giữ 500 ms**.

## 7. Dữ liệu

Thư mục `docs/do-kiem/a6-1012/`: `app.csv.gz`, `gw.csv.gz`, `candump.log.gz`, `truoc.json`, `sau.json`, và hai báo cáo do công cụ sinh ra (`q9.md`, `q4_m03.md`).

Tính lại (giải nén ba file `.gz` trước, gõ trong `simulator`):
```powershell
$d = "..\docs\do-kiem\a6-1012"
.\.venv\Scripts\python.exe analyze_perf.py $d\app.csv --gw $d\gw.csv --segments 5 --offset-file $d\truoc.json $d\sau.json
.\.venv\Scripts\python.exe a6_latency.py  $d\app.csv --gw $d\gw.csv --candump $d\candump.log --segments 5 --offset-file $d\truoc.json $d\sau.json
```

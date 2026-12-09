# Spec gói tin Gateway ↔ App HMI (giao thức v1)

> **ĐÃ DUYỆT — v1, 2026-11-10.** Claude soạn; Thắng giao Claude chốt các điểm mở theo đề xuất (mục 11).
> Nguồn: DBC 1.0 (`simulator/dbc/vehicle.dbc`, repo ĐAKS commit `4f34f34`), code gateway đang chạy (`simulator/gateway.py`), quy ước trong `CLAUDE.md` mục 4.
> Chỗ đánh dấu **[QĐ n]** là điểm đã chốt ở mục 11.

## 1. Mục đích và phạm vi

Tài liệu này là **hợp đồng** giữa hai bên:

| Bên | Là ai | Thuộc |
|---|---|---|
| Gateway | Jetson Orin Nano (thật) hoặc `simulator/gateway.py` (giả lập) | ĐAKS |
| App | App Android CanHmi | ĐACN |

Hai bên làm độc lập, chỉ cần cùng tuân theo tài liệu này. Tài liệu **không** mô tả khung CAN (bit, ID, chu kỳ) — phần đó nằm trong DBC. App **không biết** gì về CAN: chỉ biết tên tín hiệu và giá trị.

```
ECU1/2/3 ──CAN (DBC 1.0)──▶ Gateway ──WebSocket, JSON (tài liệu này)──▶ App
                            Gateway ◀──────── lệnh khoá (tài liệu này) ── App
```

## 2. Kênh truyền

| Mục | Quy định |
|---|---|
| Giao thức | WebSocket, khung **text** UTF-8, mỗi khung đúng **một** object JSON |
| Địa chỉ | `ws://<IP gateway>:8765` |
| Số kết nối | Gateway nhận nhiều client cùng lúc; mọi client nhận cùng một luồng gói |
| Mã hoá | Không (`ws://`, không `wss://`). App phải cho phép cleartext tới IP gateway (`network_security_config`) và có quyền `INTERNET`; thêm `ACCESS_NETWORK_STATE`, `CHANGE_NETWORK_STATE` để chọn mạng Wi-Fi (dưới bảng) |
| Nén | Không |

Địa chỉ dùng trong từng môi trường:

| Môi trường | App kết nối tới |
|---|---|
| Xe trên bàn (Jetson phát Wi-Fi `hmi-hotspot`) | `ws://10.42.0.1:8765` |
| Jetson trên Wi-Fi nhà (09/12/2026) | `ws://192.168.1.8:8765` (IP do router cấp, đổi được) |
| Phát triển, điện thoại + laptop cùng Wi-Fi | `ws://<IP laptop>:8765` (mở cổng 8765 trên firewall) |
| Phát triển, qua cáp USB | `adb reverse tcp:8765 tcp:8765`, app dùng `ws://127.0.0.1:8765` |
| Máy ảo Android | `ws://10.0.2.2:8765` |

App giữ một **danh sách** địa chỉ (`GATEWAY_URLS` trong `AppConfig.kt`, hiện là hai địa chỉ Jetson ở trên) và thử lần lượt: lần nối thất bại thì lần sau thử địa chỉ kế (quay vòng); đã nối được rồi mới mất thì thử lại chính địa chỉ đó trước (`nextUrlIndex`, `GatewayUrls.kt`). Thời gian chờ giữa hai lần vẫn là 1 s (mục 9).

**Chọn mạng Wi-Fi (09/12/2026).** Hotspot của Jetson không có Internet, nên khi điện thoại bật 4G, Android giữ 4G làm mạng mặc định và kết nối của app đi ra 4G, không tới gateway (tắt 4G thì tới được). App xin Android một mạng Wi-Fi **không đòi có Internet** (`requestNetwork`, `TRANSPORT_WIFI`, bỏ `NET_CAPABILITY_INTERNET`) và mở socket WebSocket trên mạng đó (`network.socketFactory`); chỉ socket của app đi Wi-Fi, không gắn cả tiến trình (`bindProcessToNetwork`). Không có Wi-Fi thì dùng mạng mặc định (USB `adb reverse`, máy ảo). Mất Wi-Fi giữa chừng thì app huỷ kết nối ngay và nối lại. Không đổi gì ở gói tin.

Đã thử trên điện thoại 09/12/2026 23:00–23:15 (app `092ed9c`, gateway trên Jetson), cả 3 trường hợp **đạt**:

| # | Tình huống | Kết quả |
|---|---|---|
| 1 | Wi-Fi nhà | Nối `ws://192.168.1.8:8765` qua Wi-Fi |
| 2 | Chuyển sang hotspot `CanHmi-Jetson`, **4G bật** | Mất Wi-Fi nhà → huỷ kết nối sau 5 ms → nối `ws://10.42.0.1:8765` qua Wi-Fi sau ~2 s |
| 3 | Tắt hotspot | Huỷ kết nối sau 11 ms → điện thoại về Wi-Fi nhà → nối lại `192.168.1.8` sau 5,3 s |

Cách bật hotspot trên Jetson: `simulator/README.md` mục 9.

Giới hạn đã biết: không mã hoá, không xác thực. Chấp nhận được vì mạng là Wi-Fi riêng của Jetson (có mật khẩu) và gateway chỉ cho gửi lệnh trong dải 0x500–0x5FF (mục 7.3). Ghi vào mục "Hướng phát triển" của báo cáo.

## 3. Gói Gateway → App: ảnh chụp trạng thái

### 3.1 Cấu trúc

```json
{
  "version": 1,
  "seq": 309,
  "t_gw_ms": 1793458988482,
  "signals": { "VehicleSpeed": 15.02, "GearActual": "D", "DoorFL": 1, "DoorWarnLevel": "Warning", "...": "..." },
  "ecu": { "ECU1_VCU": "ok", "ECU2_Pedal": "ok", "ECU3_Body": "ok" }
}
```

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `version` | số nguyên | Phiên bản giao thức, hiện = **1**. App gặp số khác → không xử lý gói, báo lỗi |
| `seq` | số nguyên | Số thứ tự gói, tăng 1 mỗi gói; **bắt đầu lại từ 1** mỗi lần gateway khởi động |
| `t_gw_ms` | số nguyên | Thời điểm gateway gửi, mili giây kể từ 1/1/1970 theo **đồng hồ của gateway** (chỉ dùng để đo trễ, xem 3.4) |
| `signals` | object | **Toàn bộ** tín hiệu gateway nhận theo DBC (mục 4), khoá = tên tín hiệu |
| `ecu` | object | Trạng thái từng ECU (mục 6) |

### 3.2 Mỗi gói là ảnh chụp đầy đủ, không phải phần thay đổi

Mỗi gói chứa **mọi** tín hiệu, kể cả không đổi. Hệ quả:
- App không cần nhớ gói cũ để ghép lại trạng thái; mất một gói thì gói sau tự bù.
- App mới kết nối có ngay trạng thái đầy đủ ở gói đầu tiên.
- Cái giá: khoảng 0,6 kB mỗi gói × 20 gói/s ≈ 12 kB/s — không đáng kể với Wi-Fi.

### 3.3 Khi nào gateway gửi

1. **Theo chu kỳ 50 ms** (20 gói/s).
2. **Gửi ngay**, không chờ chu kỳ, khi một trong các thứ sau thay đổi:
   - Tín hiệu nhóm cảnh báo: `DoorFL`, `DoorFR`, `DoorRL`, `DoorRR`, `TurnLeft`, `TurnRight`, `Headlight`, `LowBattWarn`, `LockState`, `LockCmdResult`, `LockCmdCounterEcho`, `IgnitionOn`, `ReadyState`, `PedalLost`, `BodyLost`, `DoorWarnLevel`.
   - Bất kỳ giá trị nào trong `ecu`.
   - Tập tín hiệu đang `null` hoặc `"SNA"` (có tín hiệu mới mất dữ liệu hoặc có lại).

Lý do: cảnh báo phải tới app nhanh (Q4a ≤ 100 ms), không bị chờ thêm tới 50 ms của chu kỳ. Giá trị liên tục (tốc độ, vòng quay, pin) đi theo chu kỳ là đủ (Q4b ≤ 150 ms). **[QĐ 1]** danh sách nhóm cảnh báo.

Khoảng cách thực tế giữa hai gói: trên Windows dao động 0–68 ms (trung vị 50 ms) do bước timer; trên Jetson (Linux) đều hơn.

### 3.4 App dùng `seq` và `t_gw_ms` thế nào

- **Phát hiện mất gói:** `seq` mới ≠ `seq` cũ + 1 → đếm một lần mất gói (dùng cho thống kê và báo cáo, không cần báo người dùng).
- **Gateway khởi động lại:** `seq` mới **nhỏ hơn** `seq` cũ → coi như kết nối mới, không tính mất gói.
- **Đo trễ:** `t_gw_ms` theo đồng hồ gateway, còn điện thoại có đồng hồ riêng nên **không trừ trực tiếp được** trên hai máy khác nhau. Đo trễ đầu-cuối chính thức bằng camera (xem `dacn-co-so-thong-so.md`, Q4).

## 4. Danh sách tín hiệu (DBC 1.0)

Mọi tín hiệu có `JETSON_GW` trong danh sách nhận của DBC. Tên viết **đúng như DBC**, phân biệt hoa thường.

| Tín hiệu | Message (ID, ECU gửi) | Chu kỳ / timeout | Kiểu JSON | Đơn vị / giá trị | Dùng cho |
|---|---|---|---|---|---|
| `AccelPedal_pct` | Pedal 0x080, ECU2 | 20 / 100 ms | số | % (0–100, bước 0,5) | (không hiển thị) |
| `Brake` | Pedal 0x080, ECU2 | 20 / 100 ms | 0/1 | 1 = đang đạp | F9 (đèn phanh trên hình xe) |
| `Gear` | Pedal 0x080, ECU2 | 20 / 100 ms | chuỗi | `P` `R` `N` `D` | (không hiển thị — số người lái *yêu cầu*) |
| `VehicleSpeed` | VehSpeed 0x100, ECU1 | 20 / 100 ms | số | km/h (bước 0,01) | F1 |
| `MotorRpm` | VehSpeed 0x100, ECU1 | 20 / 100 ms | số nguyên | rpm, **âm khi lùi** | F2 |
| `GearActual` | VehSpeed 0x100, ECU1 | 20 / 100 ms | chuỗi | `P` `R` `N` `D` | **F3** (số xe thực sự vào) |
| `IgnitionOn` | VcuStatus 0x110, ECU1 | 100 / 500 ms | 0/1 | 1 = khoá điện ON | F11 |
| `ReadyState` | VcuStatus 0x110, ECU1 | 100 / 500 ms | 0/1 | 1 = READY | F11 |
| `PedalLost` | VcuStatus 0x110, ECU1 | 100 / 500 ms | 0/1 | 1 = ECU1 mất ECU2 > 100 ms | F7 |
| `BodyLost` | VcuStatus 0x110, ECU1 | 100 / 500 ms | 0/1 | 1 = ECU1 mất ECU3 > 500 ms | F7 |
| `DoorWarnLevel` | VcuStatus 0x110, ECU1 | 100 / 500 ms | chuỗi | `Off` `Reminder` `Warning` `Unknown` | **F6** |
| `DoorFL` `DoorFR` `DoorRL` `DoorRR` | BodyStatus 0x300, ECU3 | 100 / 500 ms, gửi thêm khi đổi | 0/1 | 1 = mở | F9 (hình xe) |
| `TurnLeft` `TurnRight` | BodyStatus 0x300, ECU3 | như trên | 0/1 | 1 = **cần gạt** đang bật (app tự nháy 1,5 Hz) | F5 |
| `Headlight` | BodyStatus 0x300, ECU3 | như trên | chuỗi | `Off` `LowBeam` `HighBeam` | F5 |
| `LockState` | LockStatus 0x310, ECU3 | 100 / 500 ms, gửi thêm khi đổi | chuỗi | `Unlocked` `Locked` (`Fault` để dành) | F9, F10 |
| `LockSource` | LockStatus 0x310, ECU3 | như trên | chuỗi | `App` `AutoSpeed` `Ecu3Button` | F10 |
| `LockCmdCounterEcho` | LockStatus 0x310, ECU3 | như trên | số nguyên | 0–14 | F10 (mục 8) |
| `LockCmdResult` | LockStatus 0x310, ECU3 | như trên | chuỗi | `Done` `Rejected` `AlreadyInState` | F10 (mục 8) |
| `Soc_pct` | Battery 0x400, ECU1 | 500 / 2500 ms | số | % (bước 0,5) | F4 |
| `BattVoltage` | Battery 0x400, ECU1 | 500 / 2500 ms | số | V (bước 0,1) | F4 |
| `LowBattWarn` | Battery 0x400, ECU1 | 500 / 2500 ms | 0/1 | 1 = pin yếu (VCU đặt ngưỡng, dự kiến 20 %) | F4 |

Thứ tự khoá trong object JSON **không có ý nghĩa**; app tìm theo tên.

## 5. Quy tắc giá trị

| Gateway gửi | Nghĩa | App hiển thị |
|---|---|---|
| Số (`15.02`, `1203`) | Giá trị vật lý, đã nhân hệ số DBC, làm tròn theo bước của tín hiệu | Giá trị |
| Chuỗi tên (`"D"`, `"Locked"`, `"Warning"`) | Giá trị có tên trong bảng `VAL_` của DBC | Theo bảng ánh xạ của từng chức năng |
| `"SNA"` | **ECU** gửi khung bình thường nhưng báo "không có giá trị" (ví dụ ADC chân ga hở mạch); **hoặc gateway** thấy giá trị không hợp lệ theo DBC (quy tắc kiểm dải bên dưới) | "—" (không có dữ liệu) |
| `null` | **Gateway** không có khung còn hạn: message quá timeout trong DBC, hoặc chưa nhận lần nào từ khi gateway chạy | "—" (không có dữ liệu) |

Ghi chú:
- Tín hiệu 1 bit (`Brake`, `Door*`, `Turn*`, `IgnitionOn`…) **không có** `"SNA"` theo DBC; mất dữ liệu chỉ thể hiện bằng `null`.
- Khi một message quá timeout, **mọi** tín hiệu của message đó cùng thành `null` trong cùng một gói.
- App **không** suy ra giá trị thay thế (ví dụ không coi `null` của cửa là "đóng").

**Quy tắc kiểm dải ở gateway (thêm 2026-12-09, không đổi `version`).** Gateway gửi `"SNA"` thay cho giá trị khi:

| Trường hợp | Ví dụ | Trước 09/12 gateway gửi |
|---|---|---|
| Tín hiệu số, giá trị vật lý ngoài `[min, max]` của DBC | `AccelPedal_pct` thô 220 → 110,0 %, dải [0 \| 100] | `110.0` |
| Tín hiệu liệt kê (bảng `VAL_` có tên khác `"SNA"`, vd. `Gear`, `GearActual`, `DoorWarnLevel`), giá trị thô không có tên trong `VAL_` | `Gear` thô 5 (chỉ 0 P, 1 R, 2 N, 3 D, 7 SNA có tên) | `5` |

- Biên `min`, `max` tính là **trong** dải (ga 100,0 % gửi `100.0`). DBC không ghi dải (`[0|0]`) thì không kiểm.
- Giá trị có tên trong `VAL_` (kể cả `"SNA"` thật của ECU) và `null` giữ nguyên.
- Tín hiệu số có `VAL_` chỉ gồm `"SNA"` (`AccelPedal_pct`, `VehicleSpeed`, `MotorRpm`, `Soc_pct`, `BattVoltage`, `LockCmdCounterEcho`) kiểm theo `[min, max]`.
- Chỉ đổi giá trị gửi app; ECU vẫn báo `"ok"` vì khung vẫn đến đúng hạn. Gateway ghi log một dòng khi tín hiệu bắt đầu / hết ngoài dải, đếm `out_of_range` trong dòng `Thống kê`.
- App không cần sửa: `"SNA"` đã hiện "—" như trên. Không có giá trị mới trong gói nên **không** tăng `version`.
- Lý do: E7 của ĐAKS 09/12 (`docs/ket-qua-kiem-thu.md` mục 6, phát hiện (a), repo `can-ecu-network`): khung ga 220 và số 5 được gateway gửi nguyên cho app.
- Code: `simulator/dbc_util.py` (`is_enum`, `range_checked`), gọi trong `Gateway.on_frame`; test `simulator/test_range_check.py`.

## 6. Trạng thái ECU (`ecu`)

| Khoá | Giá trị | Quy tắc |
|---|---|---|
| `ECU1_VCU`, `ECU2_Pedal`, `ECU3_Body` | `"ok"` / `"timeout"` | `"timeout"` khi **ít nhất một** message có timeout do ECU đó gửi đã quá hạn |

Hai nguồn báo mất ECU, khác vai trò:

| Nguồn | Ai phát hiện | Dùng để |
|---|---|---|
| `ecu.ECU3_Body = "timeout"` | Gateway (Jetson) | App biết dữ liệu ECU3 trên màn hình không còn tin được |
| `BodyLost = 1`, `PedalLost = 1` | ECU1 | Biết **ECU1** có còn nghe được ECU2/ECU3 không (ảnh hưởng quyết định của VCU, ví dụ `DoorWarnLevel = Unknown`) |

Hai nguồn có thể lệch nhau trong vài trăm ms (timeout khác nhau, ECU1 gửi VcuStatus mỗi 100 ms).

## 7. Gói App → Gateway: lệnh khoá cửa

### 7.1 Cấu trúc

```json
{ "version": 1, "cmd": "LockCommand", "value": "unlock", "cmd_seq": 42 }
```

| Trường | Kiểu | Quy định |
|---|---|---|
| `version` | số nguyên | = 1 |
| `cmd` | chuỗi | **Tên message** trong DBC. v1 chỉ có `"LockCommand"` (0x500) |
| `value` | chuỗi | `"lock"` hoặc `"unlock"` (không phân biệt hoa thường) |
| `cmd_seq` | số nguyên ≥ 0 | Do app đặt, **tăng 1 mỗi lần người dùng bấm** |

### 7.2 Gateway dịch sang CAN

| JSON | Khung CAN 0x500 `LockCommand` |
|---|---|
| `value` = `"lock"` / `"unlock"` | `LockReq` = `Lock` / `Unlock` |
| `cmd_seq` | `LockCmdCounter` = `cmd_seq % 15` (bộ đếm 4 bit 0–14; 15 = SNA) |

Lệnh chỉ gửi **theo sự kiện** (mỗi lần bấm), không gửi theo chu kỳ.

### 7.3 Gateway chặn lệnh

Gateway **bỏ** lệnh và chỉ ghi log (không gửi gì trả lại app) khi: JSON hỏng; không phải object; `version` ≠ 1; `cmd` không có trong DBC; ID của `cmd` ngoài dải **0x500–0x5FF**; message đó không do `JETSON_GW` gửi theo DBC; chưa có ánh xạ cho `cmd`; `value` hoặc `cmd_seq` sai. Ngay trước khi gửi lên bus còn một chốt kiểm dải ID nữa.

App viết đúng thì không bao giờ gặp trường hợp này; vì vậy v1 không có gói báo lỗi từ gateway. **[QĐ 4]**

## 8. Vòng lệnh khoá và cách app xác nhận

```
App                      Gateway                 ECU3
 │ unlock, cmd_seq=42 ──▶ │ 0x500 Unlock, ctr=12 ─▶ │ xét tốc độ
 │ (hiện "đang xử lý")    │                         │
 │                        │ ◀── 0x310 Echo=12,      │
 │ ◀── gói: Echo=12,      │     Result=Done,        │
 │     Result=Done,       │     LockState=Unlocked  │
 │     LockState=Unlocked │                         │
```

Quy tắc phía app:

1. Gửi lệnh với `cmd_seq` mới; **trong ≤ 100 ms** đổi biểu tượng khoá sang "đang xử lý" (Q8a). Không hiện "đã khoá/đã mở".
2. Chờ gói có `LockCmdCounterEcho == cmd_seq % 15`. Chỉ khi khớp mới đọc `LockCmdResult` của **lệnh này**:

| `LockCmdResult` | App làm |
|---|---|
| `Done` | Hết "đang xử lý"; biểu tượng theo `LockState` |
| `AlreadyInState` | Như `Done` (xe đã ở đúng trạng thái yêu cầu); không báo lỗi **[QĐ 3]** |
| `Rejected` | Thông báo "không mở được khi xe đang chạy"; biểu tượng theo `LockState` |

3. Quá **1,0 s** từ lúc gửi mà chưa có echo khớp → báo "khoá không phản hồi" (Q8b), biểu tượng theo `LockState` hiện tại.
4. Biểu tượng khoá **luôn** vẽ theo `LockState`, không theo nút vừa bấm. `LockState` đổi cả khi app không gửi gì; `LockSource` cho biết ai đổi (`AutoSpeed`, `Ecu3Button`, `App`).
5. Người dùng bấm tiếp khi lệnh trước chưa có kết quả: lệnh mới dùng `cmd_seq` mới; app chỉ chờ echo của **lệnh mới nhất**.

Về hai con số thời gian: comment DBC ghi ECU3 phải trả echo trong **500 ms** (yêu cầu cho ECU3, phía ĐAKS); app báo "không phản hồi" sau **1,0 s** (giới hạn trải nghiệm, Q8b). Hai con số khác vai trò, không mâu thuẫn. **[QĐ 5]**

## 9. Mất kết nối giữa App và Gateway

App coi là **mất kết nối** khi:
- WebSocket báo đóng hoặc lỗi; **hoặc**
- Không nhận gói nào trong **500 ms** (giá trị khởi đầu, xem dưới). **[QĐ 2]**

Khi mất kết nối: mọi ô dữ liệu hiển thị "—", hiện trạng thái "mất kết nối", huỷ mọi lệnh khoá đang chờ (báo "khoá không phản hồi"), tự kết nối lại (thử lại mỗi 1 s). Kết nối lại xong: dùng ngay gói đầu tiên (mục 3.2).

Cách chốt ngưỡng 500 ms (theo `dacn-co-so-thong-so.md`, Q5): đo khoảng cách giữa hai gói liên tiếp trên Wi-Fi thật (≥ 10 000 gói), chọn ngưỡng lớn hơn p99,9 của phân bố, làm tròn lên bội số 50 ms.

## 10. Phiên bản

- Đổi cấu trúc gói, đổi ý nghĩa trường, thêm loại lệnh → tăng `version` và cập nhật tài liệu này.
- Thêm tín hiệu mới vào DBC (không đổi tín hiệu cũ) → **không** tăng `version`; app bỏ qua tín hiệu chưa biết. Cập nhật bảng mục 4.
- Đổi tên hoặc ý nghĩa một tín hiệu cũ trong DBC → tăng `version`.

| Ngày | Thay đổi |
|---|---|
| 2026-11-10 | v1 theo DBC 1.0 và gateway giả lập; chốt 5 quyết định ở mục 11 |
| 2026-12-09 | Vẫn v1. Gateway kiểm dải DBC: giá trị ngoài `[min, max]` hoặc số không có tên ở tín hiệu liệt kê → `"SNA"` (mục 5). Từ E7 của ĐAKS |

## 11. Các quyết định đã chốt (2026-11-10)

| # | Điểm | Quyết định | Lý do |
|---|---|---|---|
| 1 | Danh sách tín hiệu "gửi ngay" (3.3) | Giữ như hiện tại | Đủ mọi thứ là cảnh báo/đèn báo; tốc độ, vòng quay, pin không cần |
| 2 | Ngưỡng mất kết nối (9) | 500 ms tạm, chốt lại bằng đo ở A6 | Có phương pháp chốt; đủ lớn so với khe 68 ms đo trên Windows |
| 3 | `AlreadyInState` (8) | Xử lý như `Done` | Người dùng muốn khoá, xe đã khoá → kết quả đúng ý, báo lỗi gây khó hiểu |
| 4 | Gói báo lỗi từ gateway (7.3) | Không thêm ở v1 | App đúng không gặp; thêm làm tăng việc cho cả hai bên |
| 5 | Comment 500 ms trong DBC (8) | Giữ cả hai con số; đề nghị ĐAKS ghi rõ "ECU3 trả echo ≤ 500 ms; app báo lỗi sau 1,0 s" ở bản DBC sau | Tránh người đọc tưởng hai con số mâu thuẫn |

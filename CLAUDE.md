# CLAUDE.md — can-hmi-android (ĐACN)

File này cho Claude Code biết bối cảnh toàn dự án. Đọc hết trước khi làm bất cứ việc gì trong repo.

## 1. Dự án là gì

- **Đồ án chuyên ngành (ĐACN)** của Thắng, sinh viên ngành Kỹ thuật số ô tô (Automotive Digital Engineering), HUST.
- **Đề tài:** Thiết kế ứng dụng HMI màn hình trung tâm trên nền Android cho mạng ECU ô tô
  (*Design of an Android-based Center Display HMI for an Automotive ECU Network*).
- Thầy đã duyệt bản đề xuất (cập nhật 5/10/2026 theo góp ý thầy). **Không đổi hướng đề tài.**
- Hạn nộp **trùng** với đồ án kỹ sư (ĐAKS), nên thời gian rất sát.
- ĐACN tách ra từ **ĐAKS**. ĐAKS là mạng ECU CAN mô phỏng trên bàn, nằm ở repo riêng `can-ecu-network`, **không thuộc repo này**.

## 2. Hệ thống tổng thể (để hiểu app nằm ở đâu)

```
ECU1 VCU  (STM32F407 Hiwonder + Trampoline/OSEK)  tốc độ, buzzer, LED báo
ECU2 Pedal (STM32F103)                             ga, phanh, cần số
ECU3 Body  (STM32F103)                             cửa, xi-nhan, khoá cửa
        │  bus CAN 500 kbit/s, khung theo vehicle.dbc (repo ĐAKS)
        ▼
Jetson Orin Nano (Linux) — "Vehicle HAL" giả: SocketCAN → giải mã DBC → JSON theo TÊN tín hiệu
        │  WebSocket qua Wi-Fi hotspot do Jetson phát; chỉ cho app gửi xuống dải ID 0x500–0x5FF
        ▼
App Android (REPO NÀY) — Kotlin + Jetpack Compose, chạy trên điện thoại
```

- Điện thoại **không** nối vào bus CAN. App chỉ biết tín hiệu theo tên (`VehicleSpeed`, `DoorFL`…), không biết ID CAN.
- Jetson chạy Linux, **không chạy Android**. Firmware ECU và phần đọc CAN trên Jetson thuộc ĐAKS.

### Ba tầng cảnh báo (lập luận chính của đề tài)

| Tầng | Ai làm | Ví dụ | Phụ thuộc Android? |
|---|---|---|---|
| 1. Hành động an toàn | ECU3 tự quyết | Tự khoá khi tốc độ vượt 15 km/h; từ chối lệnh mở từ app khi > 15 km/h (theo DBC) | Không |
| 2. Cảnh báo tại chỗ | ECU1 (OSEK) | Cửa mở khi > 3 km/h → buzzer + LED | Không |
| 3. Hiển thị lại | **App (repo này)** | Hình xe, trạng thái khoá, dải cảnh báo; mức cảnh báo cửa lấy đúng `DoorWarnLevel` do ECU1 gửi (DBC 1.0) | Có. App không quyết định an toàn, không tự tính lại mức cảnh báo |

Mất Wi-Fi, Jetson treo hay app đóng thì tầng 1–2 vẫn chạy. App **không bao giờ** là nơi duy nhất báo một cảnh báo an toàn.

## 3. Phạm vi

**Làm (repo này):**
- Trang trạng thái xe: tốc độ, số, % pin, hình xe (cửa, xi-nhan, đèn, đèn phanh, khoá), hàng đèn báo, chế độ ngày/đêm.
- Khoá/mở khoá cửa trung tâm: gửi **yêu cầu**, hiện trạng thái thực tế ECU3 báo lại, báo lỗi khi không phản hồi hoặc bị từ chối.
- Dải cảnh báo, quy tắc xếp ưu tiên, trạng thái "không có dữ liệu".
- Phần nhận/gửi gói tin trong app.
- **Bộ giả lập trên laptop** (python-can bus ảo + cantools đọc DBC + gateway giả gửi JSON) để làm app khi chưa có phần cứng.

**Không làm:** firmware ECU, driver CAN, COM, phần đọc CAN trên Jetson (thuộc ĐAKS); cài Android Automotive lên phần cứng; Vehicle HAL thật; build AOSP; điều khiển chuyển động xe từ màn hình.

## 4. Kiến trúc app — 4 tầng, mỗi tầng chỉ biết tầng ngay dưới

| Tầng | Việc | Ghi chú |
|---|---|---|
| UI — Jetpack Compose | Kim tốc độ, ô số, hình xe, đèn báo, dải cảnh báo | Thêm tín hiệu = thêm một ô hiển thị |
| ViewModel | Logic cảnh báo, xếp ưu tiên, nháy | Unit test được trên PC, không cần màn hình |
| VehicleProperty Repository | Giá trị + tuổi dữ liệu theo tên tín hiệu, kiểu Vehicle HAL | Quá timeout → "không có dữ liệu" |
| Transport — WebSocket | Nhận/gửi JSON, tự kết nối lại | Đổi nguồn (giả lập / Jetson / Bluetooth) chỉ thay tầng này |

Công nghệ: Kotlin, Jetpack Compose, Kotlin Coroutines + Flow, OkHttp (WebSocket).

### Gói tin (hợp đồng chung với phần Jetson của ĐAKS; thay đổi phải tăng `version` và báo Thắng)

Jetson → app, ảnh chụp toàn bộ tín hiệu mỗi 50 ms; cảnh báo đổi thì gửi ngay:
```json
{
  "version": 1, "seq": 1532, "t_gw_ms": 1790822400123,
  "signals": { "VehicleSpeed": 35.2, "GearActual": "D", "DoorFL": 0, "DoorFR": null, "LockState": "Locked", "LockCmdResult": "SNA" },
  "ecu": { "ECU1_VCU": "ok", "ECU2_Pedal": "ok", "ECU3_Body": "timeout" }
}
```
App → Jetson, lệnh khoá (chỉ là yêu cầu, ECU3 quyết định):
```json
{ "version": 1, "cmd": "LockCommand", "value": "unlock", "cmd_seq": 41 }
```
- `seq` để phát hiện mất gói; `t_gw_ms` để đo trễ; `ecu` báo ECU nào quá timeout.
- App luôn hiển thị trạng thái **ECU3 báo về** (tín hiệu `LockState`), không hiển thị giá trị vừa bấm.

**Spec đầy đủ (đã duyệt, v1, 2026-11-10): `docs/spec-goi-tin.md`** — bảng 22 tín hiệu, quy tắc gửi, `null`/`"SNA"`, lệnh khoá và vòng xác nhận bằng echo (gồm `AlreadyInState` xử lý như `Done`), phát hiện mất kết nối (tạm 500 ms). Code app phải theo spec này; mục dưới chỉ là tóm tắt.

Quy ước đã chốt (2026-10-25, sau khi viết bộ giả lập; DBC 1.0 chốt ở ĐAKS ngày 2026-10-30, không đổi các quy ước này):
- **Tên tín hiệu và giá trị lựa chọn viết đúng như DBC** (`"Locked"`, `"D"`, `"SNA"`, `"Off"`), phân biệt hoa thường.
- **Tên message ≠ tên tín hiệu.** App làm việc với tên tín hiệu. `LockStatus` (0x310) là message chứa `LockState`, `LockSource`, `LockCmdCounterEcho`, `LockCmdResult`. `LockCommand` (0x500) là message chứa `LockReq`, `LockCmdCounter`. Trường `cmd` của gói lệnh mang **tên message** (`"LockCommand"`).
- **Mất message → giá trị `null`, key vẫn giữ.** `null` = gateway thấy quá timeout; `"SNA"` = chính ECU báo không có giá trị. App hiện "—" cho cả hai.
- **`LockCmdCounter = cmd_seq % 15`.** App xác nhận lệnh bằng cách so `LockCmdCounterEcho` với `cmd_seq % 15`.
- **Gateway chặn lệnh sai** (ngoài dải 0x500–0x5FF, giá trị lạ, sai `version`, không phải JSON) chỉ ghi log, không báo lại app.
- **Tín hiệu gửi ngay khi đổi** (không chờ chu kỳ 50 ms): tạm theo `ALERT_SIGNALS` trong `simulator/gateway.py`; Thắng rà lại khi viết spec gói tin.
- Khoảng cách giữa các gói trên Windows dao động 0–68 ms (trung vị 50 ms) do bước timer; số đo chính thức Q4/Q5 đo trên Jetson.

## 5. Yêu cầu

Tên tín hiệu lấy theo `vehicle.dbc` của ĐAKS. App không tự đặt tên.

| # | Chức năng | Tín hiệu |
|---|---|---|
| F1 | Đồng hồ tốc độ (km/h) | `VehicleSpeed` |
| F2 | Vòng quay mô-tơ | `MotorRpm` |
| F3 | Số P/R/N/D | `GearActual` (số VCU thực sự vào; `Gear` là số người lái chọn, không dùng để hiển thị) |
| F4 | % pin, điện áp, pin yếu | `Soc_pct`, `BattVoltage`, `LowBattWarn` |
| F5 | Đèn báo xi-nhan, cốt/pha | `TurnLeft`, `TurnRight` (trạng thái cần gạt; app tự nháy 1,5 Hz), `Headlight` |
| F6 | Hiển thị lại cảnh báo cửa theo mức ECU1 quyết định | `DoorWarnLevel` (message `VcuStatus` 0x110 của ECU1, DBC 1.0): 0 Off, 1 Reminder, 2 Warning, 3 Unknown, 7 SNA. App **không** tự tính từ cửa + tốc độ. Cửa nào mở vẫn lấy từ `DoorFL…DoorRR` để vẽ hình xe. Ánh xạ hiển thị: `Off` → không cảnh báo; `Reminder` (cửa mở, khoá điện ON, xe đứng) → chỉ đèn báo + hình xe; `Warning` (cửa mở, > 3 km/h, giữ tới < 2 km/h) → dải cảnh báo đỏ; `Unknown`/`SNA`/`null` → "không có dữ liệu", **không** hiện đỏ (lúc mới khởi động có thể `Unknown` vài chục ms) |
| F7 | "Không có dữ liệu" khi mất ECU/Jetson | `null`, `"SNA"`, hoặc không nhận gói; thêm `PedalLost`, `BodyLost` (ECU1 báo mất ECU2/ECU3, DBC 1.0) |
| F8 | Chế độ ngày/đêm | — |
| F9 | Hình xe nhìn từ trên | `DoorFL…RR`, `TurnLeft/Right`, `Headlight`, `Brake`, `LockState` |
| F10 | Khoá/mở khoá trung tâm | Gửi: message `LockCommand` (`LockReq`, `LockCmdCounter`). Nhận: message `LockStatus` (`LockState`, `LockSource`, `LockCmdCounterEcho`, `LockCmdResult`) |
| F11 | Khoá điện và trạng thái READY (thêm 2026-10-30 theo DBC 1.0) | `IgnitionOn`, `ReadyState` (message `VcuStatus` 0x110, ECU1, chu kỳ 100 ms, timeout 500 ms) |

Yêu cầu định lượng (đã củng cố cơ sở; chi tiết và nguồn trong `docs/dacn-co-so-thong-so.md`):

| # | Yêu cầu | Giá trị |
|---|---|---|
| Q1 | Màu/ký hiệu đèn báo | Theo UNECE R121 Table 1 |
| Q2 | Nháy xi-nhan | 90 ± 30 lần/phút (1,5 Hz) |
| Q3 | Đọc trong một lần liếc | Theo NHTSA 2013. Không thử với người (cần ≥ 24 người, Thắng quyết 2026-12-10); thay bằng phân tích thiết kế |
| Q4 | Trễ đến màn hình | Cảnh báo p95 ≤ 100 ms; giá trị chu kỳ p95 ≤ 150 ms |
| Q5 | Hiện "không có dữ liệu" | ≤ timeout DBC + 50 ms + Q4 |
| Q6 | Độ mượt (sửa 2026-11-22, chỉ dùng ngưỡng Google công bố) | Khung chậm (> 16 ms) ≤ 50 % (Firebase); 0 khung > 700 ms (Android vitals); p90 thời gian khung ≤ 18,54 ms (Android Performance Tuner, 60 fps). Đo bản **release**. Ghi thêm, không có ngưỡng: p95, tỉ lệ lỡ hạn FrameTimeline |
| Q7 | Tương phản | Chữ thường ≥ 4,5:1; chữ quan trọng ≥ 7:1; đèn báo (ký hiệu) ≥ 3:1 theo WCAG 1.4.11 (sửa 2026-12-10) |
| Q8 | Khoá cửa | Phản hồi tại chỗ ≤ 100 ms; xác nhận ECU3 ≤ 1,0 s |
| Q9 | Hiệu năng đường truyền gateway ↔ app (thêm 2026-11-14 theo góp ý của thầy; ITU-T Y.1541 lớp 0) | Q9a mất gói ≤ 10⁻³; Q9b dao động trễ (p99,9 − min) ≤ 50 ms; Q9c trễ một chiều trung bình ≤ 100 ms; Q9d trễ khứ hồi lệnh khoá p95 ≤ 1,0 s; Q9e ghi khoảng cách gói, băng thông, thời gian kết nối lại |

Giao diện thiết kế cho **màn hình nằm ngang**, co giãn theo kích thước (sau này có thể chạy trên máy tính bảng 7–8 inch mà không sửa code). Activity đã khoá `android:screenOrientation="landscape"`.

### Hướng thiết kế giao diện (Thắng chốt 2026-10-26, làm ở A4)

- **Phong cách:** nền tối, các khối "kính" bo góc nổi trên nền (trong suốt nhẹ khoảng 8–12 %, viền sáng mảnh, bóng đổ), ánh sáng loang nhẹ. Tham khảo mẫu trên mạng (Dribbble, D.F.Y. Studio) **chỉ về phong cách**: không chép hình, không dùng ảnh hay asset của họ; hình xe tự vẽ vector.
- **Bố cục (kiểu cụm đồng hồ hai cung tròn):** hàng đèn báo trên cùng, xi-nhan hai bên; trái = đồng hồ tốc độ cung tròn (Canvas); giữa = hình xe nhìn từ trên + biểu tượng khoá + vạch đường trôi nhẹ; phải = cung PIN (%) + điện áp và vòng quay mô-tơ dạng số phụ (đổi 2026-11-21, xem mục 9); dưới giữa = số P R N D (`GearActual`); dưới cùng = dải cảnh báo. Vẫn đủ 6 vùng chức năng như đề xuất.
- **Ràng buộc khi làm hiệu ứng:** chữ quan trọng đạt tương phản ≥ 7:1 ở cả chỗ nền sáng nhất (Q7); hiệu ứng chuyển động/phát sáng nhỏ, không kéo mắt (Q3); đo thời gian khung khi bật/tắt hiệu ứng (Q6) và đưa vào báo cáo.
- **Kính mờ thật (làm nhoè nền phía sau):** Compose không có sẵn; cần Android 12+ (`RenderEffect`) hoặc thư viện ngoài (phải hỏi Thắng trước khi thêm). Máy minSdk < 31 chỉ hiện khối trong suốt không nhoè.
- **Ngoài phạm vi dù mẫu có:** bản đồ, nhạc, thời tiết, điều hoà.
- Trước khi code A4: làm bản mock-up để Thắng duyệt.

## 6. Môi trường

- Windows, PowerShell, Android Studio.
- Thư mục: `D:\AndroidStudioProjects\can-hmi-android` (chuyển sang ổ D khi cài lại Windows, 12/2026). Tên project Gradle: `CanHmi`. Remote: GitHub `tnguyenmanht-arch/can-hmi-android` (private).
- Package / applicationId: `vn.edu.hust.canhmi`. minSdk 26, targetSdk 36, compileSdk `release(37)`, Kotlin DSL + version catalog (`gradle/libs.versions.toml`).
- Phiên bản do mẫu Android Studio sinh ra (as of 2026-10-23): Gradle wrapper 9.3.1, AGP 9.1.1 (Kotlin tích hợp sẵn trong AGP, nên không có plugin `kotlin-android`), plugin Kotlin Compose 2.2.10, JDK toolchain 21, Compose BOM 2024.09.00, core-ktx 1.19.0, activity-compose 1.13.0, lifecycle 2.11.0.
- Lưu ý: Compose BOM 2024.09.00 cũ hơn nhiều so với các thư viện khác. Chưa đổi; nếu gặp lỗi liên quan Compose thì báo Thắng trước khi nâng.
- Máy thật: Samsung SM-A576B, Android 17 (API 37, đọc trên máy 2026-12-10), arm64.
- Máy ảo có sẵn: "Myphone" (Android 10, API 29), "Google Car on x86_64 emulator" (Android 14 Automotive).

## 7. Thư mục

```
app/          mã nguồn app Android
simulator/    bộ giả lập Python (python-can + cantools + websockets) và gateway giả — ĐÃ CÓ (Claude Code viết 2026-10-25); cách chạy và nguồn DBC xem simulator/README.md
docs/         tài liệu: cơ sở thông số, spec gói tin, ghi chú
references/   tài liệu tham khảo Thắng gom vào (đề xuất ĐACN, chuẩn, tài liệu khác)
```

Hiện có trong `references/`:
- `Đề xuất ĐACN — HMI cụm đồng hồ trên Android.pdf`: bản đề xuất đầy đủ 13 trang (đã gồm cập nhật 5/10). Tên file và header còn chữ "cụm đồng hồ" từ bản cũ, còn nội dung là "màn hình trung tâm".
- `Đề xuất ĐACN — HMI màn hình trung tâm Android.pptx`: slide trình bày đề xuất với thầy (11 slide).
- Hai bản lệch nhau vài chỗ (`VehSpeed`/`VehicleSpeed`, DBC 0.1/0.2, `LockStatus` "mới"/"đã có"). Khi lệch thì theo `vehicle.dbc` hiện hành của ĐAKS và CLAUDE.md này.
- Q4, Q8 trong hai file này là giá trị cũ; giá trị hiện hành ở mục 5 của file này và trong `docs/dacn-co-so-thong-so.md`.

`references/` chỉ để đọc. Không sửa, không xoá, không đổi tên file trong đó. Khi cần biết đề xuất gốc hay một chuẩn cụ thể thì tìm ở đây trước.

## 8. Quy tắc làm việc (bắt buộc)

1. **Cách làm từ 2026-11-13 (A3 trở đi):** Thắng quen C nhúng, không đi sâu viết Kotlin. Claude app giảng lý thuyết/luồng rồi **viết luôn code**; Thắng đọc hiểu luồng và ý nghĩa từng hàm (để bảo vệ được), chạy thử, báo kết quả. Claude Code chỉ viết code tính năng khi Thắng giao rõ. Code A1 (`HmiScreen.kt`, `HmiViewModel.kt`, `SpeedModelTest.kt`) do Thắng tự viết. Tài liệu (spec, báo cáo…) do Claude soạn, Thắng duyệt.
2. Comment trong code viết **tiếng Việt**.
3. **Không cài app lên điện thoại** (`installDebug`, `adb install`) khi Thắng chưa xác nhận ngay lượt trước. Việc chạy app do Thắng bấm Run trong Android Studio.
4. **Không chạy Gradle khi Android Studio đang mở và đang build/sync**, để tránh hai tiến trình cùng ghi cache. Hỏi Thắng đã đóng Android Studio chưa trước khi chạy `gradlew`.
5. **Không đổi phiên bản** AGP, Kotlin, Compose BOM, thư viện, Gradle wrapper, compileSdk/targetSdk mà không báo nguyên nhân và chờ Thắng đồng ý.
6. Git: repo đã có. Không commit, merge hay push nếu Thắng chưa nói rõ. Chỉ merge vào main khi Thắng nói "merge". Mỗi tính năng nên là một commit riêng.
7. Không đổi định dạng gói tin ở mục 4 mà không tăng `version` và báo Thắng, vì phía Jetson (ĐAKS) dùng chung.
8. Mỗi lần làm xong phải báo cáo: đã chạy lệnh gì, kết quả, file nào đổi, việc gì còn dở. Thắng gửi báo cáo này cho Claude app review.

## 9. Trạng thái (cập nhật 2026-12-10)

- Lộ trình A0–A7: `docs/lo-trinh-dacn.md`. Cơ sở thông số Q1–Q9: `docs/dacn-co-so-thong-so.md`. Spec gói tin: `docs/spec-goi-tin.md`.
- A0 xong 2026-10-23 (Android Studio, compileSdk 37, chạy trên Samsung SM-A576B).
- A1 XONG 2026-10-26: `HmiScreen.kt` (khung 6 vùng, ô Tốc độ đọc `StateFlow` qua `collectAsState`, `PedalButton` nhấn giữ/thả), `HmiViewModel.kt` (vòng mô phỏng 50 ms trong `viewModelScope`, hàm thuần `nextSpeed` ngoài class), `src/test/.../SpeedModelTest.kt` (6 unit test xanh, gồm test biên). Thắng tự viết.
- A2 XONG 2026-11-10: bộ giả lập lên DBC 1.0 (ĐAKS main, commit DBC `4f34f34`), 8 kịch bản gồm `khoi_dong`, chạy song song không timeout giả; spec gói tin v1 đã duyệt. Logic VcuStatus của ECU1 giả còn 7 chỗ "TẠM — chờ ĐAKS chốt" (`simulator/README.md` mục 10).
- A3 XONG 2026-11-13 = Mốc 1 đạt: `WsTransport.kt` (callbackFlow, tự nối lại 1 s), `SignalTable.kt` (bảng tín hiệu, version/seq, timeout 500 ms) + `SignalTableTest.kt` (8 test), `VehicleRepository.kt` (2 vòng: gói đến + 50 ms), `HmiViewModel.kt`, `HmiScreen.kt` hiện số liệu thật. Đã thấy trên điện thoại: số liệu chạy từ giả lập; tắt giả lập → "—" trong khoảng 0,5 s; tự nối lại; mất một ECU → chỉ ô của ECU đó "—".
- A5 làm sớm: khoá/mở khoá cửa trung tâm (F10) XONG 2026-11-13 — `LockController.kt` + `LockControllerTest.kt` (10 unit test), nối qua `WsTransport.kt`, `VehicleRepository.kt`, `HmiViewModel.kt`, `HmiScreen.kt` (commit `a97f5ce`). A5 chỉ còn phần cảnh báo: danh sách cảnh báo, quy tắc xếp ưu tiên, luân phiên, hiển thị `DoorWarnLevel` (F6).
- Công cụ đo Q9 (2026-11-14, Claude viết; đã chạy thử với app thật): app ghi log CSV (`PerfLog.kt` + `PerfLogTest.kt` 6 test; `LockController` ghi kết quả từng lệnh, thêm 2 test; `HmiViewModel` đổi sang `AndroidViewModel` để có thư mục ghi file); gateway ghi log với `--perf-log`; `simulator/analyze_perf.py` tính Q9a–Q9e (README giả lập mục 12). Tổng 33 unit test lúc đó.
- A4 XONG 2026-11-22: giao diện HMI ngang (Claude viết, Thắng chạy thử đủ kịch bản). `DashMapper.kt` (hàm thuần `VehicleState` → `DashUi`) + `DashMapperTest.kt` (12 test; tổng **45 unit test xanh**), `DashTheme.kt` (màu ngày/đêm theo R121, tương phản ≥ 4,5:1), `DashWidgets.kt` (đồng hồ cung, đèn báo vẽ tay, nhịp nháy 1,5 Hz bằng `LaunchedEffect`), `CarView.kt` (sedan tự vẽ: cửa mở, đèn cốt/pha, phanh, xi-nhan, khoá), `HmiScreen.kt` (hàng đèn báo, tốc độ, xe + khoá + P R N D, pin, dải cảnh báo tạm chỉ báo mất kết nối), `MainActivity.kt` (edge-to-edge). Quyết định: ô phải là cung PIN; vòng quay mô-tơ (F2) và điện áp là số phụ, vì xe điện một cấp số nên vòng quay tỉ lệ với tốc độ. Không mô phỏng thiết kế xe của hãng thật (sở hữu trí tuệ). Giả lập: kịch bản `nhieu_canh_bao` thêm đoạn xi-nhan phải + đèn pha + mở DoorRR.
- Q6 đo 2026-11-22 bằng `dumpsys gfxinfo` (chi tiết trong `docs/dacn-co-so-thong-so.md`): bản release + tối ưu vẽ lại (mỗi khối chỉ nhận đúng giá trị nó dùng) → khung chậm ~9 %, p90 16 ms, p95 17 ms, 0 khung > 700 ms → đạt Q6 mới. `app/build.gradle.kts` có thêm dòng `signingConfig = signingConfigs.getByName("debug")` trong `release` để cài bản release lên máy đo (Thắng đồng ý). Làm tính năng thì để Build Variant = debug.
- A5 XONG 2026-11-22 (phần cảnh báo; phần khoá xong 13/11): `Warnings.kt` — `warningsOf` (hàm thuần: trạng thái xe + `LockUi` → cảnh báo đang bật) + `WarningRotator` (máy trạng thái 4 quy tắc: đỏ thắng vàng; đỏ ngắt ngay; vàng luân phiên 3 s kèm "k/N", vàng mới vào lượt kế chứ không ngắt; hết điều kiện rời dải ngay; đỏ tắt thì hiện lại vàng bị che, đếm lại 3 s) + `WarningsTest.kt` (16 test; tổng **61 unit test xanh**). `HmiViewModel` có `strip: StateFlow<StripUi>` (tính lại khi có gói và mỗi tick 50 ms); `HmiScreen.WarningStrip` chỉ vẽ. Quyết định A5 (Thắng chốt 22/11): chỉ "cửa mở khi xe chạy" (`DoorWarnLevel` = `Warning`) là đỏ; "mất kết nối gateway" là vàng; app không phát âm báo (âm thanh là việc của buzzer ECU1); lỗi khoá hiện cả dưới nút khoá lẫn trên dải; khi đỏ che vàng thì góc phải ghi "+N" (giữ, vì các vàng bị che vẫn thấy ở đèn báo / ô "—" / dòng dưới nút khoá). Unit test chỉ chạy được ở Build Variant debug (AGP 9 không tạo `testReleaseUnitTest`).
- **Mốc 2026-12-08: app chạy với bus CAN thật.** Gateway `simulator/gateway.py` chạy trên Jetson Orin Nano (`192.168.1.5`, `can0` mttcan 500 kbit/s; Python 3.10.12, cài bằng `simulator/requirements-jetson.txt` vì websockets 17.x không cài được trên 3.10 → ghim 16.1.1). Trên bus: ECU2 Pedal và ECU3 Body (bản PCB) của ĐAKS; ECU1 chưa chạy. Gateway ~20 gói/s, không mất gói, giá trị khớp `candump`. App nối qua Wi-Fi nhà: `GATEWAY_URL` = `ws://192.168.1.5:8765` và thêm IP này vào `network_security_config.xml` — đã merge vào main 08/12 (merge `18d7163`); từ 09/12 thay bằng danh sách `GATEWAY_URLS` (mục dưới). Thắng kiểm theo kịch bản: xi-nhan, cửa, đèn pha, phanh, nút khoá ECU3 và lệnh khoá từ app đều đúng; app báo mất tín hiệu ECU1 (đúng thiết kế).
- **09/12/2026: app nối hotspot Jetson — `feat/transport-wifi` đã merge vào main 09/12 (merge `470f37c`).** Phát hiện 22:48: điện thoại nối hotspot `hmi-hotspot` của Jetson (`10.42.0.1`, không Internet; trên Jetson tạo bằng nmcli, `autoconnect no`) thì Android vẫn để 4G làm mạng mặc định → app không tới gateway; tắt 4G thì tới được. Sửa ở tầng Transport: `WsTransport` xin mạng Wi-Fi **không đòi Internet** (`requestNetwork`, `TRANSPORT_WIFI`, bỏ `NET_CAPABILITY_INTERNET`) và mở socket bằng `network.socketFactory` (không `bindProcessToNetwork`); không có Wi-Fi thì dùng mạng mặc định; mất Wi-Fi thì huỷ kết nối ngay để nối lại. `AppConfig.GATEWAY_URLS` = `ws://10.42.0.1:8765`, `ws://192.168.1.8:8765` (Jetson ở nhà giờ là `.8`, laptop chiếm `.5`). Chọn địa chỉ: `nextUrlIndex` (`GatewayUrls.kt`, hàm thuần + `GatewayUrlsTest`): lần nối thất bại → địa chỉ kế (quay vòng); đã nối được rồi mới mất → thử lại chính địa chỉ đó trước. Quyền thêm: `ACCESS_NETWORK_STATE`, `CHANGE_NETWORK_STATE`. Spec gói tin mục 2 đã ghi (không đổi gói tin, vẫn v1). `GatewayUrlsTest` 8 test, tổng **69 unit test xanh** (09/12). **Thử trên điện thoại 09/12 23:00–23:15, cả 3 trường hợp đạt:** (1) Wi-Fi nhà → nối `192.168.1.8` qua Wi-Fi; (2) hotspot `CanHmi-Jetson`, 4G bật → mất Wi-Fi nhà, huỷ kết nối sau 5 ms, nối `10.42.0.1` qua Wi-Fi sau ~2 s; (3) tắt hotspot → huỷ sau 11 ms, về Wi-Fi nhà, nối lại `.8` sau 5,3 s. Hotspot trên Jetson: kết nối nmcli `hmi-hotspot` (SSID `CanHmi-Jetson`, `autoconnect no`), bật kèm hẹn giờ tự tắt; cách bật và lưu ý 4G ở `simulator/README.md` mục 9.
- Gateway kiểm dải DBC (09/12, `feat/gw-range-check` đã merge vào main, merge `86d426e`): gửi `"SNA"` khi giá trị ngoài dải DBC hoặc số không có tên ở tín hiệu liệt kê (E7 của ĐAKS); `simulator/test_range_check.py` 17 test. **Chạy trên Jetson từ 09/12 22:34:** 17/17 test, `out_of_range` 0, 3 ECU `ok`.
- **A6 đang làm — đo Q8/Q9 ngày 10/12/2026** (nhánh `feat/a6-prep`, đã merge vào main 10/12, merge `79fd113`): lượt A qua hotspot Jetson, bus CAN thật, app release, 872 s / 17 646 gói / 82 lệnh. **Đạt:** Q8b (82/82 lệnh, chậm nhất 45 ms), Q9a (0 gói mất), Q9c (3,9 ± 4,2 ms), Q9d (p95 25 ms). **Không đạt: Q9b** (117,7 ms, ngưỡng 50 ms; trễ ở Wi-Fi hoặc điện thoại, không phải gateway, nghi do tiết kiệm điện Wi-Fi của điện thoại hoặc nhiễu 2,4 GHz; Thắng quyết không đo lại, giữ nguyên ngưỡng). Phần bus → app của Q4 (p95): cảnh báo 11,8 ms, chu kỳ 51,5 ms. M-03 (đã ghi vào ĐAKS `docs/ket-qua-kiem-thu.md`, 10/12): p50 28,1 / p95 49,9 / max 96,3 ms. Không đo đối chứng Wi-Fi nhà. Giữ ngưỡng mất kết nối 500 ms. Chi tiết: `docs/do-kiem/a6-ket-qua-1012.md`; cách đo: `docs/do-kiem/a6-runbook.md`; dữ liệu thô: `docs/do-kiem/a6-1012/`.
- Sửa giờ gateway (10/12): dịch vụ `can-gateway` lấy giờ lúc khởi động, trước khi NTP đồng bộ, nên `t_gw_ms` sai hàng giờ; `timing.wall_ms()` trên Linux nay hỏi thẳng giờ hệ thống. **Chưa chép lên Jetson** (Thắng làm).
- A6 kiểm thủ công (10/12): `docs/do-kiem/a6-thu-cong.md`. Q1 đạt: đèn cốt/pha đã sửa thành 5 tia theo R121 (nhánh `fix/ui-r121`, đã merge vào main 10/12, merge `48e320b`). Q7 đạt: mọi chữ và đèn báo, cả ngày và đêm.
- **Thắng quyết 10/12 cho phần còn lại của A6:** Q3 không thử với người (thay bằng phân tích thiết kế); không làm buổi camera, nên Q4 (45,8 / 85,5 ms) và Q8a (34 ms) **đạt theo ước lượng**; T4 **đạt theo đối chiếu**; T10 đối chiếu ĐAKS, mới một phần. Các điểm khác đề xuất: `docs/dacn-co-so-thong-so.md` mục 5.
- Q2 **đạt** (10/12): 89,4 lần/phút cả hai bên, đo từ video màn hình bằng `simulator/q2_blink.py`.
- T1–T10: đạt T2, T5, T6, T9, T3 (ước lượng), T1 và T4 (đối chiếu; bảng T1 ở `docs/do-kiem/a6-thu-cong.md` mục 8); một phần T7, T10; không thực hiện T8. Chữ dải cảnh báo tăng 15 → **25 sp** (FAA HFDS ≥ 16′ ở 70 cm; commit `0172a75`, **77 unit test xanh**), đã kiểm trên máy ngày + đêm; câu trên dải không quá 48 ký tự (có unit test). Số P R N D 24 sp (15,9′) sát dưới mức, chưa sửa.
- T1 chờ Thắng quyết: app chưa hiển thị `IgnitionOn` (F11) và không dùng `PedalLost`, `BodyLost` (F7; app dùng `ecu.* = timeout` thay).
- Tiếp theo: video demo kèm phép thử T10, kịch bản ở `docs/do-kiem/a6-video-demo.md`. **Không tắt nguồn Jetson khi thử T10** (ECU1 lấy điện USB từ Jetson).
- Trạng thái ĐAKS được Thắng cập nhật vào chat Claude app của ĐACN để hai bên khớp nhau. Buổi báo cáo tiến độ với thầy ngày 5/11/2026 đã qua.
- CLAUDE.md đã nhiều lần bị trả về bản cũ. Nguyên nhân đã xác định 2026-11-21: Android Studio đang mở file sẽ lưu đè bằng bản cũ trong bộ nhớ. Quy tắc: trước khi Claude ghi file thì Thắng đóng tab file đó, hoặc sau khi ghi thì dùng **File → Reload All from Disk**. Trước khi làm việc: `git diff CLAUDE.md`; nếu thấy mất các mục trên thì báo Thắng.

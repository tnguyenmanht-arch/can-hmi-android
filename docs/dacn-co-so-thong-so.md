# ĐACN — Cơ sở cho các thông số trong đề xuất HMI

Tài liệu bổ sung cho "Đề xuất ĐACN — HMI màn hình trung tâm trên Android" (bản 5/10, thầy đã duyệt). Mục đích: mỗi con số trong mục 3, 4, 6 của đề xuất đều trả lời được câu "lấy ở đâu ra". Không đổi hướng đồ án, chỉ đổi cách lập luận và vài giá trị.

Lập ngày 2026-10-23. Nguồn ở cuối; dòng nào ghi "chưa đối chiếu" thì phải tự mở bản gốc trước khi đưa vào báo cáo.

## 0. Nguyên tắc: chia mọi thông số thành 3 loại

Hội đồng không bắt mọi số đều có chuẩn, nhưng sẽ hỏi số đó thuộc loại nào. Trong báo cáo, mỗi thông số ghi rõ một trong ba nhãn:

| Nhãn | Nghĩa | Ví dụ | Cách bảo vệ |
|---|---|---|---|
| **[C] Chuẩn** | Chuẩn/quy định nêu thẳng giá trị | Màu đèn báo theo R121 Table 1 | Dẫn điều khoản |
| **[S] Suy ra** | Tính ra từ chuẩn hoặc nghiên cứu bằng công thức | Cỡ chữ từ góc nhìn 16′ và khoảng cách mắt | Trình bày công thức + giả thiết |
| **[H] Hiệu chỉnh** | Không có chuẩn; chốt bằng đo theo phương pháp ghi trước | Ngưỡng mất kết nối Jetson | Ghi phương pháp chốt + kết quả đo |

Điểm yếu của bản đề xuất hiện tại: nhiều số loại [H] được viết như "đề xuất" mà không có phương pháp chốt, nên nghe mông lung. Sửa bằng cách (1) chuyển được số nào sang [C]/[S] thì chuyển, (2) số nào còn [H] thì ghi rõ đo gì, bao nhiêu mẫu, chọn theo thống kê nào.

Lưu ý phạm vi áp dụng: R121, R48, NHTSA là quy định/hướng dẫn cho xe thật (phê duyệt kiểu, thiết bị trong xe). App chạy trên điện thoại không "tuân thủ" được theo nghĩa pháp lý; trong báo cáo dùng cụm "áp dụng làm tiêu chí thiết kế, tham chiếu theo R121…", không viết "đạt chuẩn R121".

## 1. Bảng tổng hợp: trước và sau

| # | Bản đề xuất | Sửa thành | Nhãn | Cơ sở |
|---|---|---|---|---|
| Q1 | Màu/ký hiệu đúng R121 Table 1 | Giữ. Thêm: cửa mở không có trong Table 1 → R121 §5.4.2 cho tự chọn màu theo ISO 2575 §5 → chọn đỏ | [C] | R121 §5.4.1, §5.4.2, Table 1 |
| Q2 | Xi-nhan 60–120 lần/phút | Giữ 90 ± 30 lần/phút (1,5 ± 0,5 Hz); thêm: biểu tượng sáng ≤ 1 s sau khi `TurnLeft/Right` = 1 | [C] | R48 §6.5.7 (chưa đối chiếu), R6 §6.4 |
| Q3 | Đọc trong một lần liếc ≤ 2 s | Thay bằng tiêu chí NHTSA đầy đủ cho thao tác; bản rút gọn đo được: thử che mắt (occlusion) 1,5 s mở / 1,5 s che, TSOT ≤ 9 s | [C] + [S] | NHTSA 2013 §VI.E.14, ISO 16673 |
| Q4 | Trễ CAN → màn hình ≤ 200 ms ("gấp đôi timeout") | Tách 2 loại: cảnh báo/đèn báo ≤ 100 ms; giá trị chu kỳ ≤ 100 ms + chu kỳ gửi của gateway (50 ms) = 150 ms; báo p95 | [S] | Ngưỡng 0,1 s (Miller 1968, Card 1991, Nielsen 1993) + ngân sách trễ |
| Q5 | Hiện "không có dữ liệu" ≤ timeout + 200 ms | ≤ timeout DBC + chu kỳ gateway + Q4 | [S] | Công thức ngân sách |
| Q6 | 60 fps | Thời gian khung p95 ≤ 16,7 ms (ở 60 Hz), 0 khung "đóng băng" (> 700 ms) | [C] | Android developers: Jank |
| Q7 | Tương phản ≥ 4,5:1 (WCAG) | Chữ thường ≥ 4,5:1; chữ quan trọng (tốc độ, dải cảnh báo) ≥ 7:1 | [C] | WCAG 1.4.3/1.4.6; FAA HFDS §5.1.6.14 (> 3:1, ưu tiên 7:1) |
| Q8 | Bấm khoá → thấy trạng thái ≤ 500 ms | Phản hồi tại chỗ ("đang xử lý") ≤ 100 ms; trạng thái xác nhận ≤ 1,0 s; quá 1,0 s → cảnh báo "không phản hồi" | [S] | Ngưỡng 0,1 s / 1,0 s (Nielsen 1993); ESoP §4.3.4.7 |
| Mới | — | Cỡ chữ tối thiểu tính từ góc nhìn: thông tin quan trọng ≥ 16′, nên 22–24′ | [S] | FAA HFDS §5.1.8.10 |
| Ngưỡng | Cảnh báo cửa mở > 3 km/h; tự khoá > 15 km/h | 15 km/h: có dẫn chứng xe thật. 3 km/h: ghi rõ là tham số hiệu chỉnh | [H] | Hyundai Tucson 2025 (15 km/h); Renault Kadjar (~20 km/h) |
| Cảnh báo | Xếp ưu tiên 4 quy tắc; luân phiên 3 s | Giữ, nhưng dẫn nguồn cho từng quy tắc; 3 s suy ra từ thời lượng một lần liếc | [C] + [S] | ESoP §4.3.3.4; R121 §5.5.1.2.1, §5.5.1.3–4; ISO/TS 16951 |

## 2. Chi tiết từng thông số

### Q1 — Màu và ký hiệu đèn báo [C]

Đã đối chiếu R121 Table 1 (bản đọc được trên trang MLIT, bản gốc "00"):

| Đèn báo | Mục Table 1 | Màu |
|---|---|---|
| Xi-nhan | 5 | Xanh lá |
| Đèn cốt | 2 | Xanh lá |
| Đèn pha | 3 / 3a | Xanh dương |
| Lỗi sạc ắc quy | 12 | Đỏ |
| Nhiên liệu thấp | 9 | Vàng |
| Cửa mở | **Không có** | Tự chọn |

- Cửa mở không có trong Table 1 → theo §5.4.2, đèn báo không liệt kê được dùng màu nhà sản xuất chọn, theo nguyên tắc màu của ISO 2575 §5. Bản đề xuất ghi đúng ý này.
- R121 không tự định nghĩa nghĩa của đỏ/vàng/xanh; nó dẫn sang ISO 2575 §5 (có phí). Trong báo cáo viết: "nghĩa màu theo ISO 2575 §5 mà R121 §5.4.2 dẫn tới" và **chưa đối chiếu bản gốc ISO 2575**.
- Pin yếu: R121 mục 12 là "lỗi sạc", không phải "pin yếu" của xe điện. Đề xuất đang dùng `LowBattWarn` ở mức vàng → hợp lý hơn khi ví với mục 9 (mức năng lượng thấp, màu vàng). Nên sửa câu "lỗi sạc pin màu đỏ" cho khớp ý.
- Khi viết báo cáo nên dẫn bản R121 hiện hành từ trang UNECE (bản "01" có sửa đổi) thay vì bản gốc.

### Q2 — Nhịp nháy xi-nhan [C]

- R48 §6.5.7 quy định đèn xi-nhan nháy 90 ± 30 lần/phút và giới hạn thời gian từ lúc bật công tắc đến lúc đèn sáng lần đầu (khoảng 1 s). **Chưa đối chiếu được bản R48** trong lần tra này; bắt buộc mở bản gốc trước khi trích.
- Đã đối chiếu được: R6 §6.4 dùng tần số 1,5 ± 0,5 Hz khi đo quang học đèn xi-nhan (= 90 ± 30 lần/phút). Dùng làm nguồn phụ.
- Thêm yêu cầu có cơ sở: biểu tượng trên app phải sáng trong ≤ 1 s sau khi tín hiệu bật (lấy theo giới hạn bật đèn của R48). Q4 (≤ 100 ms) đã thoả dư điều này, nên ghi cho đủ ý.
- Thiết kế: app tự nháy 1,5 Hz khi `TurnLeft` = 1 (không bám theo từng nhịp trên CAN). Lý do: nếu bám theo khung CAN thì nhịp bị méo do jitter Wi-Fi.

### Q3 — Đọc trong một lần liếc [C] + [S]

Bản đề xuất rút gọn NHTSA thành "mỗi lần liếc ≤ 2 s", chưa đúng với cách NHTSA chấm. Tiêu chí thật (NHTSA 2013, §VI.E.14, áp dụng cho **một thao tác**, 24 người thử, đạt nếu ≥ 21/24 người thoả):

| Tiêu chí | Giá trị |
|---|---|
| Tỉ lệ lần liếc dài hơn 2,0 s | ≤ 15 % |
| Thời gian trung bình một lần liếc | ≤ 2,0 s |
| Tổng thời gian rời mắt khỏi đường (TEORT) | ≤ 12,0 s |
| Phương án thay thế: thử che mắt (ISO 16673), mở 1,5 s / che 1,5 s | Tổng thời gian mở (TSOT) ≤ 9 s |

Con số 9 s khớp với 12 s vì mỗi khoảng mở 1,5 s tương ứng 2,0 s rời mắt khi lái mô phỏng (1,5 / 2,0 × 12 = 9).

Áp dụng vào đồ án (sửa T8):
- **Thao tác đem thử: khoá/mở khoá cửa.** Đây là thao tác duy nhất của app, nên chính nó là "testable task" theo NHTSA.
- **Cách đo khả thi cho sinh viên:** thử che mắt bằng cách cho màn hình app tự tắt/bật 1,5 s / 1,5 s (làm trong app, chế độ test). Người thử làm thao tác khoá; tổng thời gian màn hình bật đến khi xong ≤ 9 s.
- **Đọc thông tin chính:** hiện màn hình 1,5 s (bằng một khoảng mở của ISO 16673) rồi tắt, người thử nói lại tốc độ, số, cảnh báo. Dùng 1,5 s thay cho 2 s vì 1,5 s có nguồn.
- Số người: NHTSA dùng 24. Đồ án làm được 5–10 người thì ghi rõ "phiên bản rút gọn, không đủ cỡ mẫu của NHTSA, kết quả chỉ mang tính chỉ báo". Ghi thẳng giới hạn này còn hơn để hội đồng tự phát hiện.

### Q4 — Độ trễ hiển thị [S]

Vấn đề của bản đề xuất: "≤ 200 ms = gấp đôi timeout 100 ms" ghép hai đại lượng không liên quan (timeout dùng để phát hiện mất tín hiệu, không phải ngưỡng người dùng cảm nhận).

Cơ sở mới gồm 2 phần:

1. **Ngưỡng cảm nhận:** 0,1 s là giới hạn để người dùng thấy hệ thống phản hồi "tức thời" (Miller 1968; Card và cộng sự 1991; Nielsen 1993). Đèn báo trên app mà trễ dưới 0,1 s so với sự kiện thì người lái không phân biệt được.
2. **Ngân sách trễ** (chia tổng trễ thành từng đoạn, đo được từng đoạn):

```
t_tổng = t_chờ_gateway + t_gateway_xử_lý + t_WiFi + t_app_xử_lý + t_vẽ + t_màn_hình
```

| Đoạn | Giá trị | Ghi chú |
|---|---|---|
| t_chờ_gateway | 0 với cảnh báo (gửi ngay khi đổi); ≤ 50 ms với giá trị chu kỳ | Theo thiết kế gói tin mục 5: ảnh chụp mỗi 50 ms |
| t_gateway_xử_lý + t_WiFi + t_app_xử_lý | đo | Đo khứ hồi rồi chia đôi |
| t_vẽ + t_màn_hình | 1–3 khung, mỗi khung 16,7 ms ở 60 Hz | Đo bằng camera |

Yêu cầu sửa:
- **Q4a — cảnh báo, đèn báo (thay đổi trạng thái):** p95 ≤ 100 ms. Cơ sở: ngưỡng 0,1 s.
- **Q4b — giá trị chu kỳ (tốc độ, vòng tua, pin):** p95 ≤ 100 ms + 50 ms = 150 ms. Cơ sở: ngưỡng 0,1 s cộng thời gian chờ tối đa do chu kỳ gửi của gateway gây ra.
- Báo cáo **trung vị, p95, max** (1000 mẫu), không chỉ trung bình. Hội đồng hay hỏi trường hợp xấu nhất.

Cách đo đầu-cuối thật (sửa T3, T10): ECU1 đảo một LED **cùng lúc** gửi khung CAN cảnh báo. Quay slow-motion 240 fps một khung hình chứa cả LED và màn hình điện thoại, đếm số khung từ lúc LED đổi đến lúc app đổi. Độ phân giải 1/240 s ≈ 4,2 ms. Cách này không cần đồng bộ đồng hồ giữa Jetson và điện thoại, và đo đúng độ trễ mà mắt người thấy. Đo trên cùng laptop (T3 cũ) chỉ còn là phép đo phụ, vì nó bỏ qua Wi-Fi và điện thoại thật.

### Q5 — Thời gian hiện "không có dữ liệu" [S]

```
t_phát_hiện ≤ timeout_DBC + chu_kỳ_gateway + Q4a
```

- `timeout_DBC` lấy từ `vehicle.dbc` của ĐAKS (tương ứng cơ chế deadline monitoring của COM). Con số này thuộc ĐAKS; app chỉ cộng thêm phần của nó.
- Ví dụ `VehicleSpeed` timeout 100 ms: t ≤ 100 + 50 + 100 = 250 ms.
- Cơ sở cho việc phải báo: ESoP §4.3.5.4 — thông tin về trạng thái hiện tại và sự cố phải được trình bày cho người lái.

**Ngưỡng mất kết nối Jetson (500 ms)** hiện là [H] không có phương pháp. Sửa:
- Tuần đầu, ghi khoảng cách thời gian giữa hai gói liên tiếp trên Wi-Fi thật (≥ 10 000 gói, cả lúc phòng đông người).
- Chọn ngưỡng = lớn hơn p99,9 của phân bố đó, làm tròn lên bội số của 50 ms. Mục tiêu: báo nhầm ít hơn 1 lần/giờ.
- Ghi trong báo cáo: "ngưỡng 500 ms là giá trị khởi đầu; chốt theo phân bố đo ở mục …".

### Q6 — Độ mượt giao diện [C]

Theo tài liệu chính thức của Android (Jank):
- Ở 60 fps mỗi khung phải vẽ xong dưới 16 ms; 90 fps là 11 ms; 120 fps là 8 ms. Khung quá hạn bị bỏ hẳn, không phải hiện trễ.
- Khung "đóng băng" (frozen) là khung vẽ lâu hơn 700 ms; "không khung nào được quá 700 ms".

Yêu cầu sửa: trong kịch bản tăng tốc, **p95 thời gian khung ≤ 16,7 ms** (theo tần số quét thực của điện thoại; nếu máy 120 Hz thì ghi rõ chọn chạy 60 Hz hay 120 Hz) và **0 khung đóng băng**. Đo bằng profiler của Android Studio hoặc `adb shell dumpsys gfxinfo <package>` (có sẵn tỉ lệ khung giật và các phân vị). Bỏ cụm "không giật" vì không đo được.

Tỉ lệ khung chậm cho phép (ví dụ ≤ 5 %): không tìm được nguồn công bố, nên nếu dùng thì ghi [H].

### Q7 — Tương phản [C]

- Chuẩn đúng lĩnh vực là ISO 15008 (hiển thị trong xe), mục 4.3.2 "Minimum contrast ratio". **Có phí, chưa đọc được giá trị.** Nên ghi rõ là đã biết chuẩn này nhưng dùng tài liệu miễn phí thay thế.
- Tài liệu miễn phí thay thế:
  - WCAG 2.1/2.2 SC 1.4.3: chữ thường ≥ 4,5:1 (bản đề xuất đang dùng). SC 1.4.6 (mức AAA): ≥ 7:1.
  - FAA Human Factors Design Standard (HF-STD-001, chương 5 cập nhật) §5.1.6.14: tương phản chữ/nền **phải > 3:1, ưu tiên 7:1**; §5.1.6.15: dưới ánh sáng mạnh không thấp hơn 2:1.
- Yêu cầu sửa: chữ thường ≥ 4,5:1; **chữ quan trọng (tốc độ, dải cảnh báo, đèn báo) ≥ 7:1**, cả chế độ ngày và đêm. Cơ sở: mức "ưu tiên" của FAA HFDS và mức AAA của WCAG.

### Mới — Cỡ chữ tối thiểu [S]

Bản đề xuất chưa có số cho cỡ chữ, chỉ dẫn chung "Android for Cars". Thêm:

- FAA HFDS §5.1.8.10: chiều cao ký tự ≥ 16′ (phút góc) cho thông tin quan trọng, **ưu tiên 22–24′**; ≥ 10′ cho thông tin không quan trọng.
- Đổi góc sang mm theo khoảng cách mắt d: `h = 2 · d · tan(θ / 2)`.
- Giả thiết d = 700 mm (điện thoại gắn giá ở vị trí màn hình giữa; **đo lại trên bàn demo**):

| Loại | Góc | Chiều cao chữ hoa h | Cỡ chữ (Roboto, chữ hoa ≈ 0,711 em) |
|---|---|---|---|
| Không quan trọng | 10′ | 2,04 mm | ≈ 18 sp |
| Quan trọng, tối thiểu | 16′ | 3,26 mm | ≈ 29 sp |
| Quan trọng, nên dùng | 24′ | 4,89 mm | ≈ 43 sp |

(1 dp = 1/160 inch = 0,159 mm; sp ≈ dp khi cỡ chữ hệ thống mặc định. Cách Android quy đổi dp chỉ gần đúng với kích thước thật, nên in thử rồi đo bằng thước trên điện thoại thật.)

Đây là ví dụ tốt cho nhãn [S]: không có chuẩn nào ghi "29 sp", nhưng con số suy ra được từ chuẩn và giả thiết ghi rõ.

### Q8 — Vòng lệnh khoá cửa [S]

Vấn đề: 500 ms không có nguồn. ESoP §4.3.4.7 chỉ yêu cầu phản hồi "kịp thời và dễ nhận biết", không cho số.

Sửa thành 2 mốc theo các ngưỡng thời gian phản hồi kinh điển (Miller 1968; Card 1991; Nielsen 1993):
- **Q8a — phản hồi tại chỗ** (ổ khoá chuyển "đang xử lý"): ≤ 100 ms sau khi chạm. Ngưỡng 0,1 s = người dùng thấy tức thời. Việc này app làm cục bộ, không phụ thuộc mạng.
- **Q8b — trạng thái xác nhận từ ECU3:** ≤ 1,0 s. Ngưỡng 1,0 s = người dùng còn giữ được mạch thao tác.
- **Ngưỡng báo "không phản hồi":** đặt bằng Q8b = 1,0 s (thay 500 ms trong bảng cảnh báo mục 6). Nếu đo khứ hồi thực tế p99 thấp hơn nhiều thì vẫn giữ 1,0 s, vì đó là giới hạn trải nghiệm, không phải giới hạn mạng.

### Ngưỡng tốc độ 3 km/h và 15 km/h [H]

- **Tự khoá > 15 km/h:** có dẫn chứng. Hướng dẫn sử dụng Hyundai Tucson 2025: "All doors will be automatically locked when vehicle speed exceeds 15 km/h (9 mph)."
- **Cảnh báo cửa mở > 3 km/h:** chưa tìm được xe thật dùng 3 km/h. Ví dụ tìm được: Renault Kadjar phase 2 hiện cảnh báo cửa mở khi đạt khoảng 20 km/h. Các hãng chọn khác nhau, nên đây là **tham số hiệu chỉnh** (calibration), không phải chuẩn.
- Cách viết trong báo cáo: "ngưỡng là tham số hiệu chỉnh; xe thật dùng khoảng 15–20 km/h (dẫn chứng); đồ án chọn 3 km/h vì tốc độ trên bàn là giả lập và để cảnh báo sớm ngay khi xe lăn bánh; ngưỡng đặt bằng hằng số trong cấu hình nên đổi được". Ngưỡng này dùng chung với buzzer ECU1 nên quyết định nằm ở ĐAKS.
- Hai ngưỡng phải có **trễ (hysteresis)** để không bật/tắt liên tục quanh ngưỡng, ví dụ bật > 3 km/h, tắt < 2 km/h. Bản đề xuất chưa có ý này; giá trị trễ là [H].

### Quy tắc xếp ưu tiên cảnh báo (mục 6) [C] + [S]

Bốn quy tắc trong đề xuất đều có thể dẫn nguồn:

| Quy tắc | Nguồn |
|---|---|
| 1. Đỏ thắng vàng | ESoP §4.3.3.4: "Information with higher safety relevance should be given higher priority" |
| 2. Cảnh báo đỏ mới ngắt thông điệp đang hiện | ESoP §4.3.3.4; R121 §5.5.1.4 (một số đèn báo phải đẩy mọi ký hiệu khác ra khỏi vùng chung) |
| 3. Nhiều cảnh báo vàng thì luân phiên | R121 §5.5.1.2.1: khi có từ 2 đèn báo trở lên, được lặp lại tự động theo trình tự trong vùng chung |
| 4. Hết điều kiện thì rời dải ngay | R121 §5.3.5: đèn báo không được sáng trừ khi đang báo sự cố/trạng thái tương ứng |

Thêm:
- **"Mỗi đèn báo một ô cố định"** cũng có nguồn: R121 §5.5.1.3 — đèn báo phanh, đèn pha, xi-nhan, dây an toàn không được hiện chung một vùng. Nên dẫn điều này cho hàng đèn báo.
- **Chu kỳ luân phiên 3 s** [S]: mỗi thông điệp phải hiện đủ lâu để đọc được trong một lần liếc (trung bình ≤ 2,0 s theo NHTSA) → chu kỳ phải > 2 s; chọn 3 s để có dư.
- **Thứ tự giữa các cảnh báo cùng mức:** chuẩn đúng lĩnh vực là ISO/TS 16951 (xác định mức ưu tiên thông điệp trong xe). Chuẩn có hai phương pháp: tính chỉ số ưu tiên từ điểm "mức nghiêm trọng" và "mức khẩn cấp" do nhiều người đánh giá cho điểm, hoặc so sánh từng cặp (Annex A). Chuẩn có phí, chưa đọc được công thức. Hướng làm khả thi: nhờ 5–10 bạn so sánh từng cặp 7 cảnh báo trong bảng mục 6 (21 cặp), xếp thứ tự theo số lần thắng. Ghi rõ là "theo tinh thần phương pháp so sánh cặp của ISO/TS 16951, rút gọn". Việc này cũng làm phần "bài toán xếp ưu tiên" có thực nghiệm, đỡ bị coi là quy tắc tự đặt.
- Mức "Đỏ" cho "mất kết nối Jetson": nên hạ xuống Vàng hoặc giải thích. Theo chính lập luận 3 tầng, mất app không làm mất an toàn (tầng 1–2 vẫn chạy), nên xếp ngang "cửa mở khi xe chạy" là mâu thuẫn.

## 3. Việc phải sửa trong tài liệu (lệch nội bộ)

- Header PDF và mục 2 vẫn ghi "cụm đồng hồ" → đổi thành "màn hình trung tâm".
- `VehSpeed` / `VehicleSpeed` → thống nhất theo `vehicle.dbc`.
- DBC 0.1 (slide) / 0.2 (PDF) → khớp bản DBC hiện tại (0.2-draft, as of 2026-10-25).
- Đề xuất dùng `LockStatus` và `LockCommand` như tên tín hiệu, nhưng trong DBC đó là **tên message**. Tín hiệu thật: `LockState`, `LockSource`, `LockCmdCounterEcho`, `LockCmdResult` (trong message `LockStatus` 0x310); `LockReq`, `LockCmdCounter` (trong message `LockCommand` 0x500). Đã sửa trong `CLAUDE.md` mục 4–5.
- `LockCmdResult` có trong bảng cảnh báo nhưng không có trong F10 → đã thêm vào F10 trong `CLAUDE.md`.
- F3 hiển thị `GearActual` (số VCU thực sự vào), không phải `Gear` (số người lái chọn).
- "Từ chối mở khi xe chạy" → theo DBC: ECU3 chỉ từ chối lệnh mở khi > 15 km/h.
- "Lỗi sạc pin màu đỏ" (mục 3) so với `LowBattWarn` mức vàng → xem Q1.

## 4. Những điểm chưa đối chiếu được (phải tự mở bản gốc)

| Điểm | Vì sao | Việc cần làm |
|---|---|---|
| R48 §6.5.7 (90 ± 30 lần/phút, thời gian bật đèn) | Lần tra này chưa lấy được văn bản R48 | Tải R48 bản hiện hành từ trang UNECE, trích nguyên văn |
| Nghĩa màu ISO 2575 §5 | Có phí | Ghi "theo ISO 2575 §5 qua R121 §5.4.2"; nếu thư viện trường có thì đối chiếu |
| ISO 15008 (tương phản, cỡ chữ) | Có phí | Dùng FAA HFDS + WCAG, ghi rõ lý do |
| ISO/TS 16951 (công thức chỉ số ưu tiên) | Có phí | Chỉ dùng phương pháp so sánh cặp ở mức mô tả |
| R121 bản hiện hành | Bản đọc được là bản gốc "00" | Dẫn bản "01" và sửa đổi mới nhất từ UNECE |

## 5. Nguồn

1. UN Regulation No. 121 — Table 1, §5.1.2, §5.3.5, §5.4.1–5.4.3, §5.5.1. https://www.mlit.go.jp/jidosha/un/UN_R121.pdf
2. UN Regulation No. 6 (OJ L 213, 18.7.2014) — §6.4 tần số 1,5 ± 0,5 Hz; §6.2.2 dẫn sang R48 §6.5.8. https://eur-lex.europa.eu/eli/reg/2014/6/oj/eng
3. NHTSA, Visual-Manual Driver Distraction Guidelines — sửa đổi trên Federal Register 2014 (§VI.E.14, 21/24 người, ≤ 15 % lần liếc > 2,0 s, trung bình ≤ 2,0 s). https://www.govinfo.gov/content/pkg/FR-2014-09-16/pdf/2014-22028.pdf
4. Báo cáo NHTSA (TEORT ≤ 12,0 s; occlusion TSOT ≤ 9 s; 21/24 người). https://nhtsa.gov/node/7146
5. NHTSA DOT HS 811 781 (2013) — nguồn gốc quy tắc 2 s / 12 s và quy đổi 1,5 s che mắt ↔ 2,0 s rời mắt. https://www.nhtsa.gov/sites/nhtsa.gov/files/811781.pdf
6. European Statement of Principles on HMI, Commission Recommendation 2008/653/EC — §4.3.3.1, §4.3.3.4, §4.3.4.7, §4.3.5.4. https://lexaris.de/book/version/documentflat/head/2035825
7. Nielsen, J. (1993), Response Times: The 3 Important Limits (dẫn Miller 1968; Card, Robertson & Mackinlay 1991). https://nngroup.com/articles/response-times-3-important-limits
8. Android Developers — Slow rendering / Jank (16 ms, 700 ms). https://developer.android.com/topic/performance/vitals/jank
9. FAA Human Factors Design Standard, chương 5 cập nhật — §5.1.6.14–15 (tương phản), §5.1.8.10–11 (chiều cao ký tự). https://rosap.ntl.bts.gov/view/dot/71695/dot_71695_DS1.pdf
10. W3C — Understanding SC 1.4.3 Contrast (Minimum). https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
11. ISO/TS 16951:2004 — bản xem trước (phạm vi, hai phương pháp ưu tiên). https://webstore.ansi.org/preview-pages/ISO/preview_ISO+TS+16951-2004.pdf
12. ISO 15008:2017 — bản xem trước (mục lục: 4.3.2 Minimum contrast ratio, 4.5.2 Height). https://webstore.ansi.org/preview-pages/BSI/preview_30299926.pdf
13. Hyundai Tucson 2025 Owner's Manual — tự khoá > 15 km/h. https://ownersmanual.hyundai.com/full_webhelp/NX4/2025/en_GN/id7e44e44865f.html
14. Renault Kadjar phase 2 — cảnh báo cửa mở ở khoảng 20 km/h. https://www.user-manual.renault.com/lv/node/18416

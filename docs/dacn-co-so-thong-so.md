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
| Q3 | Đọc trong một lần liếc ≤ 2 s | Thay bằng tiêu chí NHTSA đầy đủ cho thao tác; bản rút gọn đo được: thử che mắt (occlusion) 1,5 s mở / 1,5 s che, TSOT ≤ 9 s. **Không thử với người** (10/12), thay bằng phân tích thiết kế; xem mục 5 | [C] + [S] | NHTSA 2013 §VI.E.14, ISO 16673 |
| Q4 | Trễ CAN → màn hình ≤ 200 ms ("gấp đôi timeout") | Tách 2 loại: cảnh báo/đèn báo ≤ 100 ms; giá trị chu kỳ ≤ 100 ms + chu kỳ gửi của gateway (50 ms) = 150 ms; báo p95 | [S] | Ngưỡng 0,1 s (Miller 1968, Card 1991, Nielsen 1993) + ngân sách trễ |
| Q5 | Hiện "không có dữ liệu" ≤ timeout + 200 ms | ≤ timeout DBC + chu kỳ gateway + Q4 | [S] | Công thức ngân sách |
| Q6 | 60 fps | (sửa 22/11) Khung chậm (> 16 ms) ≤ 50 % số khung; khung đóng băng (> 700 ms) = 0; p90 thời gian khung ≤ 18,54 ms. Ghi thêm (không có ngưỡng): p95 thời gian khung, tỉ lệ khung lỡ hạn (FrameTimeline) | [C] (chuẩn của Google) | Firebase Performance Monitoring; Android vitals; Android Performance Tuner |
| Q7 | Tương phản ≥ 4,5:1 (WCAG) | Chữ thường ≥ 4,5:1; chữ quan trọng (tốc độ, số, dải cảnh báo) ≥ 7:1; đèn báo (ký hiệu) ≥ 3:1 (sửa 10/12) | [C] | WCAG 1.4.3/1.4.6/1.4.11; FAA HFDS §5.1.6.14 (> 3:1, ưu tiên 7:1) |
| Q8 | Bấm khoá → thấy trạng thái ≤ 500 ms | Phản hồi tại chỗ ("đang xử lý") ≤ 100 ms; trạng thái xác nhận ≤ 1,0 s; quá 1,0 s → cảnh báo "không phản hồi" | [S] | Ngưỡng 0,1 s / 1,0 s (Nielsen 1993); ESoP §4.3.4.7 |
| Q9 (mới, 14/11, theo góp ý của thầy) | — | Hiệu năng đường truyền gateway ↔ app: mất gói ≤ 10⁻³; dao động trễ ≤ 50 ms; trễ một chiều trung bình ≤ 100 ms; trễ khứ hồi lệnh khoá p95 ≤ 1,0 s; ghi thêm khoảng cách gói, băng thông, thời gian kết nối lại | [C] + [S] + [H] | ITU-T Y.1541 lớp QoS 0; Q8b |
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

**Không thực hiện: NHTSA 2013 cần ≥ 24 người thử** (Thắng quyết 10/12/2026). Các phương án rút gọn từng dự kiến (5–10 người, hoặc 1–2 người với mức 27/30 câu đúng) đều bỏ, vì cỡ mẫu không đủ để kết luận.

**Thay bằng phân tích thiết kế:** số thông tin, cỡ chữ, vùng bố cục, tương phản (Q7), dải cảnh báo mỗi lúc một nội dung. Kết quả: các yếu tố đều tốt; riêng chữ số P R N D (15,9′) sát dưới mức khuyến nghị 16′ khi nhìn từ 70 cm. Chữ dải cảnh báo đã tăng lên 25 sp để đạt mức này. Chi tiết: `docs/do-kiem/a6-thu-cong.md` mục 4. Phân tích không thay được người thử, nên không kết luận Q3 đạt hay không đạt.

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
| t_vẽ + t_màn_hình | 1–3 khung, mỗi khung 16,7 ms ở 60 Hz | Ước lượng 2 khung (không đo bằng camera) |

Yêu cầu sửa:
- **Q4a — cảnh báo, đèn báo (thay đổi trạng thái):** p95 ≤ 100 ms. Cơ sở: ngưỡng 0,1 s.
- **Q4b — giá trị chu kỳ (tốc độ, vòng tua, pin):** p95 ≤ 100 ms + 50 ms = 150 ms. Cơ sở: ngưỡng 0,1 s cộng thời gian chờ tối đa do chu kỳ gửi của gateway gây ra.
- Báo cáo **trung vị, p95, max** (1000 mẫu), không chỉ trung bình. Hội đồng hay hỏi trường hợp xấu nhất.

Cách đo đầu-cuối thật (sửa T3, T10): ECU1 đảo một LED **cùng lúc** gửi khung CAN cảnh báo. Quay slow-motion 240 fps một khung hình chứa cả LED và màn hình điện thoại, đếm số khung từ lúc LED đổi đến lúc app đổi. Độ phân giải 1/240 s ≈ 4,2 ms. Cách này không cần đồng bộ đồng hồ giữa Jetson và điện thoại, và đo đúng độ trễ mà mắt người thấy. Đo trên cùng laptop (T3 cũ) chỉ còn là phép đo phụ, vì nó bỏ qua Wi-Fi và điện thoại thật. **Cách đo bằng camera này không thực hiện** (Thắng quyết 10/12/2026).

**Kết quả 10/12/2026 — ước lượng cận trên, chưa đo trực tiếp bằng camera:** trễ bus → app (p95, đo) + 2 khung hình × 17 ms (p95 của Q6).

| | Bus → app | Vẽ | Tổng | Ngưỡng | Kết luận |
|---|---|---|---|---|---|
| Q4a | 11,8 ms | 34 ms | **45,8 ms** | 100 ms | Đạt theo ước lượng |
| Q4b | 51,5 ms | 34 ms | **85,5 ms** | 150 ms | Đạt theo ước lượng |

Phần vẽ phải trên 5 khung thì mới vượt ngưỡng. Hạn chế của ước lượng: `docs/do-kiem/a6-thu-cong.md` mục 5.

### Q5 — Thời gian hiện "không có dữ liệu" [S]

```
t_phát_hiện ≤ timeout_DBC + chu_kỳ_gateway + Q4a
```

- `timeout_DBC` lấy từ `vehicle.dbc` của ĐAKS (tương ứng cơ chế deadline monitoring của COM). Con số này thuộc ĐAKS; app chỉ cộng thêm phần của nó.
- Ví dụ `VehicleSpeed` timeout 100 ms: t ≤ 100 + 50 + 100 = 250 ms.
- Cơ sở cho việc phải báo: ESoP §4.3.5.4 — thông tin về trạng thái hiện tại và sự cố phải được trình bày cho người lái.

**Kết quả 10/12/2026 — đạt theo đối chiếu** (không đo riêng 20 lần mỗi loại): mất ECU2 khoảng 151 ms (ngưỡng 250 ms), mất gateway khoảng 580 ms (ngưỡng 650 ms). Nguồn từng dòng: `docs/do-kiem/a6-thu-cong.md` mục 6.1.

**Ngưỡng mất kết nối Jetson (500 ms)** hiện là [H] không có phương pháp. Sửa:
- Tuần đầu, ghi khoảng cách thời gian giữa hai gói liên tiếp trên Wi-Fi thật (≥ 10 000 gói, cả lúc phòng đông người).
- Chọn ngưỡng = lớn hơn p99,9 của phân bố đó, làm tròn lên bội số của 50 ms. Mục tiêu: báo nhầm ít hơn 1 lần/giờ.
- Ghi trong báo cáo: "ngưỡng 500 ms là giá trị khởi đầu; chốt theo phân bố đo ở mục …".

### Q6 — Độ mượt giao diện [C] (sửa 22/11)

**Cơ sở (đều do Google công bố, không tự đặt):**
- **Android vitals** (tài liệu "Slow rendering"): khung chậm là khung vẽ lâu hơn 16 ms; khung đóng băng là khung vẽ lâu hơn 700 ms; *"không khung nào trong app được quá 700 ms"*.
- **Firebase Performance Monitoring** (công cụ đo của Google, tính ở 60 Hz): một màn hình bị coi là **vẽ chậm** khi *hơn 50 % số khung* mất quá 16 ms; bị coi là **đóng băng** khi *hơn 0,1 % số khung* mất quá 700 ms.
- **Android Performance Tuner** (Google Play): ở 60 fps, khung là **chậm** khi thời gian khung vượt **18,54 ms** (16,67 ms cộng dung sai); có vấn đề khi **≥ 10 % số khung** chậm, tức **p90 thời gian khung > 18,54 ms**.
- **FrameTimeline** (Android 12+): khung giật là khung không hiện lên đúng thời điểm hẹn. Có số đo trong `gfxinfo` (dòng `Janky frames`) nhưng **Google không công bố ngưỡng %**, nên chỉ ghi lại để tham khảo.

**Ghi chú trung thực:** bản trước đặt "p95 ≤ 16,7 ms" và gắn nhãn [C]. Thực ra tài liệu Android chỉ nói "mỗi khung dưới 16 ms"; còn **chọn phân vị 95 là do mình tự đặt**, không có nguồn. Bản sửa này bỏ phân vị tự đặt, chỉ dùng ngưỡng có công bố.

**Tiêu chí:**

| Chỉ số | Ngưỡng | Nguồn |
|---|---|---|
| Tỉ lệ khung chậm (> 16 ms) | ≤ 50 % | Firebase Performance Monitoring |
| Khung đóng băng (> 700 ms) | 0 (chặt hơn mức 0,1 % của Firebase) | Android vitals |
| p90 thời gian khung | ≤ 18,54 ms | Android Performance Tuner (60 fps) |
| p95 thời gian khung; tỉ lệ lỡ hạn (FrameTimeline) | Chỉ ghi lại | Không có ngưỡng công bố |

Lưu ý khi viết báo cáo: Android Performance Tuner vốn dành cho game và đo khoảng cách giữa hai khung hiện lên liên tiếp, còn `gfxinfo` đo thời gian vẽ một khung. Hai cách đo gần nhau nhưng không giống hệt, nên ghi rõ là "áp dụng ngưỡng của APT cho thời gian khung đo bằng gfxinfo".

**Điều kiện đo:**
- Bản **release** (bản debug của Compose chạy chậm hơn nhiều, Google khuyên không đo hiệu năng trên bản debug).
- Kịch bản tăng tốc, chạy ít nhất 2 phút, sau lệnh `reset`.
- Ghi tên điện thoại và tần số quét màn hình (60/90/120 Hz).

**Lịch sử đo ngày 22/11** (cùng điện thoại, màn ngang 2340×1080):

| Lần | Bản | p50 | p90 | p95 | p99 | Khung ≤ 16 ms | Lỡ hạn (Janky) | > 700 ms |
|---|---|---|---|---|---|---|---|---|
| 1 | debug, bản đầu | 14 ms | 22 ms | 25 ms | 29 ms | ~66 % | 3,00 % | 0 |
| 3 | debug, sửa nhịp nháy | 13 ms | 24 ms | 26 ms | 31 ms | ~65 % | 2,63 % | 0 |
| 4 | release | 13 ms | 17 ms | 18 ms | 21 ms | ~86 % | 2,23 % | 0 |
| 5 | release + tối ưu vẽ lại | 13 ms | 16 ms | 17 ms | 20 ms | ~91 % | 2,36 % | 0 |

Lần 2 bỏ: điện thoại vẫn chạy tiến trình cũ (pid không đổi), số liệu không thuộc bản đã sửa. File gốc từng lần đo: `docs/do-kiem/q6-2026-11-22/`.

**Nguyên nhân và cách sửa đã làm:**
1. Nhịp nháy xi-nhan đọc giá trị hoạt ảnh ở mọi khung → cả màn hình tính lại liên tục. Sửa: đảo trạng thái 333 ms một lần. Đo lại thì p95 gần như không đổi, nên đây **không** phải nguyên nhân chính.
2. Bản debug chậm: chuyển sang release kéo p95 từ 26 ms xuống 18 ms.
3. Mỗi gói 50 ms làm cả màn hình tính lại, kể cả hình xe. Sửa: mỗi khối chỉ nhận đúng giá trị nó dùng; nhãn trên cung chỉ đo kích thước chữ một lần. p95 từ 18 ms xuống 17 ms.

**Kết luận hiện tại (lần đo 5):** khung chậm khoảng 9 % (≤ 50 % ✅), khung đóng băng 0 ✅, p90 = 16 ms (≤ 18,54 ms ✅). Ghi thêm: p95 = 17 ms, lỡ hạn 2,36 %. Số chính thức cho báo cáo: đo lại theo đúng điều kiện ở trên ở giai đoạn A6.

### Q7 — Tương phản [C]

- Chuẩn đúng lĩnh vực là ISO 15008 (hiển thị trong xe), mục 4.3.2 "Minimum contrast ratio". **Có phí, chưa đọc được giá trị.** Nên ghi rõ là đã biết chuẩn này nhưng dùng tài liệu miễn phí thay thế.
- Tài liệu miễn phí thay thế:
  - WCAG 2.1/2.2 SC 1.4.3: chữ thường ≥ 4,5:1 (bản đề xuất đang dùng). SC 1.4.6 (mức AAA): ≥ 7:1.
  - FAA Human Factors Design Standard (HF-STD-001, chương 5 cập nhật) §5.1.6.14: tương phản chữ/nền **phải > 3:1, ưu tiên 7:1**; §5.1.6.15: dưới ánh sáng mạnh không thấp hơn 2:1.
- Yêu cầu với **chữ**: chữ thường ≥ 4,5:1; **chữ quan trọng (tốc độ, số, dải cảnh báo) ≥ 7:1**, cả chế độ ngày và đêm. Cơ sở: mức "ưu tiên" của FAA HFDS và mức AAA của WCAG.
- Yêu cầu với **đèn báo (ký hiệu)**: **≥ 3:1** so với nền (Thắng quyết 10/12/2026). Cơ sở: WCAG 2.1 SC 1.4.11 "Non-text Contrast", áp dụng cho hình vẽ cần thiết để hiểu nội dung.

**Vì sao đổi ngưỡng đèn báo (trước 10/12 ghi 7:1):**
- 7:1 và 4,5:1 là ngưỡng cho *chữ* (SC 1.4.3, 1.4.6). Đèn báo là ký hiệu, WCAG có tiêu chí riêng là SC 1.4.11. Bản cũ áp nhầm.
- **Đánh đổi với Q1:** R121 bắt đúng màu (xanh lá, xanh dương). Ép tới 7:1 thì ban ngày phải tối màu đi (hổ phách thành nâu), ban đêm phải nhạt màu đi (đỏ thành hồng), làm khó nhận ra màu. Với đèn báo, màu mang ý nghĩa nên ưu tiên Q1.
- **Ghi thẳng trong báo cáo:** ngưỡng này sửa *sau* khi đã đo. Theo ngưỡng cũ 7:1, 6 trên 8 trường hợp không đạt.

**Kết quả đo 10/12/2026:** mọi chữ và 8/8 trường hợp đèn báo đều đạt (đèn báo thấp nhất 5,0:1). Chi tiết: `docs/do-kiem/a6-thu-cong.md` mục 2.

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

**Đo trên điện thoại thật (SM-A576B, 10/12/2026):** 1 sp = 0,186 mm chứ không phải 0,159 mm, nên mức tối thiểu 16′ ở 70 cm chỉ cần khoảng **25 sp**. Trong app: tốc độ 64 sp (42,9′, đạt), số P R N D 24 sp (15,9′, thiếu 0,1′), dải cảnh báo **25 sp (16,3′, đạt)**. Trước ngày 10/12 dải dùng 15 sp (9,8′, không đạt), tăng lên theo mức FAA HFDS ở trên.

Đây là ví dụ tốt cho nhãn [S]: không có chuẩn nào ghi "29 sp", nhưng con số suy ra được từ chuẩn và giả thiết ghi rõ.

### Q8 — Vòng lệnh khoá cửa [S]

Vấn đề: 500 ms không có nguồn. ESoP §4.3.4.7 chỉ yêu cầu phản hồi "kịp thời và dễ nhận biết", không cho số.

Sửa thành 2 mốc theo các ngưỡng thời gian phản hồi kinh điển (Miller 1968; Card 1991; Nielsen 1993):
- **Q8a — phản hồi tại chỗ** (ổ khoá chuyển "đang xử lý"): ≤ 100 ms sau khi chạm. Ngưỡng 0,1 s = người dùng thấy tức thời. Việc này app làm cục bộ, không phụ thuộc mạng.
- **Q8b — trạng thái xác nhận từ ECU3:** ≤ 1,0 s. Ngưỡng 1,0 s = người dùng còn giữ được mạch thao tác.
- **Ngưỡng báo "không phản hồi":** đặt bằng Q8b = 1,0 s (thay 500 ms trong bảng cảnh báo mục 6). Nếu đo khứ hồi thực tế p99 thấp hơn nhiều thì vẫn giữ 1,0 s, vì đó là giới hạn trải nghiệm, không phải giới hạn mạng.

**Kết quả đo 10/12/2026** (hotspot Jetson, bus CAN thật; chi tiết `docs/do-kiem/a6-ket-qua-1012.md`):
- **Q8b: đạt.** 82/82 lệnh được ECU3 xác nhận (77 thực hiện, 5 từ chối khi xe chạy), chậm nhất 45 ms. Giữ ngưỡng báo "không phản hồi" 1,0 s như lập luận ở trên.
- **Q8a: đạt theo ước lượng, chưa đo trực tiếp bằng camera.** App tự hiện "Đang xử lý…", không qua bus, nên chỉ tốn phần vẽ: 2 khung × 17 ms = **34 ms** (ngưỡng 100 ms), chưa gồm độ trễ lớp cảm ứng.

### Q9 — Hiệu năng đường truyền gateway ↔ app [C] + [S] + [H]

Thêm ngày 2026-11-14 theo góp ý của thầy: đo sâu phần đường truyền, không chỉ trễ đầu–cuối. Q4 đo bằng camera cho biết **tổng** trễ người lái thấy; Q9 tách riêng **phần mạng** để biết trễ và dao động nằm ở đâu.

Chuẩn làm cơ sở: **ITU-T Y.1541**, mục tiêu hiệu năng cho mạng IP theo lớp chất lượng dịch vụ (QoS). Lớp 0 dành cho ứng dụng thời gian thực, tương tác cao, nhạy với dao động trễ: trễ trung bình (IPTD) ≤ 100 ms, dao động trễ (IPDV) ≤ 50 ms, tỉ lệ mất gói (IPLR) ≤ 10⁻³. IPDV theo Y.1541 = cận trên của phân vị 1 − 10⁻³ của trễ trừ trễ nhỏ nhất. Phạm vi: Y.1541 đặt mục tiêu cho mạng IP giữa hai đầu người dùng; ở đây áp dụng làm tiêu chí thiết kế cho đoạn Wi-Fi gateway → app, không viết "đạt chuẩn Y.1541".

| # | Chỉ số | Ngưỡng | Nhãn | Cách tính |
|---|---|---|---|---|
| Q9a | Tỉ lệ mất gói | ≤ 10⁻³ | [C] Y.1541 lớp 0 | Số `seq` thiếu / số `seq` kỳ vọng, chỉ tính lúc đang kết nối; ≥ 10 000 gói |
| Q9b | Dao động trễ gateway → app | Phân vị 99,9 % của (trễ − trễ nhỏ nhất) ≤ 50 ms | [C] Y.1541 lớp 0 | Trễ thô = giờ nhận ở app − `t_gw_ms`. Lệch đồng hồ cố định giữa hai máy tự triệt tiêu khi trừ trễ nhỏ nhất; trôi đồng hồ bù bằng đường thẳng qua trễ nhỏ nhất của từng cửa sổ 10 s. Không cần đồng bộ đồng hồ |
| Q9c | Trễ một chiều gateway → app | Trung bình ≤ 100 ms | [C] Y.1541 lớp 0 | Như Q9b nhưng trừ thêm lệch đồng hồ đo được (qua `adb`, hoặc cả hai máy đồng bộ NTP); ghi kèm sai số đồng bộ |
| Q9d | Trễ khứ hồi lệnh khoá: app → gateway → ECU3 → app | p95 ≤ 1,0 s | [S] từ Q8b | Từ lúc bấm tới lúc nhận echo khớp, cùng đồng hồ điện thoại; ≥ 50 lệnh. Log gateway tách riêng đoạn gateway → CAN → ECU3 → gateway |
| Q9e | Khoảng cách giữa hai gói; băng thông; thời gian kết nối lại | Ghi số đo, không đặt ngưỡng | [H] | p50 / p99 / p99,9 / max khoảng cách gói (dùng để chốt ngưỡng mất kết nối 500 ms, mục Q5); kB/s; thời gian từ lúc báo mất tới lúc có lại |

Bảng phân rã trễ cần có trong báo cáo (ghép Q4 với Q9):

| Đoạn | Đo bằng |
|---|---|
| CAN → gateway (chờ chu kỳ + xử lý) | Thiết kế: 0 với cảnh báo, ≤ 50 ms với giá trị chu kỳ; log gateway |
| Gateway → app qua Wi-Fi | Q9b, Q9c |
| App → màn hình (xử lý + vẽ) | Ước lượng 34 ms (2 khung × p95 của Q6) |
| Lệnh: gateway → CAN → ECU3 → gateway | Log gateway (dòng CMD, ECHO) |

Điều kiện đo: gần và xa Jetson (cùng phòng, cách tường), có và không có nhiễu Wi-Fi, 1 và 2 điện thoại cùng nối; so sánh gateway giả trên laptop với gateway trên Jetson. Kết quả trên laptop Windows chỉ là tham khảo, vì đồng hồ hẹn giờ của Windows làm khoảng cách gửi dao động 0–68 ms.

Công cụ: app ghi log thô ra CSV (`PerfLog.kt`), gateway ghi log khi chạy với `--perf-log`, `simulator/analyze_perf.py` tính các chỉ số và kết luận đạt / không đạt.

**Kết quả đo 10/12/2026** — hotspot Jetson 2,4 GHz, 872 s, 17 646 gói, 82 lệnh; gateway trên Jetson, bus CAN thật, app bản release. Chi tiết và dữ liệu: `docs/do-kiem/a6-ket-qua-1012.md`.

| # | Ngưỡng | Đo được | Kết luận |
|---|---|---|---|
| Q9a | ≤ 10⁻³ | 0 (0/17 646) | Đạt |
| Q9b | ≤ 50 ms | **117,7 ms** (bỏ 10 s đầu lúc mới nối: 62,4 ms) | **Không đạt** |
| Q9c | ≤ 100 ms | 3,9 ms (± 4,2 ms) | Đạt |
| Q9d | p95 ≤ 1,0 s | 25,0 ms | Đạt |
| Q9e | ghi số | Khoảng cách gói p99,9 = 115,4 ms, max 207 ms; 10,3 kB/s; nối lại 6,1 s khi hotspot tắt | — |

- Q9b không đạt vì 0,41 % số gói trễ hơn 50 ms (cho phép 0,1 %). Gateway gửi đều (lớn nhất 56 ms), nên trễ sinh ra ở Wi-Fi hoặc điện thoại. **Giữ nguyên ngưỡng.** Ảnh hưởng thực tế nhỏ: 99 % gói dao động dưới 30 ms, app không báo mất dữ liệu nhầm.
- Ngưỡng mất kết nối: công thức cho 150 ms, nhưng có 6 khoảng trống dài hơn 150 ms trong 872 s, nên **giữ 500 ms**.
- Phân rã trễ p95: CAN → gateway 0,9 ms (cảnh báo) / 48,6 ms (chu kỳ); gateway → app 11,0 ms; vòng gateway → ECU3 → gateway 13,3 ms.
- Không đo đối chứng Wi-Fi nhà. Chưa đo các điều kiện xa / gần, nhiễu, 2 điện thoại.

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
| ITU-T Y.1541 Table 1 (Q9) | Mới đọc qua RFC 5976 và tài liệu TL 9000 trích lại | Tải bản Y.1541 hiện hành từ ITU (miễn phí), trích Table 1 và ghi chú 3 về IPDV |

## 5. Điều chỉnh so với đề xuất khi kiểm thử (A6, Thắng quyết 10/12/2026)

| Mục | Đề xuất ghi | Thực hiện | Lý do |
|---|---|---|---|
| Q3, T8 (tuỳ chọn) | 5 người xem màn hình 2 giây rồi nói lại | **Không thực hiện.** Thay bằng phân tích thiết kế | NHTSA 2013 cần ≥ 24 người thử; 5 người không đủ để kết luận |
| Q4, T3 | Đo 1000 mẫu; với Jetson thì đo khứ hồi | Đo thật phần bus → app (263 mẫu cảnh báo, 18 525 mẫu chu kỳ), **ước lượng** phần vẽ | Không làm buổi quay camera |
| Q8a | Một mốc 500 ms từ lúc bấm (đề xuất chưa tách Q8a, Q8b) | Q8b đo thật; Q8a **ước lượng** | Như trên |
| Q5, T4 | 20 lần mỗi loại | **Đối chiếu** log và kết quả ĐAKS (E6, E7), kiểm A3 | Số liệu sẵn có đủ xa ngưỡng |
| T10 | Đo giờ buzzer/LED và app; ngắt Wi-Fi rồi thử lại | **Đối chiếu** ĐAKS (E2, E9, V-06, V-09). Phép thử ngắt Wi-Fi **chưa làm** | Không làm buổi đo riêng |
| Q7, đèn báo | 4,5:1 cho mọi chữ số, vạch | Chữ 4,5:1 và 7:1; đèn báo 3:1 | WCAG 1.4.11; xem mục Q7 |

Kết quả từng mục: `docs/do-kiem/a6-thu-cong.md`.

## 6. Nguồn

1. UN Regulation No. 121 — Table 1, §5.1.2, §5.3.5, §5.4.1–5.4.3, §5.5.1. https://www.mlit.go.jp/jidosha/un/UN_R121.pdf
2. UN Regulation No. 6 (OJ L 213, 18.7.2014) — §6.4 tần số 1,5 ± 0,5 Hz; §6.2.2 dẫn sang R48 §6.5.8. https://eur-lex.europa.eu/eli/reg/2014/6/oj/eng
3. NHTSA, Visual-Manual Driver Distraction Guidelines — sửa đổi trên Federal Register 2014 (§VI.E.14, 21/24 người, ≤ 15 % lần liếc > 2,0 s, trung bình ≤ 2,0 s). https://www.govinfo.gov/content/pkg/FR-2014-09-16/pdf/2014-22028.pdf
4. Báo cáo NHTSA (TEORT ≤ 12,0 s; occlusion TSOT ≤ 9 s; 21/24 người). https://nhtsa.gov/node/7146
5. NHTSA DOT HS 811 781 (2013) — nguồn gốc quy tắc 2 s / 12 s và quy đổi 1,5 s che mắt ↔ 2,0 s rời mắt. https://www.nhtsa.gov/sites/nhtsa.gov/files/811781.pdf
6. European Statement of Principles on HMI, Commission Recommendation 2008/653/EC — §4.3.3.1, §4.3.3.4, §4.3.4.7, §4.3.5.4. https://lexaris.de/book/version/documentflat/head/2035825
7. Nielsen, J. (1993), Response Times: The 3 Important Limits (dẫn Miller 1968; Card, Robertson & Mackinlay 1991). https://nngroup.com/articles/response-times-3-important-limits
8. Android Developers — Slow rendering / Jank (16 ms, 700 ms). https://developer.android.com/topic/performance/vitals/jank
9. FAA Human Factors Design Standard, chương 5 cập nhật — §5.1.6.14–15 (tương phản), §5.1.8.10–11 (chiều cao ký tự). https://rosap.ntl.bts.gov/view/dot/71695/dot_71695_DS1.pdf
10. W3C — Understanding SC 1.4.3 Contrast (Minimum). https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html ; SC 1.4.11 Non-text Contrast. https://www.w3.org/TR/WCAG21/#non-text-contrast
11. ISO/TS 16951:2004 — bản xem trước (phạm vi, hai phương pháp ưu tiên). https://webstore.ansi.org/preview-pages/ISO/preview_ISO+TS+16951-2004.pdf
12. ISO 15008:2017 — bản xem trước (mục lục: 4.3.2 Minimum contrast ratio, 4.5.2 Height). https://webstore.ansi.org/preview-pages/BSI/preview_30299926.pdf
13. Hyundai Tucson 2025 Owner's Manual — tự khoá > 15 km/h. https://ownersmanual.hyundai.com/full_webhelp/NX4/2025/en_GN/id7e44e44865f.html
14. Renault Kadjar phase 2 — cảnh báo cửa mở ở khoảng 20 km/h. https://www.user-manual.renault.com/lv/node/18416
15. RFC 5976, Y.1541-QOSM — nhắc lại các lớp QoS của ITU-T Y.1541 (lớp 0: trễ trung bình ≤ 100 ms, dao động trễ ≤ 50 ms, mất gói ≤ 10⁻³). https://datatracker.ietf.org/doc/rfc5976
16. TL 9000, IP Packet Performance Measurements — bảng mục tiêu Y.1541, định nghĩa IPDV là cận trên phân vị 1 − 10⁻³ của trễ trừ trễ nhỏ nhất. https://www.tl9000.org/japanhub/Appendix/IP_Packet_Performance_Measurements.pdf
17. ITU-T Y.1541 (bản gốc, chưa đối chiếu trực tiếp). https://www.itu.int/rec/T-REC-Y.1541
18. Perfetto — Android Jank detection with FrameTimeline (khung giật = không hiện đúng thời điểm hẹn; AppDeadlineMissed). https://perfetto.dev/docs/data-sources/frametimeline
19. Android Developers — UI jank detection. https://developer.android.com/studio/profile/jank-detection
20. Firebase Performance Monitoring — Screen rendering performance data (vẽ chậm: > 50 % khung quá 16 ms; đóng băng: > 0,1 % khung quá 700 ms; tính ở 60 Hz). https://firebase.google.com/docs/perf-mon/screen-traces
21. Android Developers — Slow rendering (khung chậm > 16 ms, đóng băng > 700 ms, không khung nào quá 700 ms). https://developer.android.com/google/play/vitals/render
22. Google Play Console Help — Android Performance Tuner (ngưỡng khung chậm 60 fps = 18,54 ms; vấn đề khi ≥ 10 % khung chậm, tức p90 > ngưỡng). https://support.google.com/googleplay/android-developer/answer/9886355

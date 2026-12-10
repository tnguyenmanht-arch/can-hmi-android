# A6 — tổng kết kiểm thử: Q1–Q9 và T1–T10

Lập ngày 10/12/2026. Số đo Q8b, Q9 và M-03: `a6-ket-qua-1012.md`. Các điểm khác với đề xuất: `dacn-co-so-thong-so.md` mục 5.

| Mục | Kết quả | Cơ sở |
|---|---|---|
| **Q1** màu, ký hiệu | **Đạt** | Đối chiếu R121, sau khi sửa đèn cốt, đèn pha (mục 1) |
| **Q2** nhịp nháy | **Đạt**: 89,4 lần/phút | Đo từ video màn hình (mục 3) |
| **Q3** đọc trong một lần liếc | **Không thực hiện** với người thử | Thay bằng phân tích thiết kế (mục 4). Chỉ còn chữ số P R N D sát dưới mức khuyến nghị |
| **Q4** trễ tới màn hình | **Đạt theo ước lượng**: 46 ms và 86 ms | Chưa đo trực tiếp bằng camera (mục 5) |
| **Q5** hiện "không có dữ liệu" | **Đạt theo đối chiếu** | Log và kết quả ĐAKS (mục 6.1) |
| **Q6** độ mượt | **Đạt** | Đo 22/11 |
| **Q7** tương phản | **Đạt** | Đo trên ảnh chụp màn hình (mục 2) |
| **Q8** khoá cửa | Q8b **đạt** (đo); Q8a **đạt theo ước lượng** | 82 lệnh; mục 5 |
| **Q9** đường truyền | Q9a, c, d **đạt**; **Q9b không đạt** (117,7 ms) | Đo 10/12 |

**T1–T10:** đạt 7 (một mục theo ước lượng, hai mục theo đối chiếu) · một phần 2 · không thực hiện 1 (mục 7).

---

## 1. Q1 — màu và ký hiệu đèn báo

Đối chiếu code (`DashTheme.kt`, `DashWidgets.kt`, `HmiScreen.kt`) với **UNECE R121, loạt sửa đổi 01**, bản đăng trên Công báo EU [2016/18], trang L 5/15–L 5/19 ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/18/oj)). Các sửa đổi sau bản này chưa đối chiếu.

| Đèn | Mục R121 | Màu app (đêm / ngày) | Màu R121 | Ký hiệu app so với R121 | Khớp? |
|---|---|---|---|---|---|
| Xi-nhan trái, phải | 5 | Xanh lá `#3DDC84` / `#127A3C` | Xanh lá | Mũi tên đặc, hai bên tách rời. R121 cho tô đặc (chú thích 1) và cho tách (chú thích 3) | **Khớp** |
| Đèn cốt | 2 | Xanh lá (như trên) | Xanh lá | Thân đèn chữ D + 5 tia chếch xuống. R121 vẽ 5 tia, cho dùng 4 (chú thích 13) | **Khớp** (trước khi sửa: 3 tia) |
| Đèn pha | 3 | Xanh dương `#4DA3FF` / `#1D63BF` | Xanh dương | Thân đèn chữ D + 5 tia ngang. R121: như trên | **Khớp** (trước khi sửa: 3 tia) |
| Pin yếu | Không có | Hổ phách `#FFB020` / `#9E5200` | Tự chọn (§5.4.2) | Hình pin có dấu − và +, một cực bên cạnh. Gần nhất là mục 12 (hai cực ở trên, đỏ, "lỗi sạc") và mục 9 (mức nhiên liệu, vàng) | Không bắt buộc. **Ban ngày ngả nâu**, khó nhận ra là vàng |
| Cửa mở | Không có | Đỏ `#FF7A7C` / `#C62828` | Tự chọn (§5.4.2) | Hình xe nhìn từ trên, một cửa mở | Không bắt buộc |
| READY | Không có | Xanh lá | Tự chọn (§5.4.2) | Chữ trong khung | Không bắt buộc. Khi tắt vẫn còn chữ mờ, trong khi §5.3.5 muốn đèn báo tắt hẳn |
| Số P R N D | 34 | Trắng / đen | Không quy định | Đúng bốn chữ P R N D | **Khớp** |
| Đồng hồ tốc độ | 27 | — | Không quy định | Có chữ "km/h" | **Khớp** |

Các yêu cầu khác:
- §5.3.5, đèn báo chỉ sáng khi có tình trạng: xi-nhan, cốt, pha, cửa, pin đều biến mất khi tắt. **Khớp.**
- §5.5.1.3, đèn pha và xi-nhan không chung một chỗ: hai vị trí riêng. **Khớp.**
- Chưa đối chiếu ISO 2575 (có phí), là nguồn của ý nghĩa màu và tỉ lệ ký hiệu.

**Kết luận Q1: đạt.** Lần kiểm đầu ngày 10/12, đèn cốt và đèn pha chỉ có 3 tia. Đã sửa ở nhánh `fix/ui-r121` (`BeamSymbol.kt`, 5 unit test) và kiểm lại trên điện thoại lúc 12:32–12:33, cả ngày và đêm. Từ trên xuống: đèn cốt đêm, đèn cốt ngày, đèn pha đêm, đèn pha ngày.

![Đèn cốt và đèn pha sau khi sửa](a6-q1/den-cot-pha-sau-sua.png)

Ngoài R121, hai chỗ nên xem lại:
- Chấm "Gateway" khi mất kết nối màu **đỏ**, còn dải cảnh báo cho cùng sự kiện màu **vàng** (quyết định A5).
- Màu hổ phách ban ngày `#9E5200` đậm để đủ tương phản nên ngả nâu.

---

## 2. Q7 — tương phản

**Cách đo:** chụp màn hình thật (SM-A576B, 12:18–12:19) ở chế độ đêm và ngày, rồi tính theo công thức WCAG bằng `simulator/q7_contrast.py`. Với mỗi chữ, lấy màu ở lõi nét và **điểm nền xấu nhất quanh chữ**: ban đêm là chỗ nền sáng nhất, ban ngày là chỗ nền tối nhất. Bảng đầy đủ và ảnh ở `docs/do-kiem/a6-q7/`.

### 2.1. Chữ quan trọng (≥ 7:1)

| Chữ | Đêm | Ngày | Kết luận |
|---|---|---|---|
| Tốc độ | 13,2:1 | 17,4:1 | **Đạt** |
| Số đang vào (D) | 12,6:1 | 17,6:1 | **Đạt** |
| Chữ trên dải cảnh báo đỏ | 11,7:1 | 11,6:1 | **Đạt** |
| Chữ trên dải cảnh báo vàng | 10,9:1 | 11,9:1 | **Đạt** |

Hai dòng dải cảnh báo đo lại lúc 12:59–13:00 trên cảnh báo thật, sau khi tăng chữ lên 25 sp (mục 4). Trước đó chúng được tính từ màu trong code, và số tính khớp số đo (lệch tối đa 0,2). Số đếm "1/2", "+2" trên dải vẫn là số tính (mục 2.2).

### 2.2. Chữ thường (≥ 4,5:1)

| | Đêm | Ngày | Kết luận |
|---|---|---|---|
| Thấp nhất trong mọi chữ thường | 4,9:1 (số đếm "1/2" trên dải vàng) | 4,9:1 (READY; số đếm "+2" trên dải đỏ) | **Đạt** |
| Ba số không vào (P, R, N) | 2,5:1 | 2,5:1 | Không xét: cố ý làm mờ để nổi số đang vào |

### 2.3. Đèn báo (≥ 3:1)

Ngưỡng theo WCAG 2.1 SC 1.4.11 cho ký hiệu (Thắng quyết 10/12; lý do và đánh đổi với Q1 ở `dacn-co-so-thong-so.md` mục Q7).

| Đèn | Đêm | Ngày | Kết luận |
|---|---|---|---|
| Xi-nhan, đèn cốt (xanh lá) | 8,5:1 | 5,0:1 | **Đạt** |
| Đèn pha (xanh dương) | 5,8:1 | 5,4:1 | **Đạt** |
| Pin yếu (hổ phách) | 8,3:1 | 5,3:1 | **Đạt** |
| Cửa mở (đỏ) | 6,0:1 | 5,2:1 | **Đạt** |

**8/8 đạt.** Ngưỡng này được sửa sau khi đo: theo mức 7:1 ghi trước đó thì 6/8 không đạt. READY là chữ nên tính ở mục 2.2.

### 2.4. Lỗi giao diện thấy trên ảnh

- **Ban ngày, đồng hồ và biểu tượng hệ thống màu trắng trên nền sáng**, gần như không thấy. **Đã sửa** (`fix/ui-r121`), kiểm trên máy: chữ tối, 7,9:1.
- **Pin 100 % có thể đè lên nhãn 25 và 75** của cung pin: với "77 %" hai bên chỉ còn cách khoảng 11 điểm ảnh. **Đã sửa** (`fix/ui-r121`): dấu % thu nhỏ còn 20 sp. **Kiểm bằng tính bề rộng chữ, chưa thấy trên máy thật**: "100%" cách mỗi nhãn khoảng 20 điểm ảnh. Không tạo được pin 100 % thật, vì ECU1 bắt đầu ở SOC 80 % và mô hình không sạc.

---

## 3. Q2 — nhịp nháy xi-nhan (90 ± 30 lần/phút, UN ECE R48)

**Kết quả: đạt.** Đo ngày 10/12 từ hai video quay màn hình điện thoại (`adb screenrecord`, 25 s mỗi bên, xi-nhan gạt suốt).

| | Trái | Phải | Ngưỡng |
|---|---|---|---|
| Số lần sáng | 37 | 37 | — |
| **Nhịp nháy** | **89,4 lần/phút** (1,49 Hz) | **89,4 lần/phút** (1,49 Hz) | 60–120 |
| Nhịp tính riêng từng chu kỳ | 87,0–92,4 | 86,8–92,8 | 60–120 |
| Thời gian sáng mỗi nhịp, trung bình (min–max) | 336 ms (316–355) | 336 ms (316–357) | — |
| Thời gian tắt mỗi nhịp, trung bình (min–max) | 335 ms (315–353) | 336 ms (314–354) | — |

- Trung bình khoảng 336 ms, hơn 333 ms trong code vì màn hình 60 Hz chỉ đổi được mỗi 16,7 ms. Các nhịp dao động khoảng ± 20 ms cũng do vậy.
- Mũi tên trên hàng đèn báo và đèn trên hình xe **đổi trong cùng một khung** ở mọi nhịp.
- Không có trong video: tắt cần gạt thì đèn có tắt ngay không.

**Cách đo:** `simulator/q2_blink.py` lấy độ sáng trung bình quanh mũi tên ở từng khung, tìm lúc đổi tắt ↔ sáng. `screenrecord` chỉ ghi khung khi màn hình đổi nên khung không đều; vì vậy dùng **thời điểm thật** ghi kèm từng khung. Nhịp = 60 × (N − 1) ÷ (lần sáng cuối − lần sáng đầu). Khoảng trước lần đổi đầu tiên không tính. Video và độ sáng từng khung: `docs/do-kiem/a6-q2/`.

---

## 4. Q3 — đọc trong một lần liếc

**Không thực hiện: NHTSA 2013 cần ≥ 24 người thử** (đạt khi ≥ 21/24 người), đồ án không có đủ người (Thắng quyết 10/12). Trong đề xuất, T8 là mục tuỳ chọn. Thay bằng phân tích thiết kế dưới đây. Phân tích **không chứng minh** được người lái đọc kịp, nên không kết luận Q3 đạt hay không đạt.

| Yếu tố | Thiết kế của app | Nhận xét |
|---|---|---|
| Số thông tin | 3 thông tin chính: tốc độ, số, cảnh báo. Còn lại (pin, điện áp, vòng quay, khoá, hình xe) là phụ, chữ nhỏ hoặc mờ hơn | Tốt |
| Vùng bố cục | 6 vùng cố định: đèn báo, tốc độ, hình xe + khoá, số, pin, dải cảnh báo. Một trang, không cuộn | Tốt: mỗi thông tin luôn ở một chỗ |
| Tương phản (Q7) | Tốc độ 13,2:1, số 12,6:1, dải cảnh báo ≥ 10,9:1 | Đạt (cần ≥ 7:1) |
| Dải cảnh báo | Mỗi lúc **một** nội dung. Vàng luân phiên 3 s, dài hơn một lần liếc 2 s. Đỏ hiện ngay, không luân phiên | Tốt |
| Thao tác | Khoá cửa: một lần bấm, một nút | Tốt |
| Cỡ chữ | Tốc độ và dải cảnh báo đủ lớn; số P R N D thiếu 0,1′ | Đạt 2/3, xem dưới |

**Cỡ chữ** so với FAA HFDS (thông tin quan trọng ≥ 16′, nên 22–24′). Chiều cao chữ hoa đo trên ảnh chụp ở mục 2, đổi ra mm theo 383 điểm ảnh/inch của SM-A576B:

| Chữ | Cỡ | Cao | Góc nhìn ở 70 cm | Đạt ≥ 16′? | Đạt khi mắt cách tối đa |
|---|---|---|---|---|---|
| Tốc độ | 64 sp | 8,7 mm | 42,9′ | **Đạt** | 188 cm |
| Số P R N D | 24 sp | 3,2 mm | 15,9′ | Thiếu 0,1′ | 70 cm |
| Dải cảnh báo | 25 sp | 3,3 mm | 16,3′ | **Đạt** (trước khi sửa: 15 sp, 9,8′) | 71 cm |

**Dải cảnh báo đã sửa ngày 10/12** (`fix/ui-r121`, `0172a75`): chữ 15 → 25 sp, và rút ngắn hai câu quá dài. Kiểm trên điện thoại, cả đêm và ngày:

| Câu | Chiếm bề ngang dải | Vừa một dòng? |
|---|---|---|
| "Cửa trước trái đang mở" (đỏ) | 37 % | **Có** |
| "Mất kết nối gateway — không có dữ liệu" (vàng) | 61 % | **Có** |

Dấu tiếng Việt không bị cắt. Các câu khác chưa thấy trên máy; unit test giữ mọi câu không quá 48 ký tự. Từ trên xuống: đỏ đêm, đỏ ngày, vàng đêm, vàng ngày.

![Dải cảnh báo chữ 25 sp](a6-dai-canh-bao/dai-25sp.png)

---

## 5. Q4 và Q8a — ước lượng cận trên

**Ước lượng, chưa đo trực tiếp bằng camera** (Thắng quyết 10/12: không làm buổi camera).

**Công thức:** trễ tới màn hình = trễ bus → app (p95, lượt A ngày 10/12) + 2 khung hình. Một khung lấy p95 của Q6 là 17 ms, nên 2 khung = 34 ms.

| Yêu cầu | Bus → app (đo) | Vẽ (2 khung) | Tổng | Ngưỡng | Kết luận |
|---|---|---|---|---|---|
| Q4a cảnh báo, đèn báo | 11,8 ms | 34 ms | **45,8 ms** | 100 ms | **Đạt theo ước lượng** |
| Q4b giá trị chu kỳ | 51,5 ms | 34 ms | **85,5 ms** | 150 ms | **Đạt theo ước lượng** |
| Q8a phản hồi tại chỗ khi bấm khoá | 0 (app tự đổi, không qua bus) | 34 ms | **34 ms** | 100 ms | **Đạt theo ước lượng** |

**Kết luận có chắc không:** phần vẽ phải trên **5 khung** (khoảng 88 ms) thì Q4 mới vượt ngưỡng, trong khi ngân sách trễ ở `dacn-co-so-thong-so.md` dự tính 1–3 khung.

Hạn chế:
- Chưa gồm độ trễ của tấm màn hình và của lớp cảm ứng.
- Cộng hai số p95 không cho đúng p95 của tổng; số bus → app có sai số ± 4,2 ms.
- p95 của Q6 đo ngày 22/11, khi máy còn Android 16.
- Q4b tính cho **con số**. Cung đồng hồ chạy mượt thêm 100 ms theo thiết kế.

---

## 6. T4 và T10 — đối chiếu

Không làm buổi đo riêng (Thắng quyết 10/12). "ĐAKS" là `docs/ket-qua-kiem-thu.md` của repo `can-ecu-network` (`907295f`).

### 6.1. T4 — phát hiện mất dữ liệu (Q5)

| Trường hợp | Số đo | Ước lượng tới màn hình | Ngưỡng Q5 | Nguồn |
|---|---|---|---|---|
| Mất ECU2 (timeout 100 ms) | Gateway báo `null` sau khung hợp lệ cuối 101–106 ms, **4 lần** | 106 + 11 (Wi-Fi) + 34 (vẽ) = **151 ms** | 250 ms | ĐAKS **E7**, log `20261209_b4*`; tính lại 10/12 |
| Mất gateway hoặc Wi-Fi (500 ms) | App báo mất sau gói cuối 502–546 ms, **5 lần** | 546 + 34 = **580 ms** | 650 ms | Log app 10/12 (`a6-1012/app.csv.gz`, dòng `LINK_DOWN`) |
| Mất ECU3 (500 ms) | Không đo phía app. ECU1 tự phát hiện sau 500,1–508,8 ms, 20/20 lần | — | 650 ms | ĐAKS **E6** |
| ECU1 báo lại `PedalLost` | 100,7–110,013 ms, 20 lần (1 lần vượt 13 µs) | — | — | ĐAKS **E6** |
| Khung sai, giá trị SNA | 18/18 pha đúng, chạy 2 lượt; app không treo | — | — | ĐAKS **E7** |
| Mất một ECU thì chỉ ô của ECU đó "—"; tắt gateway thì mọi ô "—" sau khoảng 0,5 s; tự nối lại | Đúng, nhìn bằng mắt (giả lập) | — | — | Kiểm **A3**, 13/11 |

**Kết luận T4: đạt theo đối chiếu.** Chưa đủ 20 lần mỗi loại như đề xuất. Thời gian mất ECU3 và ECU1 chưa có số đo phía app, nhưng dùng chung cơ chế với ECU2.

### 6.2. T10 — so sánh ba tầng cảnh báo

| Tầng | Kết quả | Nguồn |
|---|---|---|
| **1. ECU3 hành động** | Tự khoá khi qua 15 km/h (15,03 và 15,05 km/h); từ chối mở khi xe chạy nhanh: 4/4 lệnh, và 5 lệnh ngày 10/12 | ĐAKS **E9**; `a6-ket-qua-1012.md` mục 5 |
| **2. ECU1 cảnh báo tại chỗ** | Mở cửa ở 21,9 km/h: mức Warning có trên bus sau **58 ms** (cần ≤ 200 ms). Buzzer bíp, Thắng nghe. LED PE2 chưa lắp, kiểm bằng bit `ledWarn` | ĐAKS **E2**, **V-06** |
| **3. App hiển thị lại** | Cùng lần đó, gateway gửi đi sau khoảng 1 ms. Ước lượng tới màn hình **khoảng 104 ms** kể từ lúc cửa mở (58 + 45,8) | Log **E2** `20261209_b5*`; mục 5 |

Tầng 1 và 2 không cần app:

| Bằng chứng | Nguồn |
|---|---|
| Wi-Fi tắt 11:53:03 (10/12), app mất kết nối khoảng 6 s: cả 6 loại khung trên bus vẫn đúng chu kỳ (`VehSpeed` cách nhau tối đa 20,3 ms) | Candump lượt A 10/12 |
| Gateway chỉ gửi được lệnh khoá: 42/42 khung là `0x500`; 8/8 lệnh lạ bị chặn | ĐAKS **E9** (G-05) |
| Mất ECU3: `DoorWarnLevel` = Unknown, buzzer im; app không hiện đỏ | ĐAKS **V-09** (08/12); thiết kế F6 |

**Kết luận T10: một phần.** Còn thiếu phép thử chính trong đề xuất: **ngắt Wi-Fi rồi mở cửa, buzzer vẫn kêu**. Bằng chứng trên chỉ cho thấy bus vẫn chạy; lúc đó không mở cửa. Cách thử: `a6-video-demo.md` mục 3, quay luôn trong video demo.

---

## 7. T1–T10 (đề xuất ĐACN mục 8)

| # | Kiểm gì | Tình trạng | Đã có | Còn thiếu |
|---|---|---|---|---|
| T1 | Mỗi tín hiệu hiển thị đúng | **Đạt theo đối chiếu** | 20/20 tín hiệu có ô hiển thị đều đúng; bảng ở mục 8 | Cửa FR, RL, RR và pin yếu mới thử ở giả lập và unit test. `IgnitionOn` (F11) chưa có ô hiển thị |
| T2 | Quy tắc xếp ưu tiên cảnh báo | **Đạt** | `WarningsTest` 16 unit test; cả bộ 69/69 (09/12) | — |
| T3 | Độ trễ hiển thị (Q4) | **Đạt theo ước lượng** | 45,8 ms (cảnh báo), 85,5 ms (chu kỳ); mục 5 | — (không đo bằng camera) |
| T4 | Phát hiện mất dữ liệu (Q5) | **Đạt theo đối chiếu** | Mất ECU2 khoảng 151 ms, mất gateway khoảng 580 ms; mục 6.1 | — (chưa đủ 20 lần mỗi loại) |
| T5 | Độ mượt (Q6) | **Đạt** | Bản release 22/11: khung chậm ~9 %, p90 16 ms, 0 khung > 700 ms | Nên đo lại một lần: lúc đó máy còn Android 16, và `dacn-co-so-thong-so.md` hẹn chốt số ở A6 |
| T6 | Màu, ký hiệu, nháy, tương phản | **Đạt** | Q1, Q7, Q2 (mục 1, 2, 3) | — |
| T7 | Chạy với mạng ECU thật | **Một phần** | Chạy thật từ 08/12; T3, T4, T9 dùng số liệu bus thật | **Video demo** (Thắng quay sau, kịch bản ở `a6-video-demo.md`) |
| T8 | Đọc trong một lần liếc (Q3) | **Không thực hiện** | Phân tích thiết kế (mục 4) | — (tuỳ chọn trong đề xuất) |
| T9 | Vòng lệnh khoá cửa (Q8) | **Đạt** | 10/12: 82 lệnh (cần 50), chậm nhất 45 ms, 5 lần từ chối đúng. Tự khoá ở 15,03 km/h (ĐAKS E9). ECU3 im lặng: unit test và kịch bản `ecu3_im_lang`. Q8a: ước lượng, mục 5 | — |
| T10 | So sánh ba tầng cảnh báo | **Một phần** | Đối chiếu ĐAKS E2, E9, V-06, V-09; mục 6.2 | Ngắt Wi-Fi rồi mở cửa, buzzer vẫn kêu (quay cùng video demo) |

**Còn lại của A6:** video demo kèm phép thử ngắt Wi-Fi của T10.

---

## 8. T1 — so từng tín hiệu từ bus tới màn hình

**Kết luận: đạt theo đối chiếu.** Gateway gửi 25 tín hiệu. 20 tín hiệu có ô hiển thị và đều hiện đúng; 5 tín hiệu không có ô hiển thị (mục 8.3).

Không đo thêm, chỉ ghép ba nguồn có sẵn, mỗi nguồn phủ một chặng:

| Chặng | Nguồn | Kết quả |
|---|---|---|
| Bus → gateway | **G-01**, ĐAKS E2 buổi 5 (09/12): so giá trị trong gói với candump | 9 094 gói × 25 tín hiệu, **0 lệch** |
| Gateway → app | **Lượt A** (10/12): `gw.csv` và `app.csv` | 17 646 gói, **0 gói mất**; cả 17 646 gói cùng `seq` và cùng số byte ở hai đầu |
| App → ô hiển thị | `DashMapperTest` (13), `WarningsTest` (18), `LockControllerTest` (12); ảnh và video màn hình | Xanh hết (77/77) |

### 8.1. Bảng tín hiệu

- **Gateway:** các giá trị có trong log buổi 5, đã so với bus.
- **App nhận:** số lần tín hiệu đổi trên bus trong lượt A; lần nào app cũng nhận được gói sau đó. "0" nghĩa là lượt A không đổi.
- **Ảnh 12:59:** chụp màn hình trên xe thật lúc 12:59 ngày 10/12 (5 km/h, 407 vòng/phút, số D, đèn pha, cửa trước trái mở).

| F | Tín hiệu | Nguồn bus | Gateway | App nhận | Ô hiển thị | Bằng chứng hiển thị | Kết luận |
|---|---|---|---|---|---|---|---|
| F1 | `VehicleSpeed` | 0x100, ECU1 | 0–129,84 | 8 805 | Cung tốc độ + số làm tròn | `toc_do_lam_tron_thanh_so_nguyen`; ảnh 12:59 | Đúng |
| F2 | `MotorRpm` | 0x100, ECU1 | −1 600…10 387 | 8 662 | Số "vòng/phút" (trị tuyệt đối) | `vong_quay_khi_lui_lay_tri_tuyet_doi`; ảnh 12:59 | Đúng |
| F3 | `GearActual` | 0x100, ECU1 | P, R, N, D | 1 | Chữ P R N D sáng lên | `so_khong_hop_le_thi_khong_hien`; ảnh 12:59 | Đúng |
| F4 | `Soc_pct` | 0x400, ECU1 | 66,5–70,5 | 3 | Cung pin + số % | `pin_va_dien_ap_dinh_dang_kieu_viet`; ảnh Q7 (77 %) | Đúng |
| F4 | `BattVoltage` | 0x400, ECU1 | 383,3–385,2 | 7 | Số vôn dưới % pin | Như trên; ảnh Q7 (388,3 V) | Đúng |
| F4 | `LowBattWarn` | 0x400, ECU1 | chỉ 0 | 0 | Đèn pin yếu + dải vàng | Dải: `pin_yeu_kem_phan_tram_va_moi_ecu_timeout_mot_canh_bao`. Đèn: giả lập 22/11 | Đúng, **chưa thấy bằng 1 trên xe thật** |
| F5, F9 | `TurnLeft`, `TurnRight` | 0x300, ECU3 | 0, 1 | 30 + 30 | Mũi tên + đèn xe, nháy 1,5 Hz | Video Q2, cả hai bên | Đúng |
| F5, F9 | `Headlight` | 0x300, ECU3 | Off, LowBeam, HighBeam | 40 | Đèn cốt / đèn pha + chùm sáng xe | `den_pha_cot_theo_headlight`; ảnh Q1 | Đúng |
| F6 | `DoorWarnLevel` | 0x110, ECU1 | Off, Reminder, Warning | 0 | Dải đỏ khi bằng `Warning` | `warning_tu_ecu1_thanh_canh_bao_do_kem_ten_cua`, `reminder_unknown_sna_null_khong_hien_do`; ảnh dải đỏ (mục 4) | Đúng |
| F6, F9 | `DoorFL` | 0x300, ECU3 | 0, 1 | 0 | Cửa mở trên hình xe + đèn cửa | `cua_mo_dong_va_khong_ro`; ảnh 12:59 | Đúng |
| F6, F9 | `DoorFR`, `DoorRL`, `DoorRR` | 0x300, ECU3 | chỉ 0 | 0 | Như trên | `cua_mo_dong_va_khong_ro`, `mo_ca_4_cua_thi_dung_cau_ngan`; giả lập 22/11 | Đúng, **xe thật không có công tắc cho ba cửa này** |
| F9 | `Brake` | 0x080, ECU2 | 0, 1 | 4 | Đèn phanh trên hình xe | `ready_va_pin_yeu_chi_sang_khi_bang_1`; thử xe thật 08/12 | Đúng |
| F9, F10 | `LockState` | 0x310, ECU3 | chỉ Locked | 78 | Biểu tượng + chữ khoá / mở khoá | `khoa_va_nguon_khoa`; ảnh Q7 ("Đã mở khoá") | Đúng |
| F10 | `LockSource` | 0x310, ECU3 | chỉ AutoSpeed | 2 | "từ app", "tự khoá theo tốc độ", "nút trên xe" | `khoa_va_nguon_khoa`; ảnh Q7 ("từ app") | Đúng |
| F10 | `LockCmdCounterEcho`, `LockCmdResult` | 0x310, ECU3 | chỉ SNA | 82 + 2 | Dòng dưới nút khoá + dải vàng khi lỗi | 82 lệnh: app kết luận 77 thực hiện, 5 từ chối; `LockControllerTest` | Đúng |
| F11 | `ReadyState` | 0x110, ECU1 | 0, 1 | 1 | Đèn READY | `ready_va_pin_yeu_chi_sang_khi_bang_1`; ảnh Q7 | Đúng |

F8 (ngày/đêm) không có tín hiệu; đã kiểm ở Q7.

### 8.2. Giá trị không có dữ liệu (F7)

| Trường hợp | App hiện | Bằng chứng |
|---|---|---|
| Tín hiệu `null` hoặc `"SNA"` | "—", cung xám, đèn tắt | `gia_tri_null_va_SNA_deu_la_khong_co_du_lieu`, `mat_du_lieu_thi_hien_gach_ngang_va_cung_xam` |
| Một ECU `timeout` | Ô của ECU đó "—", dải vàng "Mất tín hiệu ECU…" | `ecu3_timeout_thi_hinh_xe_mo`, `pin_yeu_kem_phan_tram_va_moi_ecu_timeout_mot_canh_bao`; thử xe thật 08/12 (ECU1) |
| Mất gateway quá 500 ms | Mọi ô "—", dải vàng | `dung_500ms_van_ket_noi_qua_500ms_thi_mat`, `mat_ket_noi_thi_moi_o_gach_ngang_den_tat` |

### 8.3. Năm tín hiệu app nhận nhưng không hiển thị

| Tín hiệu | Lý do | Cần làm? |
|---|---|---|
| `AccelPedal_pct`, `Gear` | Không nằm trong yêu cầu F1–F11; F3 dùng `GearActual` | Không |
| `PedalLost`, `BodyLost` | F7 có liệt kê. App dùng trạng thái `ecu` của gateway để báo mất ECU2, ECU3, nên người lái vẫn thấy cảnh báo. App không hiện việc riêng ECU1 báo mất | Thắng quyết |
| `IgnitionOn` | **F11 có liệt kê nhưng app chưa hiển thị.** F11 mới đủ phần READY | Thắng quyết: thêm ô, hoặc bỏ khỏi F11 |

### 8.4. Giới hạn của phép đối chiếu

- `gw.csv` và `app.csv` chỉ ghi `seq` và số byte, không ghi giá trị. Nên chặng gateway → app chứng minh là **gói tới đủ và cùng kích thước**, chưa so từng giá trị. Riêng kết quả lệnh khoá (F10) so được tới cùng vì app có ghi.
- Trong buổi 5, bốn tín hiệu của `LockStatus` không đổi giá trị, nên G-01 chưa thử chúng khi đổi. Phần đó dựa vào 82 lệnh của lượt A.
- Ảnh 12:59 không lưu trong repo; ảnh Q1, Q7, dải cảnh báo và video Q2 thì có.

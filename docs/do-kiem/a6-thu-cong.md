# A6 — các mục kiểm thủ công: Q1, Q7, Q2, Q3 và T1–T10

Lập ngày 10/12/2026.

| Mục | Tình trạng |
|---|---|
| **Q1** màu, ký hiệu | **Đạt** sau khi sửa ký hiệu đèn cốt, đèn pha (nhánh `fix/ui-r121`) |
| **Q7** tương phản | **Đạt**: mọi chữ và 8/8 trường hợp đèn báo, cả ngày và đêm |
| **Q2** nhịp nháy | Chưa đo, cần Thắng quay video (mục 3) |
| **Q3** đọc trong một lần liếc | Chưa thử, cần 1–2 người (mục 4). Mức đạt đã duyệt: ≥ 27/30 |
| **T1–T10** | Đạt 3 · một phần 4 · chưa làm 3 (mục 5) |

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
| Chữ trên dải cảnh báo đỏ | 11,7:1 | 11,7:1 | **Đạt** (tính) |
| Chữ trên dải cảnh báo vàng | 10,9:1 | 12,1:1 | **Đạt** (tính) |

"Tính": lúc chụp không có cảnh báo nào, nên nền dải được tính bằng cách phủ màu cảnh báo 16 % (đúng như code) lên nền đo trên ảnh. Cách tính này thử với dải không cảnh báo thì lệch số đo thật không quá 1 mức màu trên 255.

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

## 3. Q2 — nhịp nháy xi-nhan (90 ± 30 lần/phút)

**Thắng cần làm:** khoảng 5 phút.

1. Bật quay màn hình của điện thoại (Samsung, 60 fps) hoặc lấy máy thứ hai quay ở 60 fps.
2. Mở app. Gạt xi-nhan **trái**, giữ **20 giây**, rồi tắt.
3. Lặp lại với xi-nhan **phải**.
4. Mở video, xem từng khung (VLC: phím `E`). Ghi:
   - **N** = số lần đèn **chuyển từ tắt sang sáng**;
   - **t đầu, t cuối** = thời điểm của lần sáng đầu tiên và cuối cùng (giây).

**Công thức:** nhịp = 60 × (N − 1) ÷ (t cuối − t đầu). Trừ 1 vì N lần sáng chỉ có N − 1 khoảng.

| Bên | N | t đầu (s) | t cuối (s) | Nhịp (lần/phút) | Đạt (60–120)? |
|---|---|---|---|---|---|
| Trái | | | | | |
| Phải | | | | | |

Dự kiến khoảng 90 lần/phút (N ≈ 30): code đảo trạng thái mỗi 333 ms.

Kiểm thêm khi xem video:

| Kiểm | Kết quả |
|---|---|
| Mũi tên trên hàng đèn báo và đèn trên hình xe nháy cùng nhịp | |
| Tắt cần gạt thì đèn tắt ngay, không sáng kẹt | |

---

## 4. Q3 — thử đọc trong một lần liếc 1,5 giây

Bản rút gọn của NHTSA 2013 (che mắt theo ISO 16673, mở 1,5 s / che 1,5 s; xem `dacn-co-so-thong-so.md` mục Q3). **1–2 người là quá ít so với 24 người của NHTSA, kết quả chỉ mang tính chỉ báo.**

### 4.1. Chuẩn bị

- **Người thử:** 1–2 người, tốt nhất là chưa quen app. Thắng điều khiển xe, không làm người thử.
- **Đo 1,5 giây:** mở app máy đếm nhịp (metronome) trên máy khác, đặt **40 nhịp/phút**; mỗi nhịp đúng 1,5 giây.
- Một tấm bìa che điện thoại. Điện thoại cách mắt khoảng 70 cm.
- Giải thích trước cho người thử ba câu hỏi và cho xem màn hình một lần.

### 4.2. Phần 1: đọc thông tin (10 lần)

Mỗi lần: Thắng chỉnh xe theo cột "Đặt xe" → nhấc bìa ở một nhịp, che lại ở nhịp kế → hỏi **"Tốc độ bao nhiêu? Số nào? Có cảnh báo không?"** → nhìn app ghi số thật.

Tốc độ tính đúng khi lệch không quá **5 km/h**, vì xe vẫn đổi tốc độ trong lúc đọc. Có cảnh báo = mở một cửa khi xe chạy trên 3 km/h (dải đỏ).

**Người thử 1:** …………………… **Ngày:** ……………

| Lần | Đặt xe | Tốc độ: thật / đọc | Số: thật / đọc | Cảnh báo: thật / đọc | Số câu đúng (0–3) |
|---|---|---|---|---|---|
| 1 | P, 0 km/h | | | | |
| 2 | D, ~30 | | | | |
| 3 | D, ~60, **mở cửa** | | | | |
| 4 | R, ~10 | | | | |
| 5 | D, ~90 | | | | |
| 6 | D, ~45, **mở cửa** | | | | |
| 7 | N, 0 km/h | | | | |
| 8 | R, ~8, **mở cửa** | | | | |
| 9 | D, ~110 | | | | |
| 10 | D, ~20, **mở cửa** | | | | |
| | | | | **Tổng** | **/30** |

**Người thử 2:** …………………… **Ngày:** …………… (làm theo thứ tự ngược lại)

| Lần | Đặt xe | Tốc độ: thật / đọc | Số: thật / đọc | Cảnh báo: thật / đọc | Số câu đúng (0–3) |
|---|---|---|---|---|---|
| 1 | D, ~20, **mở cửa** | | | | |
| 2 | D, ~110 | | | | |
| 3 | R, ~8, **mở cửa** | | | | |
| 4 | N, 0 km/h | | | | |
| 5 | D, ~45, **mở cửa** | | | | |
| 6 | D, ~90 | | | | |
| 7 | R, ~10 | | | | |
| 8 | D, ~60, **mở cửa** | | | | |
| 9 | D, ~30 | | | | |
| 10 | P, 0 km/h | | | | |
| | | | | **Tổng** | **/30** |

**Đạt khi ≥ 27/30 câu đúng** (Thắng duyệt 10/12, không đổi sau khi có kết quả). Mượn tỉ lệ của NHTSA 2013: ≥ 21/24 người = 87,5 %, nhân 30 câu ra 26,25, làm tròn lên 27.

### 4.3. Phần 2: thao tác khoá cửa (3 lần)

Xe đứng yên. Nhấc bìa một nhịp, che một nhịp, lặp lại. Người thử chỉ được nhìn lúc mở, bấm Khoá hoặc Mở khoá tới khi thấy trạng thái đổi. Đếm **số lần mở bìa**.

**Đạt khi ≤ 6 lần mở** (6 × 1,5 s = 9 s, giới hạn TSOT của NHTSA).

| Lần | Người 1: số lần mở | Người 2: số lần mở |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |

---

## 5. T1–T10 (đề xuất ĐACN mục 8)

| # | Kiểm gì | Tình trạng | Đã có | Còn thiếu |
|---|---|---|---|---|
| T1 | Mỗi tín hiệu hiển thị đúng | **Một phần** | Chạy thử đủ kịch bản giả lập (22/11) và xe thật (08/12). ĐAKS E2: gói gateway khớp bus, 9 094 gói × 25 tín hiệu. 10/12: ảnh màn hình khớp gói gateway (tốc độ, vòng quay, pin, điện áp, số, READY, khoá) | Bảng so từng tín hiệu trên màn hình: pin yếu, cửa, xi-nhan, đèn, dải đỏ |
| T2 | Quy tắc xếp ưu tiên cảnh báo | **Đạt** | `WarningsTest` 16 unit test; cả bộ 69/69 (09/12) | — |
| T3 | Độ trễ hiển thị (Q4) | **Một phần** | 10/12: phần bus → app, p95 11,8 ms (cảnh báo), 51,5 ms (chu kỳ) | Camera 240 fps tới màn hình |
| T4 | Phát hiện mất dữ liệu (Q5) | **Chưa làm** | Thử định tính ở A3 (khoảng 0,5 s). Một mẫu từ log 10/12: hotspot tắt 11:53:03,23 → app báo mất 11:53:03,76 (0,53 s). ĐAKS E6 đo phía ECU1, không phải app | 20 lần mỗi loại: mất một ECU, mất gateway |
| T5 | Độ mượt (Q6) | **Đạt** | Bản release 22/11: khung chậm ~9 %, p90 16 ms, 0 khung > 700 ms | Nên đo lại một lần: lúc đó máy còn Android 16, và `dacn-co-so-thong-so.md` hẹn chốt số ở A6 |
| T6 | Màu, ký hiệu, nháy, tương phản | **Một phần** | Q1 và Q7 (mục 1, 2) | Q2 (mục 3) |
| T7 | Chạy với mạng ECU thật | **Một phần** | Chạy thật từ 08/12; T9 xong trên xe thật | T1, T3, T4 trên xe thật; **video demo** |
| T8 | Đọc trong một lần liếc (Q3) | **Chưa làm** | Phiếu thử (mục 4) | 1–2 người thử |
| T9 | Vòng lệnh khoá cửa (Q8) | **Đạt** | 10/12: 82 lệnh (cần 50), chậm nhất 45 ms, 5 lần từ chối đúng. Tự khoá ở 15,03 km/h (ĐAKS E9). ECU3 im lặng: unit test và kịch bản `ecu3_im_lang` | Q8a bằng camera (thuộc Q8, không chặn T9) |
| T10 | So sánh ba tầng cảnh báo | **Chưa làm** | ĐAKS E2: buzzer kêu khi cửa mở lúc chạy (Thắng nghe), bit `ledWarn` đúng | Đo giờ buzzer/LED và app; ngắt Wi-Fi rồi gạt lại. **LED PE2 chưa lắp** |

**Gộp buổi:** T3, T4 (xe thật), T7 và T10 cùng cần xe chạy và camera, nên làm chung một buổi.

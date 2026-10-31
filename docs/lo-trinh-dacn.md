# Lộ trình ĐACN — HMI màn hình trung tâm trên Android

Lập 2026-10-23. Dựa trên đề xuất đã duyệt (`references/`), `CLAUDE.md` và `docs/dacn-co-so-thong-so.md`.
Để không lẫn với các GĐ của ĐAKS, các giai đoạn ĐACN đánh số **A0–A7**.

## 1. Cuối cùng phải nộp cái gì

| Đầu ra | Nội dung | Hội đồng nhìn vào đâu |
|---|---|---|
| **1. App Android** | Mã nguồn + file cài; chạy trên điện thoại với dữ liệu giả lập và với mạng ECU thật | Kiến trúc có tách tầng không; app có chạy đúng yêu cầu F1–F10 không |
| **2. Bộ giả lập + kịch bản test** | Script Python phát dữ liệu như mạng ECU thật | Có kiểm thử lặp lại được không |
| **3. Báo cáo + slide + video** | Mỗi yêu cầu Q1–Q8 có số đo và kết luận đạt/không đạt | Có bằng chứng không, hay chỉ là "chạy được" |

Một câu tóm tắt: **app hiển thị đúng trạng thái xe từ mạng ECU, khoá cửa được, và chứng minh bằng số đo rằng nó đạt các tiêu chí đã đặt.**

## 2. Các phần của app (nhắc lại kiến trúc)

```
            ┌─────────────────────────────────────────────┐
            │ UI (Compose): đồng hồ, số, pin, hình xe,    │  A4
            │ đèn báo, dải cảnh báo, ngày/đêm             │
            ├─────────────────────────────────────────────┤
            │ ViewModel: logic cảnh báo, xếp ưu tiên,     │  A5
            │ nháy xi-nhan, lệnh khoá cửa                 │
            ├─────────────────────────────────────────────┤
            │ Repository: giá trị + tuổi dữ liệu theo tên │  A3
            │ tín hiệu, timeout → "không có dữ liệu"      │
            ├─────────────────────────────────────────────┤
            │ Transport: WebSocket, JSON, tự kết nối lại  │  A3
            └──────────────────────┬──────────────────────┘
                                   │ Wi-Fi, JSON (spec ở A2)
            ┌──────────────────────┴──────────────────────┐
            │ Bộ giả lập trên laptop (A2)  ──sau này──▶  Jetson (ĐAKS) │
            └─────────────────────────────────────────────┘
```

Thứ tự làm đi **từ dưới lên** (dữ liệu trước, giao diện sau). Giao diện đẹp mà chưa có dữ liệu thật thì không đo được gì, còn có dữ liệu thì giao diện đơn sơ vẫn demo và đo được.

## 3. Các giai đoạn

Ước lượng giả định khoảng 16–20 giờ/tuần cho ĐACN (song song với ĐAKS). Hạn nộp trùng ĐAKS; **cần chốt ngày hạn cụ thể để gán tuần.**

| GĐ | Tên | Làm gì | Kết quả đạt (kiểm được) | Phủ yêu cầu | Thời lượng |
|---|---|---|---|---|---|
| **A0** | Môi trường | Android Studio, SDK 37, điện thoại, project mẫu | App mẫu chạy trên Samsung | — | **XONG 23/10** |
| **A1** | Nền Kotlin + Compose | Cú pháp Kotlin cần dùng; layout (Column/Row/Box); **state**; ViewModel; coroutine + Flow cơ bản; unit test đầu tiên | App thử: tốc độ giả tự tăng/giảm theo thời gian **trong ViewModel**, UI chỉ hiển thị; 1 unit test ViewModel chạy xanh | Nền cho mọi F | 1,5–2 tuần |
| **A2** | Hợp đồng dữ liệu + bộ giả lập | Chốt spec gói tin (`docs/spec-goi-tin.md`) theo tên tín hiệu `vehicle.dbc`; Python: bus CAN ảo (python-can) + mã hoá theo DBC (cantools) + gateway giả gửi JSON qua WebSocket + ECU3 giả trả `LockStatus`; các kịch bản (tăng tốc, mở cửa khi chạy, mất ECU…) | Chạy script, dùng một WebSocket client bất kỳ thấy JSON đúng spec 20 gói/giây; kịch bản chạy lặp lại được | Đầu ra 2 | 1 tuần |
| **A3** | Tầng dữ liệu của app | Transport: kết nối WebSocket, parse JSON, tự kết nối lại. Repository: lưu giá trị + thời điểm nhận theo tên; quá timeout → trạng thái "không có dữ liệu" | **Mốc 1:** app hiện số liệu thật từ bộ giả lập (dạng chữ đơn giản cũng được); tắt giả lập → các ô chuyển "—" | F7, Q5 | 1,5 tuần |
| **A4** | Giao diện | Bố cục 6 vùng, màn hình ngang; đồng hồ tốc độ vẽ bằng Canvas; ô số; pin; hàng đèn báo (màu theo R121); hình xe vector; chế độ ngày/đêm; cỡ chữ và tương phản theo `dacn-co-so-thong-so.md` | Mọi tín hiệu F1–F5, F8, F9 hiển thị đúng khi chạy từng kịch bản | F1–F5, F8, F9, Q1, Q2, Q7 | 2–2,5 tuần |
| **A5** | Cảnh báo + khoá cửa | ViewModel: danh sách cảnh báo, 4 quy tắc xếp ưu tiên, luân phiên 3 s; lệnh khoá: gửi yêu cầu → chờ `LockStatus` → báo lỗi khi quá 1 s / bị từ chối; unit test mọi tổ hợp cảnh báo | Unit test xếp ưu tiên chạy xanh; vòng khoá/mở với ECU3 giả đúng cả 3 trường hợp (thành công / từ chối / im lặng) | F6, F10, Q8, T2, T9 | 1,5 tuần |
| **A6** | Kiểm thử và đo | Chạy T1–T10; đo trễ (camera 240 fps), độ mượt (`gfxinfo`), tương phản; thử che mắt rút gọn; **T7, T10 chạy với mạng ECU thật** khi ĐAKS sẵn sàng | **Mốc 2:** bảng kết quả Q1–Q8 có số đo, ghi đạt/không đạt | Q1–Q8, T1–T10 | 1,5 tuần |
| **A7** | Báo cáo, slide, video | Viết các chương còn lại, slide bảo vệ, video demo | Bản nộp | Đầu ra 3 | 1–1,5 tuần (viết dần từ A1) |

Tổng khoảng 11–12 tuần, khớp với kế hoạch 12 tuần trong đề xuất.

## 4. Phụ thuộc vào ĐAKS

| ĐACN cần | Từ ĐAKS | Cần lúc nào | Nếu chưa có |
|---|---|---|---|
| Danh sách tín hiệu, chu kỳ, timeout | `vehicle.dbc` 1.0 (ĐAKS GĐ 3b) | A2 | Dùng DBC 0.2, đổi tên sau (app đọc theo tên nên sửa ít) |
| ECU3 xử lý `LockCommand`, tự khoá > 15 km/h | Firmware ECU3 (ĐAKS) | A6 (T7, T9 thật) | Dùng ECU3 giả trong bộ giả lập |
| Gateway Jetson (SocketCAN → JSON) | ĐAKS | A6 (T7, T10) | Dùng gateway giả; T7/T10 làm cuối cùng |
| ECU1 buzzer/LED cửa mở | ĐAKS | A6 (T10) | T10 ghi "làm khi có board" |

Gateway giả ở A2 nên viết sao cho chuyển lên Jetson được (Python chạy trên Linux, đổi bus ảo thành `can0`), để đỡ làm hai lần.

## 5. Ai làm phần nào

| Phần | Ai viết | Lý do |
|---|---|---|
| Transport, Repository, ViewModel, UI, logic cảnh báo, unit test | **Thắng** (Claude giảng → khung có chỗ trống → Thắng điền → Claude chấm) | Lõi của ĐACN, hội đồng sẽ hỏi |
| Bộ giả lập Python, script đo, cấu hình build | Claude Code viết, Thắng đọc hiểu và chạy | Công cụ phục vụ; đề xuất cho làm nhanh để dồn thời gian vào app. **Thắng quyết** |
| Spec gói tin, bảng kết quả, báo cáo | Thắng viết, Claude rà | Văn bản nộp |

## 6. Báo cáo — chương nào lấy từ giai đoạn nào

| Chương (dự kiến) | Lấy từ |
|---|---|
| 1. Tổng quan, đặt vấn đề, 3 tầng cảnh báo | Đề xuất (đã có) |
| 2. Cơ sở lý thuyết: Android/Compose/MVVM, Vehicle HAL, WebSocket, chuẩn HMI | A1 + `dacn-co-so-thong-so.md` |
| 3. Thiết kế: kiến trúc 4 tầng, gói tin, giao diện, logic cảnh báo | A2–A5 (thiết kế trước khi code từng phần) |
| 4. Triển khai | A3–A5 |
| 5. Kiểm thử và đánh giá | A6 |
| 6. Kết luận, hướng phát triển (LCD cụm đồng hồ trên Jetson, hypervisor…) | A7 |

Mẫu và số chương theo quy định của khoa; bảng trên là khung nội dung.

## 7. A1 chi tiết (đang làm)

| Bài | Nội dung | Bài tập | Trạng thái |
|---|---|---|---|
| 0 | Cấu trúc project, app khởi động thế nào | Hiện 2 dòng: lời chào + tốc độ | Xong (còn sửa "Android" → "ĐACN") |
| 1 | State: `remember`, `mutableStateOf`, recomposition | Nút Tăng tốc / Phanh; thí nghiệm bỏ `remember`, xoay màn hình | Đang làm |
| 2 | Layout: Row/Column/Box, Modifier, màn hình ngang | Khung 6 vùng bằng ô màu (chưa vẽ đẹp) | |
| 3 | ViewModel: vì sao state phải ra khỏi UI | Chuyển tốc độ vào ViewModel; xoay màn hình không mất | |
| 4 | Coroutine + Flow | ViewModel tự tăng/giảm tốc độ mỗi 50 ms, UI collect Flow | |
| 5 | Unit test ViewModel | Test: phanh → tốc độ về 0 | |

Kết thúc A1 = kết quả đạt của A1 ở mục 3.

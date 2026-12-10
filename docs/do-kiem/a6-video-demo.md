# Kịch bản video demo (T7) và phép thử ngắt Wi-Fi (T10)

Soạn 10/12/2026. Người quay: Thắng. Video khoảng 5 phút, 8 cảnh; phép thử T10 là cảnh 7.

> **KHÔNG tắt nguồn Jetson trong lúc quay.** ECU1 (F407) lấy điện từ cổng USB của Jetson, tắt Jetson thì ECU1 tắt theo và còi im. Khi đó phép thử T10 ra kết quả sai.

## 1. Chuẩn bị

| Việc | Ghi chú |
|---|---|
| Hai điện thoại: A chạy app, B quay | B đặt sao cho thấy cả app, ECU1 và ECU3 |
| **Bật ghi âm trên B** | Còi ECU1 là bằng chứng chính của T10 |
| Điện thoại A: nối hotspot Jetson, sáng tối đa, bật "Không làm phiền" | Để thông báo riêng không lọt vào video |
| Điện thoại A: tắt tự khoá màn hình | Cảnh 7 có lúc không chạm vào máy |
| Ba ECU và gateway chạy, dải dưới app ghi "Không có cảnh báo" | Dòng trên cùng phải là "Gateway" với chấm xanh |
| Cửa đóng (SW4 trái), khoá điện OFF, cần số P, ga về 0 | Trạng thái bắt đầu |

Nên quay thêm màn hình máy A bằng chức năng quay của Samsung để chèn lúc dựng. Vỗ tay một cái lúc bắt đầu để ghép hai video.

Công tắc: trên **ECU1** là khoá điện (công tắc số 1), nút K1; trên **ECU2** là ga, phanh, cần số; trên **ECU3** là SW3 xi-nhan, SW4 cửa, SW5 đèn, nút khoá, LED khoá xanh lá (sáng = khoá).

## 2. Các cảnh

| # | Thời gian | Làm gì | Phải thấy | Chức năng |
|---|---|---|---|---|
| 1 | 0:00–0:20 | Quay toàn cảnh, chỉ lần lượt ECU1, ECU2, ECU3, Jetson, điện thoại | — | Giới thiệu |
| 2 | 0:20–0:45 | Bật khoá điện. Giữ phanh, bấm K1 | READY sáng xanh; đuôi xe đỏ khi phanh | F9, F11 |
| 3 | 0:45–1:25 | Vào D, ga tới khoảng 60 km/h, nhả ga, phanh dừng. Vào R, ga nhẹ, phanh dừng | Tốc độ, vòng quay, số D rồi R; vòng quay vẫn là số dương khi lùi | F1–F4 |
| 4 | 1:25–1:55 | Xi-nhan trái, phải; đèn cốt, đèn pha; bấm "Ban ngày" rồi "Ban đêm" | Mũi tên và đèn trên hình xe nháy cùng nhịp; màu đổi theo ngày/đêm | F5, F8, F9 |
| 5 | 1:55–2:45 | Đứng yên: bấm Khoá rồi Mở khoá trên app. Chạy quá 15 km/h. Bấm Mở khoá | LED khoá ECU3 theo app; quá 15 km/h tự khoá, app ghi "tự khoá theo tốc độ"; bấm mở thì bị từ chối, dải vàng | F10 |
| 6 | 2:45–3:35 | Phanh dừng, mở cửa; chạy quá 3 km/h; đóng cửa, dừng. Rút +5 V của ECU3 khoảng 3 s rồi cắm lại | Đứng yên chỉ có đèn cửa; chạy thì **còi bíp và dải đỏ**; đóng cửa thì hết. Mất ECU3: hình xe mờ, khoá "—", dải vàng | F6, F7, F9 |
| 7 | 3:35–4:45 | **Phép thử T10** (mục 3) | Mất app, còi và tự khoá vẫn chạy | T10, F7 |
| 8 | 4:45–5:00 | Toàn cảnh, câu kết: "App chỉ hiển thị; an toàn do ECU quyết định" | — | Kết |

Pin yếu không có trong video: phải giữ ga 100 % khoảng 20 phút mới tới mức đó.

## 3. Cảnh 7 — phép thử T10: mất app, xe vẫn cảnh báo

**Trước khi quay:** mở khoá cửa (LED khoá tắt), đóng cửa, và **xuống dưới 10 km/h**. ECU3 chỉ tự khoá lại khi tốc độ đã từng xuống dưới 10 km/h.

| Bước | Làm | Phải thấy hoặc nghe | Đạt? |
|---|---|---|---|
| 1 | D, ga nhẹ, giữ khoảng 8–10 km/h | App hiện tốc độ | |
| 2 | **Mở cửa** (SW4 phải) | Còi ECU1 bíp; app hiện dải **đỏ** | |
| 3 | **Bật chế độ máy bay** trên điện thoại A | App: mọi ô "—", dải vàng "Mất kết nối gateway". **Còi vẫn bíp** | |
| 4 | Đóng cửa, chờ 2 s, **mở lại** | Còi **tắt rồi kêu lại**, trong lúc app vẫn mất kết nối | |
| 5 | Tăng ga thêm khoảng 10 s | **LED khoá trên ECU3 tự sáng** khi xe vượt 15 km/h | |
| 6 | Tắt chế độ máy bay, nối lại hotspot | App hiện lại số liệu; khoá ghi **"Đã khoá", "tự khoá theo tốc độ"** | |
| 7 | Đóng cửa, phanh dừng | Còi tắt, dải trống | |

- **Bước 4 và 5 quan trọng nhất:** chúng cho thấy ECU phản ứng với sự kiện *mới* khi không có app, chứ không chỉ kêu tiếp theo quán tính.
- **Bước 6** chứng minh việc tự khoá xảy ra lúc app đang mất kết nối.
- Nhả ga thì xe chậm dần. Dưới 2 km/h còi tự tắt theo thiết kế, nên phải giữ ga ở bước 2–4.
- Bật chế độ máy bay mà app vẫn chạy là do Android giữ Wi-Fi: tắt thêm Wi-Fi bằng tay.

**Cách khác cho bước 3 và 6** (không dùng chế độ máy bay), Thắng gõ trên Jetson:
```bash
sudo systemctl stop can-gateway     # bước 3
sudo systemctl start can-gateway    # bước 6
```
Nên dùng chế độ máy bay: lúc bật hotspot, laptop ở Wi-Fi nhà không SSH vào Jetson được.

**T10 đạt khi** bước 3, 4 và 5 đều đúng. Làm xong thì báo để cập nhật `a6-thu-cong.md` mục 6.2.

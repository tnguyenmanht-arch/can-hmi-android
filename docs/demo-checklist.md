# Checklist demo ngày bảo vệ

Soạn 10/12/2026. **Chế độ demo:** Jetson tự phát Wi-Fi `CanHmi-Jetson` mỗi lần khởi động, không cần router, không cần gõ lệnh. Các cảnh demo: [do-kiem/a6-video-demo.md](do-kiem/a6-video-demo.md).

> - **KHÔNG tắt nguồn Jetson khi đang demo.** ECU1 (F407) lấy điện từ cổng USB-A của Jetson: tắt Jetson thì ECU1 tắt theo, còi im.
> - **Phép thử T10** (mất app, xe vẫn cảnh báo): bật **chế độ máy bay** trên điện thoại.
> - **Không ghi mật khẩu hotspot** vào repo, slide hay ảnh chụp.

## 1. Bật chế độ demo (làm ở nhà, trước ngày bảo vệ)

**Trước tiên, thử đường vào bằng cáp** (mục 4, đường 1). Sau khi khởi động lại, Jetson không còn ở Wi-Fi nhà nên `ssh nmt@192.168.1.8` sẽ mất. Chưa vào được bằng cáp thì chưa bật.

Gõ trên Jetson:

```bash
sudo nmcli con mod hmi-hotspot connection.autoconnect yes connection.autoconnect-priority 100
sudo nmcli con mod TTTB connection.autoconnect no
sudo reboot
```

Dòng 1 cho hotspot tự bật và thắng mọi Wi-Fi khác Jetson đã lưu (chúng có mức ưu tiên 0). Dòng 2 để Jetson không tự vào Wi-Fi nhà.

Khởi động lại làm ECU1 mất điện trong chốc lát, nên xe phải đang đứng yên.

Kiểm sau khi khởi động:

- [ ] Điện thoại thấy Wi-Fi `CanHmi-Jetson` và nối được
- [ ] Mở app: dòng trên cùng ghi "Gateway", chấm xanh; không ô nào "—"
- [ ] Vào Jetson bằng cáp (mục 4), gõ `systemctl is-active can0 can-gateway`: ra hai dòng `active`
- [ ] Rút hẳn nguồn Jetson rồi cắm lại một lần (giống ở phòng bảo vệ): hotspot vẫn tự bật

## 2. Ngày bảo vệ

### Mang theo

- [ ] Jetson + nguồn; ba ECU + dây CAN; nguồn 5 V cho ECU2, ECU3; cáp USB F407 → Jetson
- [ ] Điện thoại đã cài app **bản release**, pin đầy; cáp sạc
- [ ] Laptop; **cáp USB-C** nối Jetson
- [ ] Màn hình + bàn phím, hoặc hỏi trước phòng có không
- [ ] **Video demo chép sẵn trong laptop**, để dùng khi phần cứng hỏng
- [ ] Mật khẩu hotspot: nhớ trong đầu, hoặc để điện thoại nối sẵn từ ở nhà

### Đấu nối và bật

1. **Nối dây khi mọi thứ tắt nguồn:** dây CAN, cáp USB F407 → Jetson, 5 V vào J13 của ECU2 và ECU3. **Siết J13 của ECU2**, chỗ này từng lỏng.
2. Cấp 5 V cho ECU2, ECU3.
3. Bật nguồn Jetson, chờ Wi-Fi `CanHmi-Jetson` hiện trên điện thoại.

### Điện thoại

4. Nối `CanHmi-Jetson`. Máy báo "Wi-Fi không có Internet" thì chọn **giữ kết nối**. Không cần tắt 4G.
5. Tắt tự động nối các Wi-Fi khác, để máy không nhảy mạng giữa buổi.
6. Sáng tối đa, tắt tự khoá màn hình, bật "Không làm phiền".
7. Mở app.

### Kiểm trước khi bắt đầu

- [ ] Dòng trên cùng: "Gateway", chấm xanh
- [ ] Dải dưới: "Không có cảnh báo"
- [ ] Cửa đóng, khoá điện OFF, cần số P, ga về 0
- [ ] Thử nhanh: xi-nhan, mở/đóng cửa, bấm Khoá rồi Mở khoá

### Phép thử T10

1. Cho xe chạy 8–10 km/h, mở cửa: còi kêu, app hiện dải đỏ.
2. Bật **chế độ máy bay**: app hiện "—", **còi vẫn kêu**.
3. Tắt chế độ máy bay: app tự nối lại.

Nếu bật máy bay mà app vẫn chạy thì tắt thêm Wi-Fi. Các bước đầy đủ: [do-kiem/a6-video-demo.md](do-kiem/a6-video-demo.md) mục 3.

### Trục trặc

| Thấy gì | Làm gì |
|---|---|
| Không thấy `CanHmi-Jetson` | Chờ thêm 1–2 phút. Vẫn không thì vào Jetson (mục 4), gõ `sudo nmcli con up hmi-hotspot` |
| Đã nối Wi-Fi, app vẫn "Mất kết nối gateway" | Vuốt tắt app, mở lại. Vẫn không thì vào Jetson, gõ `sudo systemctl restart can0 can-gateway` |
| "Mất tín hiệu ECU1" | Cáp USB F407 ↔ Jetson |
| "Mất tín hiệu ECU2" hoặc "ECU3" | Nguồn 5 V ở J13 của ECU đó |
| Mất cả ba ECU | Dây CAN vào Jetson, rồi `sudo systemctl restart can0 can-gateway` |
| Không sửa được trong 2 phút | Chiếu video demo |

### Dọn

Vào Jetson gõ `sudo poweroff`, chờ tắt hẳn rồi mới rút nguồn và dây.

## 3. Trả lại như cũ (về nhà)

Vào Jetson bằng đường ở mục 4 rồi gõ:

```bash
sudo nmcli con mod hmi-hotspot connection.autoconnect no connection.autoconnect-priority 0
sudo nmcli con mod TTTB connection.autoconnect yes
sudo reboot
```

Sau khi khởi động, kiểm bằng `ssh nmt@192.168.1.8` từ laptop. Không vào được thì xem trong router, địa chỉ có thể đã đổi. Nhớ bật lại tự động nối Wi-Fi trên điện thoại.

## 4. Đường vào Jetson khi đang ở chế độ demo

1. **Cáp USB-C** từ laptop sang cổng USB-C của Jetson, rồi:
   ```bash
   ssh nmt@192.168.55.1
   ```
   **Rút sạc laptop trước khi cắm**, vì Jetson đang nối với mạch ECU. Cổng USB-C này chỉ để vào Jetson, không cấp nguồn.
2. **Màn hình + bàn phím** cắm thẳng vào Jetson. Dùng khi cáp không được.

Ngày 10/12 dịch vụ mạng qua cáp trên Jetson đang chạy, nhưng **chưa thử cắm cáp thật**.

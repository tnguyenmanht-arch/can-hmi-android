package vn.edu.hust.canhmi

// Chọn địa chỉ gateway cho lần kết nối kế tiếp — phần LOGIC THUẦN của tầng Transport.
// Không gọi Android, không đọc mạng → unit test được trên máy tính (GatewayUrlsTest).
//
// Quy tắc (danh sách GATEWAY_URLS trong AppConfig.kt, thử lần lượt và quay vòng):
//   - Lần vừa rồi THẤT BẠI (không mở được kết nối) → thử địa chỉ kế tiếp; hết danh sách thì quay về đầu.
//   - Lần vừa rồi ĐÃ NỐI ĐƯỢC rồi mới mất (vd. gateway khởi động lại) → thử lại chính địa chỉ đó trước,
//     vì mạng vẫn là mạng cũ; nếu lần thử lại đó thất bại thì quy tắc trên sẽ chuyển sang địa chỉ kế.
//
// index: vị trí địa chỉ vừa thử; connected: lần vừa rồi đã mở được kết nối chưa; count: số địa chỉ.
fun nextUrlIndex(index: Int, connected: Boolean, count: Int): Int {
    require(count > 0) { "Danh sách địa chỉ gateway rỗng" }
    val i = Math.floorMod(index, count)   // phòng index lệch (âm / vượt) — luôn ra 0..count-1
    return if (connected) i else (i + 1) % count
}

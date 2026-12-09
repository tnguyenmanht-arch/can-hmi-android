package vn.edu.hust.canhmi

// Hằng cấu hình của app — chỉ sửa ở đây (giống #define)

// Các địa chỉ gateway, thử lần lượt (quy tắc chọn: GatewayUrls.kt).
// Mọi địa chỉ ở đây phải có trong res/xml/network_security_config.xml (cho phép ws:// không mã hoá).
// - 10.42.0.1  : Jetson tự phát Wi-Fi (nmcli con "hmi-hotspot", 09/12/2026) — cấu hình demo, thử trước
// - 192.168.1.8: Jetson trên Wi-Fi nhà (09/12/2026; IP do router cấp, đổi được)
// Giả lập trên laptop qua cáp USB: chạy "adb reverse tcp:8765 tcp:8765" rồi thêm "ws://127.0.0.1:8765".
val GATEWAY_URLS = listOf(
    "ws://10.42.0.1:8765",
    "ws://192.168.1.8:8765",
)

// Không nhận gói nào quá thời gian này thì coi là mất kết nối (spec mục 9, tạm thời)
const val LINK_TIMEOUT_MS = 500L

// Chờ bao lâu rồi thử kết nối lại (spec mục 9)
const val RECONNECT_DELAY_MS = 1000L

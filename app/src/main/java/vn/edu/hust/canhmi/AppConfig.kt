package vn.edu.hust.canhmi

// Hằng cấu hình của app — chỉ sửa ở đây (giống #define)

// Địa chỉ gateway. Qua cáp USB: chạy "adb reverse tcp:8765 tcp:8765" rồi dùng 127.0.0.1
const val GATEWAY_URL = "ws://127.0.0.1:8765"

// Không nhận gói nào quá thời gian này thì coi là mất kết nối (spec mục 9, tạm thời)
const val LINK_TIMEOUT_MS = 500L

// Chờ bao lâu rồi thử kết nối lại (spec mục 9)
const val RECONNECT_DELAY_MS = 1000L
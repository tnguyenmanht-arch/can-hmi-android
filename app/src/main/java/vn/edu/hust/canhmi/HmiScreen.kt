package vn.edu.hust.canhmi

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel

// Ký hiệu hiển thị khi không có dữ liệu (null, "SNA" hoặc mất kết nối) — spec gói tin mục 5
private const val NO_DATA = "—"

// Màn hình HMI: khung 6 vùng (A1). Từ A3 các ô đọc dữ liệu thật từ HmiViewModel.
// Màu nền chỉ để thấy bố cục; giao diện thật làm ở A4.
@Composable
fun HmiScreen(modifier: Modifier = Modifier, vm: HmiViewModel = viewModel()) {
    // Chuyển StateFlow của ViewModel thành state của Compose — chỉ tầng UI làm việc này
    val vehicle by vm.vehicle.collectAsState()
    val lockUi by vm.lockUi.collectAsState()

    // Định dạng sẵn từng ô: có số thì in, không có thì in "—"
    val speedText = vehicle.number("VehicleSpeed")?.let { "%.1f".format(it) } ?: NO_DATA
    val gearText = vehicle.text("GearActual") ?: NO_DATA
    val socText = vehicle.number("Soc_pct")?.let { "%.0f %%".format(it) } ?: NO_DATA
    val linkText = if (vehicle.connected) "Đã kết nối gateway" else "Mất kết nối gateway"

    // Cột ngoài cùng chiếm cả màn hình, xếp 3 hàng từ trên xuống
    Column(modifier = modifier.fillMaxSize()) {

        // Hàng 1: đèn báo — tạm hiện trạng thái kết nối + thống kê gói (A3)
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .background(if (vehicle.connected) Color.DarkGray else Color(0xFF8D6E00))
        ) {
            Text(
                text = "$linkText · seq ${vehicle.lastSeq} · mất gói ${vehicle.lostPackets} · gói hỏng ${vehicle.badPackets}",
                color = Color.White
            )
        }

        // Hàng 2: 4 ô — trong Column, weight chia theo chiều dọc: hàng này lấy hết phần còn lại
        Row(modifier = Modifier.fillMaxWidth().weight(1f)) {
            // Ô Số (F3): số xe thực sự vào
            Box(modifier = Modifier.weight(1f).fillMaxHeight().background(Color(0xFF455A64))) {
                Text(text = "Số\n$gearText", color = Color.White, fontSize = 28.sp)
            }
            // Ô Tốc độ (F1): to nhất vì người lái nhìn nhiều nhất
            Box(modifier = Modifier.weight(2f).fillMaxHeight().background(Color(0xFF1565C0))) {
                Text(text = "$speedText km/h", color = Color.White, fontSize = 43.sp)
            }
            // Ô Hình xe: A4 sẽ vẽ hình xe; TẠM THỜI đặt bảng khoá cửa (F10) ở đây
            Box(modifier = Modifier.weight(1.5f).fillMaxHeight().background(Color(0xFF2E7D32))) {
                LockPanel(
                    lockState = vehicle.text("LockState"),
                    lockSource = vehicle.text("LockSource"),
                    ui = lockUi,
                    onPress = vm::requestLock
                )
            }
            // Ô Pin (F4)
            Box(modifier = Modifier.weight(1f).fillMaxHeight().background(Color(0xFF6A1B9A))) {
                Text(text = "Pin\n$socText", color = Color.White, fontSize = 28.sp)
            }
        }

        // Hàng 3: dải cảnh báo — cao cố định 56 dp (làm ở A5)
        Box(modifier = Modifier.fillMaxWidth().height(56.dp).background(Color(0xFFB71C1C))) {
            Text(text = "Dải cảnh báo", color = Color.White)
        }
    }
}

// Bảng khoá cửa TẠM (F10): trạng thái khoá + nút bấm + kết quả lệnh. A4 sẽ thay bằng biểu tượng trên hình xe.
@Composable
private fun LockPanel(lockState: String?, lockSource: String?, ui: LockUi, onPress: (Boolean) -> Unit) {
    // Chữ trạng thái LUÔN theo LockState ECU3 báo về, không theo nút vừa bấm (spec 8.4)
    val stateText = when (lockState) {
        "Locked" -> "Đã khoá"
        "Unlocked" -> "Đã mở khoá"
        "Fault" -> "Lỗi khoá"
        else -> NO_DATA
    }
    // Ai đổi trạng thái gần nhất (giúp thấy tầng 1: ECU3 tự khoá theo tốc độ)
    val sourceText = when (lockSource) {
        "App" -> "app"
        "AutoSpeed" -> "tự khoá theo tốc độ"
        "Ecu3Button" -> "nút trên xe"
        else -> null
    }
    // Nút đổi chữ theo trạng thái thật: đang khoá → "Mở khoá", đang mở → "Khoá"; không rõ → không cho bấm
    val canPress = lockState == "Locked" || lockState == "Unlocked"
    val wantLocked = lockState == "Unlocked"
    val buttonText = when (lockState) {
        "Locked" -> "Mở khoá"
        "Unlocked" -> "Khoá"
        else -> NO_DATA
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text(text = "Khoá cửa: $stateText", color = Color.White, fontSize = 28.sp)
        if (sourceText != null) {
            Text(text = "Nguồn: $sourceText", color = Color.White, fontSize = 18.sp)
        }
        Button(onClick = { onPress(wantLocked) }, enabled = canPress) {
            Text(text = buttonText, fontSize = 24.sp)
        }
        if (ui.pending) {
            Text(text = "Đang xử lý…", color = Color.White, fontSize = 20.sp)
        }
        ui.message?.let {
            Text(text = it, color = Color(0xFFFFD54F), fontSize = 20.sp)
        }
    }
}

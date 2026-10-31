package vn.edu.hust.canhmi

import androidx.compose.foundation.background
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel

// Import: gõ xong code thì Alt+Enter trên từng chữ đỏ

@Composable
fun HmiScreen(modifier: Modifier = Modifier, vm: HmiViewModel = viewModel()) {
    // Chuyển StateFlow của ViewModel thành state của Compose — chỉ ở tầng UI mới làm việc này
    val speed by vm.speed.collectAsState()
    // Cột ngoài cùng chiếm cả màn hình, xếp 3 hàng từ trên xuống
    Column(modifier = modifier.fillMaxSize()) {

        // Hàng 1: đèn báo — cao cố định 48 dp, chiếm hết chiều ngang
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .background(Color.DarkGray)
        ) {
            Text(text = "Đèn báo", color = Color.White)
        }

        // Hàng 2: 4 ô — trong Column, weight chia theo CHIỀU DỌC: hàng này lấy hết phần còn lại
        Row(modifier = Modifier.fillMaxWidth().weight(1f)) {
            // Ô Số: tỉ lệ 1
            Box(modifier = Modifier.weight(1f).fillMaxHeight().background(Color(0xFF455A64))) {
                Text(text = "Số", color = Color.White)
            }
            // Ô Tốc độ: tỉ lệ 2 — to nhất vì người lái nhìn nhiều nhất
            Box(modifier = Modifier.weight(2f).fillMaxHeight().background(Color(0xFF1565C0))) {
                // Xếp dọc: số tốc độ, rồi hàng 2 nút
                Column {
                    // State xuống: đọc tốc độ từ ViewModel
                    Text(text = "%.1f km/h".format(speed), color = Color.White)
                    Row {
                        PedalButton(text = "Ga") { vm.setThrottle(it) }
                        PedalButton(text = "Phanh") { vm.setBrake(it) }
                    }
                }
            }
            // Ô Hình xe: tỉ lệ 1.5
            Box(modifier = Modifier.weight(1.5f).fillMaxHeight().background(Color(0xFF2E7D32))) {
                Text(text = "Hình xe", color = Color.White)
            }
            // Ô Pin: tỉ lệ 1
            Box(modifier = Modifier.weight(1f).fillMaxHeight().background(Color(0xFF6A1B9A))) {
                Text(text = "Pin", color = Color.White)
            }
        }

        // Hàng 3: dải cảnh báo — cao cố định 56 dp
        Box(modifier = Modifier.fillMaxWidth().height(56.dp).background(Color(0xFFB71C1C))) {
            Text(text = "Dải cảnh báo", color = Color.White)
        }
    }
}


// Nút kiểu bàn đạp: nhấn giữ → onPressedChange(true), thả tay → onPressedChange(false)
@Composable
fun PedalButton(text: String, onPressedChange: (Boolean) -> Unit) {
    // Nguồn sự kiện nhấn/thả của nút (giống chân GPIO của nút bấm)
    val interaction = remember { MutableInteractionSource() }
    // true khi ngón tay đang đè lên nút
    val pressed by interaction.collectIsPressedAsState()

    // Mỗi khi pressed đổi (nhấn xuống / thả ra) → báo lên ViewModel một lần
    LaunchedEffect(pressed) { onPressedChange(pressed) }

    // onClick để trống: mình không dùng sự kiện "chạm-thả", chỉ dùng trạng thái đang nhấn
    Button(onClick = {}, interactionSource = interaction) {
        Text(text = text)
    }
}

// Xem trước trong Android Studio ở khổ ngang
@Preview(widthDp = 800, heightDp = 360)
@Composable
fun HmiScreenPreview() {
    HmiScreen()
}
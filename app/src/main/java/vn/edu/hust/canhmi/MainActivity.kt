package vn.edu.hust.canhmi

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

// Điểm vào của app: mở một màn hình duy nhất là HmiScreen.
// A4: bỏ Scaffold + theme mẫu. HmiScreen tự vẽ nền phủ kín cả vùng thanh trạng thái
// và tự chừa chỗ cho thanh hệ thống (windowInsetsPadding), nên không còn viền trắng quanh màn hình tối.
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()      // vẽ tràn ra sau thanh trạng thái / thanh điều hướng
        setContent {
            HmiScreen()
        }
    }
}

package vn.edu.hust.canhmi

import android.util.Log
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.emitAll
import kotlinx.coroutines.flow.flow
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.io.IOException
import java.util.concurrent.TimeUnit

// Tầng Transport: giữ kết nối WebSocket tới gateway, đưa từng gói chữ (JSON) ra dưới dạng Flow.
// Không hiểu nội dung gói — việc đó của Repository (giống CanIf không hiểu nội dung khung CAN).
class WsTransport(
    // Một OkHttpClient dùng chung (giữ tài nguyên mạng); mở kết nối quá 2 s thì coi là lỗi
    private val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(2, TimeUnit.SECONDS)
        .build()
) {

    // Luồng gói chữ "không bao giờ dứt": mất kết nối thì chờ RECONNECT_DELAY_MS rồi nối lại
    fun messages(url: String): Flow<String> = flow {
        while (true) {
            try {
                emitAll(connectOnce(url))          // phát hết các gói của lần kết nối này
                Log.i(TAG, "Kết nối đóng (gateway tắt êm)")
            } catch (e: IOException) {
                // Chỉ bắt lỗi mạng; KHÔNG bắt lỗi huỷ coroutine, để vòng này dừng khi ViewModel bị huỷ
                Log.w(TAG, "Mất kết nối: ${e.message}")
            }
            delay(RECONNECT_DELAY_MS)              // chờ rồi thử lại (hằng trong AppConfig.kt)
        }
    }

    // Một lần kết nối = một "hộp thư": callback của OkHttp bỏ gói vào, bên nhận lấy ra
    private fun connectOnce(url: String): Flow<String> = callbackFlow {
        val request = Request.Builder().url(url).build()
        val ws = client.newWebSocket(request, object : WebSocketListener() {

            // Kết nối xong
            override fun onOpen(webSocket: WebSocket, response: Response) {
                Log.i(TAG, "Đã kết nối $url")
            }

            // Có một gói chữ — chạy trên luồng của OkHttp, như ISR: chỉ đẩy vào hộp rồi thoát
            override fun onMessage(webSocket: WebSocket, text: String) {
                trySend(text)
            }

            // Gateway xin đóng (ví dụ bấm Ctrl+C) → đồng ý đóng
            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                webSocket.close(1000, null)
            }

            // Đã đóng êm → đóng hộp bình thường
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                close()
            }

            // Lỗi (gateway tắt đột ngột, mất mạng, sai địa chỉ) → đóng hộp kèm lỗi.
            // Mọi lỗi đều quy về IOException để vòng ngoài bắt được và nối lại.
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                close(if (t is IOException) t else IOException(t))
            }
        })
        // Giữ hộp mở cho tới khi kết thúc; lúc kết thúc thì huỷ kết nối, không để kết nối mồ côi
        awaitClose { ws.cancel() }
    }

    private companion object {
        const val TAG = "WsTransport"   // nhãn để lọc trong Logcat
    }
}

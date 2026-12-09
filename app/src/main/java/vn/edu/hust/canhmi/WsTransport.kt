package vn.edu.hust.canhmi

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.util.Log
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.emitAll
import kotlinx.coroutines.flow.flow
import okhttp3.Dns
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.io.IOException
import java.net.InetAddress
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

// Tầng Transport: giữ kết nối WebSocket tới gateway, đưa từng gói chữ (JSON) ra dưới dạng Flow.
// Không hiểu nội dung gói — việc đó của Repository (giống CanIf không hiểu nội dung khung CAN).
//
// Chọn đường mạng (09/12/2026): hotspot của Jetson (10.42.0.1) không có Internet, nên Android vẫn để
// 4G làm mạng mặc định → socket mở theo mạng mặc định đi ra 4G, không tới được Jetson.
// Cách sửa: xin Android một mạng Wi-Fi (requestNetwork, KHÔNG đòi có Internet) và mở socket của riêng
// app này trên mạng đó (network.socketFactory). Không dùng bindProcessToNetwork, để phần khác của app
// (nếu có) vẫn đi mạng mặc định. Không có Wi-Fi thì dùng mạng mặc định như trước.
class WsTransport(
    context: Context,
    // Danh sách địa chỉ gateway, thử lần lượt theo nextUrlIndex (GatewayUrls.kt)
    private val urls: List<String> = GATEWAY_URLS,
) {
    init {
        require(urls.isNotEmpty()) { "GATEWAY_URLS rỗng" }
    }

    private val connectivity: ConnectivityManager =
        context.applicationContext.getSystemService(ConnectivityManager::class.java)

    // Một OkHttpClient gốc (giữ tài nguyên mạng); mở kết nối quá 2 s thì coi là lỗi.
    // Đi theo mạng mặc định; bản đi qua Wi-Fi được tạo từ bản này trong clientFor().
    private val baseClient: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(2, TimeUnit.SECONDS)
        .build()

    // Kết nối đang mở; null = chưa có hoặc đã mất.
    // Ghi từ luồng OkHttp, đọc từ luồng chính → @Volatile để luồng nào cũng thấy giá trị mới nhất
    @Volatile
    private var current: WebSocket? = null

    // Mạng mà kết nối đang mở đi qua (null = mạng mặc định)
    @Volatile
    private var currentNetwork: Network? = null

    // Mạng Wi-Fi Android đang cấp cho app; null = không có Wi-Fi → dùng mạng mặc định.
    // Ghi từ luồng của ConnectivityManager → @Volatile
    @Volatile
    private var wifi: Network? = null

    // Android báo Wi-Fi có / mất (chạy trên luồng riêng của ConnectivityManager)
    private val wifiCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) {
            wifi = network
            Log.i(TAG, "Có Wi-Fi: $network")
        }

        override fun onLost(network: Network) {
            if (wifi == network) wifi = null
            Log.i(TAG, "Mất Wi-Fi: $network")
            // Kết nối đang đi qua Wi-Fi này chắc chắn đã chết → huỷ ngay để vòng ngoài nối lại,
            // không đợi TCP tự phát hiện (có thể rất lâu)
            if (currentNetwork == network) current?.cancel()
        }
    }

    // Gửi một gói chữ xuống gateway (lệnh khoá). Trả false nếu chưa có kết nối hoặc OkHttp từ chối
    fun send(text: String): Boolean {
        val ok = current?.send(text) ?: false
        Log.i(TAG, if (ok) "Gửi: $text" else "Không gửi được (chưa kết nối): $text")
        return ok
    }

    // Luồng gói chữ "không bao giờ dứt": mất kết nối thì chờ RECONNECT_DELAY_MS rồi nối lại,
    // địa chỉ lần sau chọn bằng nextUrlIndex. Theo dõi Wi-Fi trong suốt thời gian luồng này chạy.
    fun messages(): Flow<String> = flow {
        val watching = startWifiWatch()
        try {
            var index = 0
            while (true) {
                val url = urls[index]
                val opened = AtomicBoolean(false)  // lần này có mở được kết nối không (ghi từ luồng OkHttp)
                try {
                    emitAll(connectOnce(url, wifi, opened))   // phát hết các gói của lần kết nối này
                    Log.i(TAG, "Kết nối đóng (gateway tắt êm): $url")
                } catch (e: IOException) {
                    // Chỉ bắt lỗi mạng; KHÔNG bắt lỗi huỷ coroutine, để vòng này dừng khi ViewModel bị huỷ
                    Log.w(TAG, "Mất kết nối / không nối được $url: ${e.message}")
                }
                index = nextUrlIndex(index, opened.get(), urls.size)
                delay(RECONNECT_DELAY_MS)          // chờ rồi thử lại (hằng trong AppConfig.kt)
            }
        } finally {
            // ViewModel bị huỷ → trả yêu cầu mạng cho Android
            if (watching) stopWifiWatch()
        }
    }

    // Xin Android mạng Wi-Fi. Bỏ NET_CAPABILITY_INTERNET (NetworkRequest mặc định có) để hotspot
    // không có Internet của Jetson vẫn khớp. Cần quyền CHANGE_NETWORK_STATE (AndroidManifest.xml).
    // Trả false nếu không xin được → cả phiên dùng mạng mặc định.
    private fun startWifiWatch(): Boolean = try {
        val request = NetworkRequest.Builder()
            .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
            .removeCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
            .build()
        connectivity.requestNetwork(request, wifiCallback)
        true
    } catch (e: RuntimeException) {
        // SecurityException (thiếu quyền), hoặc callback đã đăng ký / quá số yêu cầu cho phép
        Log.w(TAG, "Không xin được mạng Wi-Fi, dùng mạng mặc định: ${e.message}")
        false
    }

    private fun stopWifiWatch() {
        try {
            connectivity.unregisterNetworkCallback(wifiCallback)
        } catch (e: IllegalArgumentException) {
            // Callback chưa đăng ký — không có gì để trả
        }
        wifi = null
    }

    // OkHttpClient cho một lần kết nối: có Wi-Fi thì mở socket và tra tên miền trên Wi-Fi đó,
    // không thì dùng bản gốc (mạng mặc định). newBuilder() dùng chung luồng và bộ nhớ đệm với bản gốc.
    private fun clientFor(network: Network?): OkHttpClient =
        if (network == null) baseClient
        else baseClient.newBuilder()
            .socketFactory(network.socketFactory)
            .dns(object : Dns {
                override fun lookup(hostname: String): List<InetAddress> =
                    network.getAllByName(hostname).toList()
            })
            .build()

    // Một lần kết nối = một "hộp thư": callback của OkHttp bỏ gói vào, bên nhận lấy ra
    private fun connectOnce(url: String, network: Network?, opened: AtomicBoolean): Flow<String> =
        callbackFlow {
            val request = Request.Builder().url(url).build()
            val ws = clientFor(network).newWebSocket(request, object : WebSocketListener() {

                // Kết nối xong
                override fun onOpen(webSocket: WebSocket, response: Response) {
                    opened.set(true)
                    currentNetwork = network
                    current = webSocket            // từ giờ send() gửi qua kết nối này
                    Log.i(TAG, "Đã kết nối $url qua ${if (network != null) "Wi-Fi" else "mạng mặc định"}")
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
            awaitClose {
                if (current === ws) {              // kết nối này hết hiệu lực → send() báo false
                    current = null
                    currentNetwork = null
                }
                ws.cancel()
            }
        }

    private companion object {
        const val TAG = "WsTransport"   // nhãn để lọc trong Logcat
    }
}

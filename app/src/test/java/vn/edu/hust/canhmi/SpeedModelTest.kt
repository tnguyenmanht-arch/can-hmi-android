package vn.edu.hust.canhmi

import org.junit.Assert.assertEquals
import org.junit.Test

// Unit test cho hàm thuần nextSpeed — chạy trên máy tính (JVM), không cần điện thoại
// Giá trị mong đợi viết bằng số cụ thể, tính tay từ thiết kế — để test bắt được cả khi hằng số bị đổi nhầm
class SpeedModelTest {

    // Sai số cho phép khi so sánh số thực
    private val eps = 0.001f

    @Test
    fun dap_ga_1_tick_tu_0_len_0_5() {
        // Arrange: xe đứng yên
        val current = 0f
        // Act: tính 1 tick khi đạp ga
        val result = nextSpeed(current, throttle = true, braking = false)
        // Assert: +0,5 km/h
        assertEquals(0.5f, result, eps)
    }

    @Test
    fun phanh_1_tick_tu_60_con_58_5() {
        // Arrange: đang 60 km/h
        val current = 60f
        // Act: phanh 1 tick
        val result = nextSpeed(current, throttle = false, braking = true)
        // Assert
        assertEquals(58.5f, result, eps)
    }

    @Test
    fun tha_troi_1_tick_tu_60_con_59_9() {
        // Tự viết đủ 3 bước Arrange – Act – Assert
        //Arrange: đang 60 km/h
        val current = 60f
        //Act: thả trôi 1 tick
        val result = nextSpeed(current, throttle = false, braking = false)
        //Assert
        assertEquals(59.9f, result, eps)
    }

    @Test
    fun dap_ga_khong_vuot_120() {
        // Arrange: 119,8 km/h — Act: đạp ga 1 tick — Assert: đúng 120, không phải 120,3

        val current = 119.8f

        val result = nextSpeed(current, throttle = true, braking = false)

        assertEquals(120f, result, eps)
    }

    @Test
    fun phanh_khong_xuong_duoi_0() {
        // Arrange: 1 km/h — Act: phanh 1 tick — Assert: đúng 0, không phải -0,5
        val current = 1f

        val result = nextSpeed(current, throttle = false, braking = true)

        assertEquals(0f, result, eps)
    }

    @Test
    fun vua_ga_vua_phanh_thi_phanh_thang() {
        // Arrange: 60 km/h — Act: throttle = true VÀ braking = true — Assert: kết quả như khi chỉ phanh
        val current = 60f

        val result = nextSpeed(current, throttle = true, braking = true)

        assertEquals(58.5f, result, eps)
    }
}
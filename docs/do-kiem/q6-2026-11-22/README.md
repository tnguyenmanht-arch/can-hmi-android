# Số liệu đo Q6 (độ mượt) — 22/11/2026

Kết quả thô của `adb shell dumpsys gfxinfo vn.edu.hust.canhmi`, mỗi file là một lần đo
(đo sau lệnh `reset`, để app chạy 1–2 phút với bộ giả lập). Điện thoại Samsung SM-A576B, màn ngang 2340×1080.
Tiêu chí và bảng tổng hợp: `docs/dacn-co-so-thong-so.md`, mục Q6.

| File | Lần | Bản app | pid |
|---|---|---|---|
| `lan1-debug-ban-dau.txt` | 1 | debug, bản đầu A4 | 22199 |
| `lan3-debug-sua-nhip-nhay.txt` | 3 | debug, sửa nhịp nháy xi-nhan | 24979 |
| `lan4-release.txt` | 4 | release | 26011 |
| `lan5-release-toi-uu.txt` | 5 | release + tối ưu vẽ lại (bản đã commit) | 27326 |

Lần 2 không lưu: điện thoại vẫn chạy tiến trình cũ (pid 22199), chưa phải bản đã sửa.

Cách đọc nhanh: dòng `Total frames rendered`, `Janky frames` (lỡ hạn theo FrameTimeline),
`50th/90th/95th/99th percentile` (thời gian khung), `HISTOGRAM` (số khung theo từng nấc 1 ms).
Tỉ lệ khung chậm (> 16 ms) tính từ `HISTOGRAM`.

Lần đo sau, ghi file dạng UTF-8 (PowerShell `>` mặc định ghi UTF-16):
`adb shell dumpsys gfxinfo vn.edu.hust.canhmi | Out-File -Encoding utf8 gfx.txt`

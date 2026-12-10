# Bộ giả lập mạng ECU + gateway (ĐACN CanHmi)

Bộ giả lập này đóng vai mạng ECU (ECU1 VCU, ECU2 Pedal, ECU3 Body) và Jetson, để làm app Android khi chưa có phần cứng.
Luồng dữ liệu đi giống hệ thật: ECU giả gửi khung CAN mã hoá theo `vehicle.dbc` lên một bus ảo (python-can `virtual`). Gateway đọc bus, giải mã theo DBC rồi gửi JSON qua WebSocket. Kịch bản chỉ điều khiển "thế giới thật" (khoá điện, nút Start K1, chân ga, phanh, cần số, công tắc cửa, nút ECU3), không bao giờ ghi thẳng vào JSON.

```
scenarios.py ──điều khiển──▶ PhysicalInputs (khoá điện, K1, chân ga, cửa, cần số…)
                                   │ ECU đọc như đọc công tắc
ecu_sim.py  ECU1_VCU, ECU2_Pedal ─┐
ecu3_sim.py ECU3_Body ────────────┼─▶ bus CAN ảo ◀─▶ gateway.py ◀─WebSocket JSON─▶ app / test_client.py
                                  └── (mỗi ECU một luồng, một Bus riêng)
```

## 1. Nguồn DBC

| | |
|---|---|
| File | `dbc/vehicle.dbc` (`VERSION "1.0"`, chốt 30/10/2026), **chép nguyên, không sửa** |
| Lấy từ | repo ĐAKS `can-ecu-network`, nhánh `main` (đã merge `feat/dbc-1.0`), `C:\Users\admin\Documents\can-ecu-network\can\vehicle.dbc` |
| Commit sửa DBC gần nhất | `4f34f344d9ddcea299a76997518d424b8b019c51` (2026-10-30, "DBC 1.0: them VcuStatus 0x110, chot comment theo buoc 3.0") |
| HEAD repo ĐAKS lúc chép | `51c84bfd096fcee5ba39fdbb9e2c7f0d8c42acf6` (2026-10-31); file DBC không có thay đổi chưa commit |
| Git blob | `587c1fe49689de8e5a9c3a91fffb3f49fda59db4` (theo `.gitattributes` của ĐAKS: trong git xuống dòng LF; file trên ổ là CRLF) |
| SHA-256 (file đã chép) | `B2945F2F69AF7BD1E9A2477572658127CF019FDAE40E29F7C7D241EBBDA38AE9` |
| Ngày chép | 2026-10-31 |

Bản trước: 0.2-draft (commit `4e6dac6`, chép 2026-10-25). 1.0 so với 0.2: thêm message `VcuStatus` 0x110 và đổi comment, ngoài ra không đổi gì (mục 10).

Khi ĐAKS ra bản DBC mới: chép đè file, cập nhật bảng trên, chạy lại các kịch bản. Code đọc ID, chu kỳ, timeout và bảng `VAL_` từ DBC nên đa số trường hợp không phải sửa code. Phải sửa khi đổi tên tín hiệu, thêm message do ECU giả gửi, hoặc đổi luật ghi trong comment.

Kiểm nhanh xem bản chép còn khớp bản gốc không:
```powershell
(Get-FileHash C:\Users\admin\Documents\can-ecu-network\can\vehicle.dbc).Hash -eq (Get-FileHash dbc\vehicle.dbc).Hash
git -C C:\Users\admin\Documents\can-ecu-network log -1 --format="%h %ad %s" --date=short -- can/vehicle.dbc
```

## 2. Các file

| File | Việc |
|---|---|
| `dbc_util.py` | Đọc DBC (strict), lấy chu kỳ/timeout/kiểu gửi từ thuộc tính `BA_`, đổi giá trị sang JSON, kiểm dải giá trị tín hiệu theo DBC (`range_checked`), kiểm dải ID 0x500–0x5FF, mở bus |
| `timing.py` | Đồng hồ `perf_counter` và event loop chính xác (xem mục 8) |
| `ecu_sim.py` | `PhysicalInputs`, `SimEcu` (lớp cơ sở: lịch gửi theo DBC, chế độ "mất ECU"), `Ecu2Pedal`, `Ecu1Vcu` (mô hình xe + pin, khoá điện/READY, `VcuStatus`, cảnh báo cửa tầng 2) |
| `ecu3_sim.py` | `Ecu3Body`: cửa, xi-nhan, đèn, khoá cửa trung tâm (tự khoá 15/10 km/h), chế độ "im lặng" |
| `gateway.py` | Bus → JSON → WebSocket (0.0.0.0:8765), nhận lệnh từ app, chặn ID ngoài 0x500–0x5FF. Chạy riêng được (dành cho Jetson) |
| `scenarios.py` | Chạy 3 ECU + gateway trong một tiến trình theo kịch bản |
| `test_client.py` | Client WebSocket: in JSON, in phần thay đổi, thống kê, gửi thử lệnh |
| `test_range_check.py` | Unit test kiểm dải DBC (17 test, chỉ dùng `unittest`): `.venv\Scripts\python.exe -m unittest test_range_check -v` |
| `analyze_perf.py` | Phân tích log hiệu năng đường truyền Q9, Q8b của app (và của gateway nếu có), xem mục 12 |
| `clock_offset.py` | Đo lệch đồng hồ điện thoại − Jetson (ssh + adb), bù trôi; gọi qua `analyze_perf.py --measure-offset --ssh` |
| `a6_latency.py` | Trễ bus → app (phần bus → app của Q4, M-03): ghép candump + `gw.csv` + log app theo `seq` |
| `test_clock_offset.py`, `test_a6_tools.py` | Unit test của ba file trên (28 + 25 test, chỉ dùng `unittest`) |
| `test_timing.py` | Unit test giờ hệ thống `timing.wall_ms()` (4 test) |
| `q7_contrast.py` | Q7: tính tương phản chữ/nền từ ảnh chụp màn hình app (`adb screencap` + `uiautomator dump`); test: `test_q7_contrast.py` (9 test) |

## 3. Cài đặt (Windows, PowerShell)

Cần Python 3.12, đã thử với 3.12.0. Venv nằm riêng trong `simulator\.venv`.

```powershell
cd C:\Users\admin\AndroidStudioProjects\can-hmi-android\simulator
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Các lệnh dưới đây gọi thẳng `.venv\Scripts\python.exe`, nên không cần `Activate.ps1` và không vướng Execution Policy.
Khi ghi log ra file (`> log.txt`), thêm `-X utf8` để tiếng Việt không làm Python báo lỗi mã hoá. Nếu chỉ in ra màn hình thì không cần.

## 4. Chạy kịch bản

```powershell
.venv\Scripts\python.exe scenarios.py <kịch_bản> [tuỳ chọn]
```

Mặc định kịch bản lặp lại cho tới khi bấm Ctrl+C. Thêm `--once` để chạy một vòng rồi thoát, hoặc `--duration 30` để tự thoát sau 30 s.
Trừ `khoi_dong`, đầu mỗi vòng runner tự bật khoá điện, đạp phanh + bấm K1 để vào READY (khoảng 0,5 s), nên các kịch bản cũ chạy y như trước DBC 1.0.

| Kịch bản | Lệnh | Một vòng | Diễn biến | App phải thấy |
|---|---|---|---|---|
| `tang_toc_phanh` | `scenarios.py tang_toc_phanh` | ~19 s | P → D, 0 → 60 km/h, giữ 5 s, phanh, về P | Kim tốc độ, vòng tua, số; tự khoá khi qua 15 km/h |
| `mo_cua_khi_chay` | `scenarios.py mo_cua_khi_chay` | ~23 s | Đỗ: mở/đóng DoorFL; chạy 30 km/h: mở DoorFL, rồi thêm DoorRR, đóng cả hai | Đỗ: `DoorWarnLevel` = `Reminder`; chạy: `Warning` (F6). Log có dòng "Tầng 2 – DoorWarnLevel" của ECU1 |
| `mat_ecu` | `scenarios.py mat_ecu --ecu ECU3_Body --lost-s 5` | ~20 s | Chạy 40 km/h, một ECU ngừng gửi `--lost-s` giây rồi gửi lại | Tín hiệu của ECU đó là `null`, `ecu.<tên>` = `"timeout"` → "không có dữ liệu" (F7, Q5). Mất ECU2 → `PedalLost` = 1; mất ECU3 → `BodyLost` = 1, `DoorWarnLevel` = `Unknown` |
| `nhieu_canh_bao` | `scenarios.py nhieu_canh_bao` | ~24 s | Pin 19 % + đèn cốt; 25 km/h mở cửa + xi-nhan trái; chân ga SNA 3 s; mất ECU2 3 s | Nhiều cảnh báo cùng lúc, để thử quy tắc xếp ưu tiên |
| `khoa_mo_khoa` | `scenarios.py khoa_mo_khoa` | 30 s | Xe đỗ; người dùng bấm khoá/mở trên app; mỗi 15 s nút ECU3 đảo trạng thái khoá | `LockState`, `LockSource` (`App`/`Ecu3Button`), `LockCmdResult` |
| `tu_khoa_15kmh` | `scenarios.py tu_khoa_15kmh` | ~36 s | 10 km/h (3 s) → 25 km/h (10 s) → 10 km/h (8 s) → dừng | Tự khoá `AutoSpeed`; bấm Mở lúc 25 km/h → `Rejected`; lúc 10 km/h → `Done` |
| `ecu3_im_lang` | `scenarios.py ecu3_im_lang` | 30 s | 20 s đầu ECU3 bỏ qua mọi `LockCommand`, 10 s sau trả lời bình thường | Bấm khoá → sau 1,0 s (Q8) không thấy `LockCmdCounterEcho` khớp thì báo "khoá không phản hồi" |
| `khoi_dong` | `scenarios.py khoi_dong` | ~34 s | Khoá điện OFF 3 s → ON; vào D đạp ga 50 % (xe đứng yên vì chưa READY); bấm Start không phanh (bị bỏ qua); phanh + Start → READY; đỗ mở DoorFL; chạy 20 km/h cửa vẫn mở; phanh dừng; đóng cửa; mất ECU3 3 s; về P, bấm Start → ra READY; khoá điện OFF | `IgnitionOn`, `ReadyState`; `DoorWarnLevel` Off → `Reminder` → `Warning` (> 3 km/h) → `Reminder` (< 2 km/h) → Off → `Unknown` (mất ECU3, `BodyLost` = 1) → Off |

Tuỳ chọn chung:

| Tuỳ chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--once`, `--duration S` | lặp mãi | Chạy một vòng / tự thoát sau S giây |
| `--ecu NAME` | `ECU2_Pedal` | ECU bị mất trong `mat_ecu` (`ECU1_VCU`, `ECU2_Pedal`, `ECU3_Body`) |
| `--lost-s S` | 5 | Thời gian mất ECU trong `mat_ecu` |
| `--soc P` | 80 | % pin lúc đầu |
| `--ecu3-im-lang` | tắt | ECU3 bỏ qua LockCommand trong suốt mọi kịch bản |
| `--port`, `--host` | 8765, 0.0.0.0 | Cổng và địa chỉ WebSocket |
| `--period-ms` | 50 | Chu kỳ gửi ảnh chụp |
| `-v` | tắt | Log DEBUG |

Mỗi 10 s gateway in một dòng `Thống kê`: số khung nhận, số gói đã gửi, lệnh nhận/chặn, trạng thái ECU, và **khe lớn nhất** giữa hai khung của từng message. Dùng số khe để phân biệt timeout thật với timeout do máy chậm.

## 5. Kiểm bằng `test_client.py` (không cần app)

Mở terminal thứ hai trong khi `scenarios.py` đang chạy:

```powershell
.venv\Scripts\python.exe test_client.py                      # in mọi gói (20 gói/s)
.venv\Scripts\python.exe test_client.py --changes            # chỉ in tín hiệu đổi, dễ đọc
.venv\Scripts\python.exe test_client.py --count 200 --summary   # thống kê gói/s, mất gói, trễ
.venv\Scripts\python.exe test_client.py --changes --send lock --send unlock --send-at 2 --send-gap 3
.venv\Scripts\python.exe test_client.py --raw '{\"version\":1,\"cmd\":\"Pedal\",\"value\":\"lock\",\"cmd_seq\":1}'
```
Lệnh `--raw` cuối gửi một lệnh nhắm vào ID 0x080. Gateway phải ghi log `CHẶN lệnh … ngoài dải 0x500–0x5FF`.
Các tuỳ chọn khác: `--url ws://IP:8765`, `--wait 10` (chờ gateway lên), `--pretty`, `--every K`, `--cmd-seq N`.

## 6. Cho điện thoại kết nối

**Cách A: qua Wi-Fi (giống lúc dùng Jetson)**
1. Laptop và điện thoại vào **cùng một mạng Wi-Fi** (hoặc laptop bắt hotspot của điện thoại).
2. Lấy IP của laptop: dòng log `WebSocket đang nghe … IP máy này: 192.168.x.y`, hoặc chạy `ipconfig` (xem mục "Wireless LAN adapter Wi-Fi", IPv4 Address).
3. Mở cổng 8765 trên Windows Firewall bằng PowerShell **chạy quyền Administrator**, chỉ cần làm một lần:
   ```powershell
   New-NetFirewallRule -DisplayName "CanHmi simulator 8765" -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Private
   ```
   Mạng Wi-Fi phải ở chế độ **Private**. Xem bằng `Get-NetConnectionProfile`; nếu đang Public thì đổi bằng
   `Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private` (Administrator).
   Lần đầu chạy, Windows có thể hiện hộp thoại cho `python.exe`: chọn cho phép trên mạng Private.
   Gỡ luật khi không cần nữa: `Remove-NetFirewallRule -DisplayName "CanHmi simulator 8765"`.
4. Trong app, thêm `"ws://192.168.x.y:8765"` vào `GATEWAY_URLS` (`app/.../AppConfig.kt`) và IP đó vào `network_security_config.xml`.

**Cách B: qua cáp USB (không cần Wi-Fi hay firewall)**
`adb reverse tcp:8765 tcp:8765` chuyển cổng 8765 trên điện thoại về laptop. Sau đó thêm `"ws://127.0.0.1:8765"` vào `GATEWAY_URLS` (127.0.0.1 đã có trong `network_security_config.xml`).
Lệnh này chỉ chuyển cổng, không cài gì lên máy. Mỗi lần cắm lại cáp phải chạy lại.

**Máy ảo Android:** dùng `ws://10.0.2.2:8765` (10.0.2.2 là laptop nhìn từ máy ảo).

Ghi chú cho phía app (không thuộc thư mục này): app cần quyền `INTERNET`. `ws://` là kết nối không mã hoá; Android 9 trở lên chặn cleartext theo mặc định và OkHttp tuân theo chặn này, nên app cần `network_security_config` cho phép cleartext tới IP dùng khi phát triển. Từ 09/12/2026 app còn có `ACCESS_NETWORK_STATE`, `CHANGE_NETWORK_STATE` và mở socket trên mạng Wi-Fi (kể cả Wi-Fi không có Internet như hotspot Jetson), xem `docs/spec-goi-tin.md` mục 2.

## 7. Gói tin (đúng như gateway đang gửi)

Gateway → app, theo CLAUDE.md mục 4, `version` 1. Ba gói dưới đây lấy từ kịch bản `khoi_dong` (DBC 1.0).

Đỗ, cửa mở (`Reminder`):
```json
{"version":1,"seq":205,"t_gw_ms":1793458983374,
 "signals":{"AccelPedal_pct":0.0,"Brake":0,"Gear":"D","VehicleSpeed":0.0,"MotorRpm":0,"GearActual":"D",
            "IgnitionOn":1,"ReadyState":1,"PedalLost":0,"BodyLost":0,"DoorWarnLevel":"Reminder",
            "DoorFL":1,"DoorFR":0,"DoorRL":0,"DoorRR":0,"TurnLeft":0,"TurnRight":0,"Headlight":"Off",
            "LockState":"Unlocked","LockSource":"SNA","LockCmdCounterEcho":"SNA","LockCmdResult":"SNA",
            "Soc_pct":80.0,"BattVoltage":390.0,"LowBattWarn":0},
 "ecu":{"ECU1_VCU":"ok","ECU2_Pedal":"ok","ECU3_Body":"ok"}}
```
Chạy 15 km/h, cửa mở (`Warning`; cùng gói này ECU3 vừa tự khoá):
```json
{"version":1,"seq":309,"t_gw_ms":1793458988482,
 "signals":{"AccelPedal_pct":36.5,"Brake":0,"Gear":"D","VehicleSpeed":15.02,"MotorRpm":1202,"GearActual":"D",
            "IgnitionOn":1,"ReadyState":1,"PedalLost":0,"BodyLost":0,"DoorWarnLevel":"Warning",
            "DoorFL":1,"DoorFR":0,"DoorRL":0,"DoorRR":0,"TurnLeft":0,"TurnRight":0,"Headlight":"Off",
            "LockState":"Locked","LockSource":"AutoSpeed","LockCmdCounterEcho":"SNA","LockCmdResult":"SNA",
            "Soc_pct":80.0,"BattVoltage":390.0,"LowBattWarn":0},
 "ecu":{"ECU1_VCU":"ok","ECU2_Pedal":"ok","ECU3_Body":"ok"}}
```
Mất ECU3 (gateway: tín hiệu ECU3 = `null`; VCU: `BodyLost` = 1, `DoorWarnLevel` = `Unknown`):
```json
{"version":1,"seq":537,"t_gw_ms":1793458999680,
 "signals":{"AccelPedal_pct":0.0,"Brake":1,"Gear":"D","VehicleSpeed":0.0,"MotorRpm":0,"GearActual":"D",
            "IgnitionOn":1,"ReadyState":1,"PedalLost":0,"BodyLost":1,"DoorWarnLevel":"Unknown",
            "DoorFL":null,"DoorFR":null,"DoorRL":null,"DoorRR":null,"TurnLeft":null,"TurnRight":null,"Headlight":null,
            "LockState":null,"LockSource":null,"LockCmdCounterEcho":null,"LockCmdResult":null,
            "Soc_pct":80.0,"BattVoltage":389.9,"LowBattWarn":0},
 "ecu":{"ECU1_VCU":"ok","ECU2_Pedal":"ok","ECU3_Body":"timeout"}}
```
- `signals` gồm mọi tín hiệu có `JETSON_GW` trong danh sách nhận của DBC. Tên giữ đúng như DBC.
- Giá trị có trong bảng `VAL_` được gửi bằng **tên** đúng như DBC viết: `"D"`, `"Locked"`, `"LowBeam"`, `"Rejected"`… Giá trị SNA được gửi là chuỗi `"SNA"`. Giá trị số được làm tròn theo hệ số scale.
- Từ 09/12/2026 gateway kiểm dải DBC: giá trị số ngoài `[min, max]` (vd. ga thô 220 = 110,0 %) và số không có tên ở tín hiệu liệt kê (vd. `Gear` thô 5) cũng gửi `"SNA"`. Biên min/max vẫn là hợp lệ. Mỗi lần một tín hiệu bắt đầu / hết ngoài dải, log có một dòng; dòng `Thống kê` có thêm `out_of_range`. Chi tiết: `docs/spec-goi-tin.md` mục 5.
- Khi message quá `GenMsgTimeoutTime`, hoặc chưa nhận lần nào, mọi tín hiệu của message đó là `null` và `ecu.<nút gửi>` = `"timeout"`.
- `seq` tăng 1 mỗi gói và bắt đầu lại từ 1 mỗi lần gateway khởi động. `t_gw_ms` là epoch ms theo đồng hồ của gateway.
- Ảnh chụp được gửi mỗi 50 ms. Ngoài ra gateway gửi thêm một gói **ngay lập tức** khi một trong các thứ sau đổi: tín hiệu thuộc `ALERT_SIGNALS` (cửa, xi-nhan, đèn pha, pin yếu, `LockState`, `LockCmdResult`, `LockCmdCounterEcho`, và từ DBC 1.0 thêm `IgnitionOn`, `ReadyState`, `PedalLost`, `BodyLost`, `DoorWarnLevel`), trạng thái `ecu`, hoặc tập tín hiệu đang `null`/`"SNA"`.

App → gateway:
```json
{"version":1,"cmd":"LockCommand","value":"unlock","cmd_seq":41}
```
- Gateway đổi gói này thành khung 0x500: `LockReq` = `Lock`/`Unlock`, `LockCmdCounter` = `cmd_seq % 15` (bộ đếm 4 bit, 15 = SNA).
  Vì vậy ECU3 trả lại `LockCmdCounterEcho` = `cmd_seq % 15`. Ví dụ `cmd_seq` 41 → echo 11.
- Gateway chặn và ghi log mọi lệnh có JSON hỏng, `version` ≠ 1, `cmd` không có trong DBC, ID ngoài 0x500–0x5FF, message không do `JETSON_GW` gửi, lệnh chưa có ánh xạ, hoặc tham số sai. Ngay trước `bus.send` còn một chốt kiểm dải ID nữa. Gateway **không gửi trả** thông báo lỗi cho app, vì hợp đồng gói tin chưa có loại gói đó.

## 8. Lưu ý về thời gian trên Windows

Trên Python 3.12/Windows, `time.monotonic()` (cũng là đồng hồ của asyncio) có bước 15,6 ms. Khi chạy thử thì đo được: `asyncio.sleep(5 ms)` trả về ngay nên vòng lặp quay rỗng và giữ GIL, làm các luồng ECU bị bỏ đói tới 100–265 ms. Hậu quả là gateway báo timeout giả cho message có timeout 100 ms. `timing.py` sửa bằng cách cho mọi mốc thời gian và event loop dùng `perf_counter`. Sau khi sửa, chạy 7 kịch bản song song thì khe lớn nhất của message chu kỳ 20 ms là ≤ 53 ms, và không có timeout giả. Với DBC 1.0 (2026-10-31), chạy 8 kịch bản song song 40 s: khe lớn nhất ≤ 64 ms cho message chu kỳ 20 ms (timeout 100 ms), ≤ 134 ms cho message chu kỳ 100 ms (timeout 500 ms), không có timeout giả.
Do bước timer của Windows, khoảng cách giữa hai gói WebSocket dao động 0–68 ms quanh trung vị 50 ms. Trên Linux (Jetson) đồng hồ mịn hơn nhiều.

## 9. Chuyển gateway lên Jetson

Chép `gateway.py`, `dbc_util.py`, `timing.py`, `dbc/vehicle.dbc`, `requirements.txt`. Gateway không cần các file ECU giả.
```bash
sudo ip link set can0 up type can bitrate 500000
python3 -m venv .venv && .venv/bin/pip install -r requirements-jetson.txt
.venv/bin/python gateway.py --interface socketcan --channel can0
```
Trên Jetson dùng `requirements-jetson.txt`, không dùng `requirements.txt`: JetPack có Python 3.10.12, `websockets` 17.x cần Python mới hơn nên file này ghim `websockets==16.1.1` (các gói khác giữ nguyên; đã chạy với bus CAN thật 2026-12-08).
(`scenarios.py` chỉ chạy được với bus ảo. Bus `virtual` của python-can chỉ nối các Bus trong cùng một tiến trình, nên trên laptop gateway phải chạy chung tiến trình với ECU giả.)

### Tự chạy khi khởi động (systemd, 08/12/2026)

Có hai dịch vụ systemd, file nằm ở `simulator/jetson/` (bản đang chạy trên Jetson chưa có hai dòng `time-sync.target` thêm ngày 10/12, sẽ chép sau buổi đo A6):
- `can0.service`: nạp module `can`, `can_raw`, `mttcan` rồi bật `can0` ở 500 kbit/s (`berr-reporting on`). Loại oneshot.
- `can-gateway.service`: chạy `gateway.py --interface socketcan --channel can0` bằng user `nmt`, thư mục `/home/nmt/can-hmi-gateway`, dùng `.venv` ở trên. Cần `can0.service` (`Requires=` + `After=`). Nếu gateway chết thì sau 2 s tự chạy lại (`Restart=on-failure`).

Cài trên Jetson (chép thư mục `jetson/` sang trước):
```bash
sudo cp jetson/can0.service jetson/can-gateway.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now can0.service can-gateway.service
```
Thắng đã kiểm bằng reboot lúc 22:14 ngày 08/12/2026: can0 lên và gateway chạy mà không cần bật tay.

Lệnh hay dùng:
```bash
journalctl -u can-gateway -f             # xem log trực tiếp
sudo systemctl restart can-gateway       # chạy lại gateway (ví dụ sau khi chép gateway.py mới)
sudo systemctl stop can-gateway          # dừng tới lần khởi động sau
sudo systemctl disable can-gateway       # bỏ tự chạy (thêm --now để dừng luôn)
systemctl status can0 can-gateway        # trạng thái hai dịch vụ
```
Nếu sửa file `.service` thì phải `sudo systemctl daemon-reload` rồi mới restart.

**Log giờ nằm trong journal** (`journalctl -u can-gateway`), không còn ghi vào `gateway.log` như khi bật tay bằng `nohup`. `gateway.log` cũ (nếu còn) không được cập nhật nữa.

### Wi-Fi hotspot của Jetson (09/12/2026)

Để demo không cần router: Jetson tự phát Wi-Fi, điện thoại nối thẳng vào.
- Kết nối NetworkManager tên **`hmi-hotspot`**, SSID **`CanHmi-Jetson`**, `autoconnect no`: khởi động **không** tự bật, Jetson vẫn vào Wi-Fi nhà như thường (`192.168.1.8`) nên vẫn SSH được.
- Khi bật, Jetson là **`10.42.0.1`** (chế độ chia sẻ của NetworkManager). Gateway nghe `0.0.0.0:8765` nên không phải sửa gì; app có sẵn `ws://10.42.0.1:8765` trong `GATEWAY_URLS`.
- Bật hotspot thì Jetson rời Wi-Fi nhà, SSH qua `192.168.1.8` mất. Khi thử nên bật kèm **hẹn giờ tự tắt**; tắt xong Jetson tự về Wi-Fi nhà (TTTB).

**Thử, tự tắt sau 300 s** (gõ qua ssh; đã chạy 09/12 lúc 22:47 và 23:10, cả hai lần tự tắt và Jetson về TTTB):
```bash
sudo -v; sudo nohup sh -c 'nmcli con up hmi-hotspot; sleep 300; nmcli con down hmi-hotspot' > /tmp/hotspot-test.log 2>&1 &
```
`sudo -v` hỏi mật khẩu trước, vì lệnh sau chạy nền nên không hỏi được. Cả ba lệnh nằm trong một `sh -c` chạy nền nên vẫn chạy tiếp tới lúc tắt dù SSH đã rớt. Muốn lâu hơn thì đổi `300` (giây).

**Demo** (bật tới khi tắt tay, gõ trên Jetson; qua ssh thì thêm `sudo`):
```bash
nmcli con up hmi-hotspot
nmcli con down hmi-hotspot
```

**Tạo lại profile** (chỉ khi mất, ví dụ cài lại Jetson). Thay `<MAT_KHAU>` lúc gõ, không ghi mật khẩu thật vào repo:
```bash
sudo nmcli con add type wifi ifname wlP1p1s0 con-name hmi-hotspot autoconnect no ssid CanHmi-Jetson \
  802-11-wireless.mode ap 802-11-wireless.band bg 802-11-wireless.channel 6 \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk '<MAT_KHAU>' \
  ipv4.method shared ipv6.method disabled
```
(Viết lại theo cấu hình profile đang có trên Jetson, đọc ngày 10/12; lệnh này chưa chạy thử.)

**Lưu ý 4G trên điện thoại.** Hotspot không có Internet nên Android giữ 4G làm mạng mặc định (có thể hiện "Wi-Fi không có Internet": chọn giữ kết nối). Từ bản app `092ed9c` (09/12), app tự mở kết nối qua Wi-Fi nên **không cần tắt 4G**; trình duyệt và app khác vẫn đi 4G (muốn mở `http://10.42.0.1…` bằng trình duyệt thì phải tắt 4G). Bản app cũ hơn phải tắt 4G. Đã thử 09/12: xem `docs/spec-goi-tin.md` mục 2.

## 10. VcuStatus 0x110 (DBC 1.0) và các chỗ TẠM

Logic ECU1 giả theo `CM_ SG_ 272` của DBC và `docs/can-network-architecture.md` (ĐAKS):

| Tín hiệu | Cài đặt |
|---|---|
| `IgnitionOn` | `PhysicalInputs.ignition`, chống dội: mức mới phải giữ ≥ 50 ms |
| `ReadyState` | Vào khi khoá điện ON + `Brake` = 1 (lấy từ khung `Pedal`) + sườn nhấn K1 (`PhysicalInputs.start_button`). Ra khi khoá điện OFF, hoặc bấm K1 lúc < 1 km/h. Chưa READY thì ga = 0 |
| `PedalLost` | Không nhận `Pedal` quá 100 ms (timeout DBC); ga = 0 |
| `BodyLost` | Không nhận `BodyStatus` quá 500 ms (timeout DBC) |
| `DoorWarnLevel` | `Unknown` nếu `BodyLost`; `Warning` nếu cửa mở và > 3 km/h, giữ tới khi < 2 km/h; `Reminder` nếu cửa mở + khoá điện ON; còn lại `Off` |

Chỗ DBC/tài liệu chưa nói rõ: đã chọn cách đơn giản nhất, đánh dấu `TẠM — chờ ĐAKS chốt` trong `ecu_sim.py`:
1. Từ lúc khởi động mà chưa nhận khung nào thì tính là mất (`PedalLost`/`BodyLost` = 1). Vì vậy lúc mới chạy có thể thấy `Unknown` trong vài chục ms.
2. `Unknown` được ưu tiên trên mọi mức, kể cả khi khoá điện OFF.
3. `Warning` không xét khoá điện (DBC chỉ ghi "cửa mở và > 3 km/h"). `Reminder` thì cần khoá điện ON.
4. Đổi số không phụ thuộc READY: chưa READY vẫn vào được D, nhưng ga không có tác dụng.
5. Bấm K1 mà không đủ điều kiện (chưa đạp phanh, hoặc đang ≥ 1 km/h) thì bỏ qua, chỉ ghi log.
6. Khoá điện OFF thì VCU vẫn gửi mọi khung (`VehSpeed`, `VcuStatus`, `Battery`); ECU2/ECU3 không phụ thuộc khoá điện.
7. VCU không bao giờ gửi `DoorWarnLevel` = `SNA`.

## 11. Giới hạn đã biết

- Mô hình xe chỉ để số liệu trông hợp lý (ga 100 % ≈ 3 m/s², 150 km/h ↔ 12000 rpm, pin 350–400 V theo SOC (BattVoltage = 350 + 0,5·SOC, khớp ECU1), pin tụt nhanh cố ý). Không phải mô hình xe thật.
- ECU3 không dùng `LockState = Fault`. DBC 1.0 ghi giá trị này "để dành", vì bản cơ cấu khoá bằng LED chưa phát hiện được lỗi.
- Tự khoá (DBC 1.0): một lần khi tốc độ vượt lên trên 15 km/h, chỉ tự khoá lại sau khi xuống dưới 10 km/h. Như vậy, nếu bấm nút ECU3 để mở khi xe đang chạy thì xe không bị khoá lại cho tới khi đã chậm dưới 10 km/h rồi lại vượt 15 km/h.
- Không giả lập các chi tiết phía phần cứng ECU2: đọc cần số ổn định ≥ 20 ms, `Gear` SNA khi không có chân nào hoặc hai chân cùng lúc, ngưỡng ADC 5–95 % cho `AccelPedal_pct` SNA. Kịch bản bật SNA chân ga trực tiếp bằng `accel_sna`.
- Comment `LockCmdCounterEcho` trong DBC 1.0 vẫn ghi "quá 500 ms… báo khoá không phản hồi", còn Q8 hiện hành của ĐACN là 1,0 s. App theo Q8.
- Chưa có E2E (counter/CRC) trên khung, vì DBC 1.0 chỉ để dành byte 6–7 của `Pedal`.

## 12. Đo hiệu năng đường truyền (Q9)

Định nghĩa và ngưỡng: `docs/dacn-co-so-thong-so.md`, mục Q9 (ITU-T Y.1541 lớp 0).

1. Chạy giả lập kèm log gateway (thêm `--perf-log`, chạy được với mọi kịch bản; trên Jetson dùng `gateway.py` với cùng tuỳ chọn):
   ```
   .venv\Scripts\python.exe scenarios.py khoa_mo_khoa --perf-log gw.csv
   ```
2. Mở app. App tự ghi log mỗi lần mở (hằng `PERF_LOG_ENABLED` trong `PerfLog.kt`); đường dẫn file in ở Logcat, tag `PerfLog`.
3. Đo đủ: ≥ 10 000 gói (khoảng 8–9 phút) cho Q9a/Q9b; ≥ 50 lần bấm khoá/mở cho Q9d.
4. Để app mở thêm ít nhất 5 s cho nó ghi nốt log (ghi theo lô 50 dòng; trên Android 12+ nút Back không ép ghi), rồi lấy file về:
   ```
   adb pull /sdcard/Android/data/vn.edu.hust.canhmi/files/perf/
   ```
5. (Tuỳ chọn, cho Q9c) đo lệch đồng hồ điện thoại − máy tính khi điện thoại còn cắm cáp:
   ```
   .venv\Scripts\python.exe analyze_perf.py --measure-offset
   ```
6. Phân tích:
   ```
   .venv\Scripts\python.exe analyze_perf.py perf\perf_20261114_101500.csv --gw gw.csv --offset-ms 37 --report ket_qua_q9.md
   ```
   Thêm `--plot hinh` để vẽ biểu đồ (cần `pip install matplotlib`, chưa có trong `requirements.txt`).

Ghi chú:
- `t_gw_ms` giờ lấy từ `timing.wall_ms()` (mịn dưới 1 ms). `time.time()` của Python 3.12 trên Windows nhảy bước khoảng 15,6 ms, làm sai phép đo dao động trễ.
- Q9b không cần đồng bộ đồng hồ: lệch cố định giữa hai máy tự triệt tiêu, trôi đồng hồ được bù tuyến tính.
- Q9c cần lệch đồng hồ. `--measure-offset` dùng `adb shell date +%s%3N`; điện thoại không hỗ trợ thì đồng bộ cả hai máy với cùng một máy chủ NTP và ghi sai số đồng bộ vào báo cáo.
- **Gateway chạy trên Jetson:** lệch phải tính so với Jetson, đo trước và sau lượt:
  `analyze_perf.py --measure-offset --ssh nmt@192.168.1.8 --save truoc.json`, rồi phân tích với `--offset-file truoc.json sau.json`. Các bước đầy đủ: `docs/do-kiem/a6-runbook.md`.
- **Không đo Q9c với gateway chạy bằng dịch vụ khi Jetson còn `timing.py` cũ:** bản đó lấy giờ một lần lúc khởi động, khi NTP chưa đồng bộ, nên `t_gw_ms` có thể sai hàng giờ (log 09/12: sai 17,2 giờ). Chạy tay sau khi Jetson đã đồng bộ giờ. Đã sửa trong repo ngày 10/12 (`wall_ms()` trên Linux hỏi thẳng giờ hệ thống), **chưa chép lên Jetson**.
- **Log có đổi mạng giữa chừng:** `--list-segments` xem các đoạn kết nối, `--segments 1` để chỉ tính đoạn cần. Không chọn thì Q9b vẫn đúng (tính riêng từng đoạn) nhưng các số khác trộn nhiều mạng.
- Đã chạy thử trên Linux với client giả đóng vai app (80 s, 52 lệnh): mọi chỉ số tính ra hợp lý. Đã chạy thử với app thật 14/11/2026; buổi đo chính thức (A6) chưa làm.

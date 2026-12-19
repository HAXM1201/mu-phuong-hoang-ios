# MU Phượng Hoàng — iOS Auto-Builder (.ipa via GitHub Actions)

Kho chứa nhẹ (~800 KB) tự động biên dịch file **`.ipa` (`ios-arm64`)** cho iPhone/iPad bằng máy Mac ảo miễn phí (`macos-15`) của GitHub Actions, đồng bộ 100% tính năng với bản Android **v4.3**:

- Giao diện kết hợp **Cổ Điển × Hiện Đại** + Việt hóa 100% (Gói A)
- Bảng **Cài Đặt Auto** chuyên sâu (Kỹ năng đánh, 3 ô Buff, Phạm vi, Nhặt đồ Ex/Ngọc/Thần)
- Khung **Chat cảm ứng lớn** góc trái dưới + Bàn phím nhập chữ iOS nền tối (`IosTextFieldControl`)
- Giữ nguyên Skill sau Reset và dùng ngay ở **Lv 1**
- Kết nối thẳng máy chủ `muphuonghoang.site:44406`, chống tắt màn hình (`IdleTimerDisabled = true`), giữ kết nối `0x0E Ping` + `SO_KEEPALIVE`

## Cách chạy build ra file `.ipa`
1. Đẩy thư mục này lên 1 repository GitHub (Private hoặc Public).
2. Vào tab **Actions ➔ Build MU Phuong Hoang iOS (.ipa)** (tự động chạy ngay sau khi push, hoặc bấm **Run workflow**).
3. Chờ ~6–8 phút ➔ tải file **`MuPhuongHoang-v4.3.ipa`** ngay trong mục **Artifacts**.
4. *(Tùy chọn)* Thêm Secret `VPS_SSH_KEY` trong `Settings ➔ Secrets and variables ➔ Actions` để tự đẩy file `.ipa` lên `https://muphuonghoang.site/downloads/MuOnline-iOS.ipa`.

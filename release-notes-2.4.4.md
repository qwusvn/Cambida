# Cambida 2.4.4

- Rút gọn nội dung và nhãn trên trang quản trị, đăng nhập, danh sách bàn, xem trực tiếp, xem lại, cắt video và thống kê.
- Sửa luồng đăng ký hai chiều: khi subdomain chưa được tạo trên ControlHub, máy vẫn đăng ký và chờ quản trị viên gán quán thay vì lặp lỗi claim vô hạn.
- Kiểm tra subdomain được gán trước khi lưu Token; không chuyển luồng với lỗi xác thực, xung đột, máy chủ hoặc mất mạng.
- Giữ nguyên cấu hình camera, cổng web, dữ liệu video, tài khoản và thông tin nhận dạng máy khi cập nhật.

## Cài đặt / cập nhật

- Tải gói đầy đủ `2.4.4.zip`, không dùng gói delta.
- Có thể cập nhật bằng mục cập nhật GitHub trong Cambida hoặc giải nén đè vào thư mục cài đặt hiện có theo hướng dẫn.
- Gói phát hành không chứa cấu hình quán, cơ sở dữ liệu, video hoặc Tunnel Token riêng của máy.
- Luồng đăng ký vẫn yêu cầu quản trị viên tạo/gán đúng quán trên ControlHub; không tự cấp tên miền từ yêu cầu chưa được duyệt.

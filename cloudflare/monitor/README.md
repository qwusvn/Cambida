# Giám sát Cambida từ Cloudflare

Worker chạy mỗi phút, kiểm tra `/api/ping` qua HTTPS từ bên ngoài máy chủ. Sau **3 lần lỗi liên tiếp** mới gửi cảnh báo; sau **2 lần thành công liên tiếp** gửi báo phục hồi nếu đã gửi báo mất kết nối. Timeout, lỗi HTTP, chuyển hướng hoặc phản hồi không đúng định dạng Cambida đều tính là không truy cập được qua Cloudflare; phép đo không phân biệt mất điện, mất mạng, lỗi tunnel hay tiến trình bị treo. Không gửi thông báo mỗi phút khi trạng thái không đổi. Mỗi hostname có Durable Object lưu trạng thái riêng. Nếu Telegram từ chối/lỗi, lượt Cron báo thất bại và lượt sau thử lại nếu sự cố vẫn còn. Nếu Telegram thực ra đã nhận nhưng Worker không nhận được phản hồi, tin nhắn thử lại có thể bị trùng.

## Thiết lập khi triển khai

- Dùng dự án Wrangler trong thư mục này; không cần tạo HTTP route công khai. Worker chỉ giám sát các hostname Cambida được khai báo của `hhan24.org`, tối đa 25 site/Worker. Không dùng URL trang quản trị ControlHub hoặc hostname MCP thay cho hostname Cambida.
- Khai báo `MONITOR_SITES` dưới dạng JSON array trong secret của Worker. Ví dụ cấu trúc (chat ID minh họa, không có token): `[{"hostname":"techcue.hhan24.org","name":"Tech Cue","chatId":"-1001234567890"}]`. Có thể thêm `threadId` dạng số nếu dùng chủ đề trong nhóm.
- Đặt `TELEGRAM_BOT_TOKEN` bằng Cloudflare Worker Secret, không lưu token trong git hoặc `wrangler.toml`. Bot phải có quyền gửi tin nhắn vào từng chat/topic đã khai báo. Worker dùng một bot; bản Cambida ở máy chủ vẫn dùng cấu hình Telegram hiện có cho cảnh báo camera.
- Triển khai với Wrangler (`wrangler deploy`) sau khi cấu hình môi trường; có thể đặt secrets bằng dashboard hoặc `wrangler secret put`. Nếu cần tạo Worker trước khi đặt secrets, các lượt Cron chưa cấu hình sẽ báo lỗi mà không gửi tin. Cloudflare có thể mất thời gian để áp dụng lịch mới.
- Nghiệm thu trên một site thử nghiệm: kiểm tra `/api/ping` trả JSON Cambida qua HTTPS; mô phỏng 3 lần không truy cập được và 2 lần phục hồi; xác nhận đúng chat, không gửi trùng khi trạng thái giữ nguyên. Không ngắt tunnel hay camera thật để thử khi chưa được duyệt.

## Cảnh báo camera trong bản Cambida mới

Cambida kiểm tra trạng thái mỗi 30 giây và gom camera theo loại vào một tin. Ví dụ: `Cam 1,2 mất kết nối`. Lỗi ghi không xác định do mạng được ghi là `Cam … không ghi được video`. Không báo lặp khi sự cố đang diễn ra; chỉ báo phục hồi khi đã ghi xong clip mới. Phạm vi là camera đang bật và được Cambida ghi trực tiếp, không bao gồm camera chỉ phát lại từ đầu ghi. Watchdog vẫn tự phục hồi worker độc lập với việc gửi tin.

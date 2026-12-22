## Cambida 2.4.5

- Gom cảnh báo camera theo đợt, ví dụ `Cam 1,2 mất kết nối`; không gửi lặp khi cùng sự cố còn diễn ra.
- Chỉ báo camera phục hồi khi đã ghi xong clip mới, không báo sớm lúc worker vừa khởi động lại.
- Cloudflare giám sát `/api/ping` từ bên ngoài và gửi Telegram khi không truy cập được máy chủ hoặc khi kết nối đã phục hồi. Bộ giám sát Worker được triển khai riêng khỏi ZIP Cambida.

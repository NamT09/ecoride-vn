# FuelWise Việt Nam — Vietnam Fuel Calculator

Ứng dụng web tính tiền xăng theo hai chiều, theo dõi lịch sử giá tham chiếu và tùy chọn nhận cảnh báo Telegram. Frontend tĩnh được phục vụ từ root; backend FastAPI chạy dưới `/api` trên Vercel.

## Cấu trúc

```text
├── api/index.py
├── index.html
├── app.js
├── style.css
├── manifest.webmanifest
├── public/                 # Bản frontend đồng bộ để tương thích
├── .env.example
├── requirements.txt
└── vercel.json
```

## Chức năng

- Tính số lít từ số tiền và tính tiền từ số lít.
- Mức tiền nhanh: 20.000đ, 50.000đ, 100.000đ, 200.000đ, 300.000đ, 500.000đ.
- Lịch sử giá E5 RON92 và E10 RON95-III từ dữ liệu đã lưu trong PostgreSQL.
- Thống kê giá gần nhất và so sánh với kỳ trước.
- Lưu 5 phép tính gần đây trên trình duyệt (localStorage).
- Dark mode lưu theo thiết bị.
- Cảnh báo Telegram tùy chọn khi giá được cập nhật và có thay đổi.

## Vercel deployment

Import repository vào Vercel, giữ Root Directory mặc định. Frontend nằm ở root (`index.html`, `app.js`, `style.css`); FastAPI nằm trong `api/index.py`.

Environment Variables:

- `DATABASE_URL`: PostgreSQL connection string.
- `CRON_SECRET`: secret ngẫu nhiên dùng bảo vệ endpoint Cron.
- `TELEGRAM_BOT_TOKEN`: token BotFather cấp (tùy chọn).
- `TELEGRAM_CHAT_ID`: chat ID nhận cảnh báo (tùy chọn).

Không commit các secret lên GitHub.

## PostgreSQL

Khi API chạy lần đầu, ứng dụng tự tạo bảng `fuel_prices`. Mỗi kỳ giá được lưu theo `code` và `effective_at`; dữ liệu lịch sử sẽ tăng dần theo các lần cập nhật giá thành công. Nếu nguồn Bộ Công Thương lỗi, giá đã xác nhận trước đó vẫn được giữ.

## API

- `GET /api/health`
- `GET /api/prices`
- `GET /api/prices/{code}`
- `GET /api/history?limit=500`
- `GET /api/history?code=E5_RON92&limit=100`
- `GET /api/cron/update-prices` (Vercel Cron)
- `POST /api/cron/update-prices` (kiểm tra thủ công)

`/api/history` trả bản ghi theo thứ tự thời gian tăng dần để biểu đồ vẽ chính xác. Nếu database trước đây chỉ có một vài kỳ giá, biểu đồ không thể tự tạo lại dữ liệu cũ chưa từng được lưu.

## Telegram

1. Tạo bot bằng BotFather và lấy token.
2. Mở cuộc trò chuyện với bot, nhấn Start.
3. Lấy Chat ID của cuộc trò chuyện (có thể dùng `getUpdates` của Telegram Bot API).
4. Thêm `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` vào Vercel Environment Variables.
5. Redeploy.

Khi lần cập nhật mới có giá khác kỳ đã lưu trước đó, backend gửi một thông báo. Lỗi Telegram không làm hỏng việc lưu giá. Cấu hình hiện tại gửi tới một chat quản trị đã định trước, chưa phải hệ thống đăng ký nhiều người dùng.

## Cron

`vercel.json` hiện cấu hình lịch chạy theo UTC. Khả năng sử dụng Cron phụ thuộc gói Vercel. Cơ chế refresh khi dữ liệu cũ vẫn được giữ trong API.

## Lưu ý

Giá hiển thị là giá tham chiếu theo thông báo nguồn, không cam kết giá bán tại từng cửa hàng. Không đưa `.env`, token Telegram, `DATABASE_URL` hoặc `CRON_SECRET` lên GitHub.

# EcoRide Việt Nam — Vietnam Fuel Calculator

Ứng dụng web tính tiền xăng theo hai chiều, xem giá và lịch sử giá tham chiếu, tùy chọn nhận email cảnh báo qua Gmail. Frontend tĩnh (một file `index.html` tự chứa, 3 trang) phục vụ từ root; backend FastAPI chạy dưới `/api` trên Vercel.

## Cấu trúc

```text
├── api/index.py            # FastAPI backend (giữ nguyên)
├── index.html              # Frontend self-contained (CSS+JS inline, 3 trang)
├── sw.js                   # Service worker (cache v3)
├── manifest.webmanifest    # PWA manifest (EcoRide)
├── icon.svg                # Icon lá xanh đơn sắc
├── public/                 # Bản frontend đồng bộ để tương thích
├── .env.example
├── requirements.txt
├── vercel.json
├── README.md
├── DEPLOY_PHONE.md
└── REDESIGN.md             # Nhật ký thay đổi UI/UX
```

Frontend là một file `index.html` duy nhất (inline CSS + JS, không build step, không thư viện ngoài).

## Giao diện 3 trang

Trang dùng link/hash thường để chuyển, không có thanh tab có đường trượt. Mở trang lên thấy ngay máy tính, không phải cuộn qua hero.

| Trang | Nội dung |
|---|---|
| **Tính tiền** (trang chủ, `#home`) | H1 "Tính tiền xăng theo giá hôm nay" + dòng giá hiệu lực và nguồn, máy tính (chọn loại xăng, nhập số tiền hoặc số lít, ra kết quả), bảng giá hiện tại 3 cột (Loại, Giá đ/lít, Thay đổi), phép tính gần đây (localStorage) |
| **Giá và lịch sử** (`#history`) | Biểu đồ SVG 2 đường E5/E10 + bảng các kỳ giá |
| **Cảnh báo** (`#alerts`) | Trạng thái Gmail, giải thích cảnh báo, nút gửi email thử, các lần đổi giá gần đây |

Trang chủ không có hero, không orbit, không emoji. Màu nhấn duy nhất là xanh lá (hợp tên Eco); đỏ/xanh chỉ dùng cho tăng/giảm giá. Nền sáng mặc định, nền tối theo cài đặt máy (`prefers-color-scheme`). Một họ font (Inter). Bo góc 6–8px, viền 1px, không đổ bóng, không gradient.

## Chức năng

- Tính số lít từ số tiền và tính tiền từ số lít.
- Mức tiền nhanh: 20.000đ, 50.000đ, 100.000đ, 200.000đ, 500.000đ.
- Lịch sử giá E5 RON92 và E10 RON95-III từ dữ liệu đã lưu trong PostgreSQL.
- Bảng giá hiện tại kèm thay đổi so với kỳ trước.
- Biểu đồ lịch sử 2 đường, di chuột xem giá tại từng mốc thời gian.
- Lưu 5 phép tính gần đây trên trình duyệt (localStorage).
- Email cảnh báo qua Gmail (tùy chọn) khi giá được cập nhật và có thay đổi.
- Banner vàng rõ ràng khi không kết nối được máy chủ ("Đang hiển thị dữ liệu mẫu…").

## Vercel deployment

Import repository vào Vercel, giữ Root Directory mặc định. Frontend nằm ở root (`index.html` self-contained); FastAPI nằm trong `api/index.py`.

Environment Variables:

- `DATABASE_URL`: PostgreSQL connection string.
- `CRON_SECRET`: secret ngẫu nhiên dùng bảo vệ endpoint Cron (server-to-server, Vercel tự đính header).
- `GMAIL_USER`: địa chỉ Gmail dùng để gửi (tùy chọn).
- `GMAIL_APP_PASSWORD`: mật khẩu ứng dụng 16 ký tự của Google (tùy chọn).
- `NOTIFY_EMAIL_TO`: người nhận, cách nhau bằng dấu phẩy; bỏ trống thì gửi cho chính `GMAIL_USER` (tùy chọn).

Không commit các secret lên GitHub.

## PostgreSQL

Khi API chạy lần đầu, ứng dụng tự tạo bảng `fuel_prices` (và bảng `test_email_log` để giới hạn email thử). Mỗi kỳ giá được lưu theo `code` và `effective_at`; dữ liệu lịch sử sẽ tăng dần theo các lần cập nhật giá thành công. Nếu nguồn Bộ Công Thương lỗi, giá đã xác nhận trước đó vẫn được giữ.

## API

- `GET /api/health`
- `GET /api/prices`
- `GET /api/prices/{code}`
- `GET /api/history?limit=500`
- `GET /api/history?code=E5_RON92&limit=100`
- `GET /api/cron/update-prices` (Vercel Cron)
- `POST /api/cron/update-prices` (kiểm tra thủ công, cần `CRON_SECRET`)
- `POST /api/cron/test-email` (gửi email thử, cần `CRON_SECRET` — cho cron/admin curl)
- `POST /api/test-email` (gửi email thử cho nút UI, **không cần `CRON_SECRET`** — throttle 1 mail/60s/IP, người nhận cố định)

`/api/history` trả bản ghi theo thứ tự thời gian tăng dần để biểu đồ vẽ chính xác. Nếu database trước đây chỉ có một vài kỳ giá, biểu đồ không thể tự tạo lại dữ liệu cũ chưa từng được lưu.

## Thông báo Gmail

1. Bật **Xác minh 2 bước** cho tài khoản Google (Quản lý tài khoản Google → Bảo mật).
2. Vào **Mật khẩu ứng dụng** (myaccount.google.com/apppasswords), tạo mật khẩu mới, đặt tên bất kỳ (ví dụ EcoRide) và sao chép dãy 16 ký tự.
3. Thêm vào Vercel → Settings → Environment Variables: `GMAIL_USER` (địa chỉ Gmail), `GMAIL_APP_PASSWORD` (dãy 16 ký tự), và `NOTIFY_EMAIL_TO` nếu muốn gửi tới email khác hoặc nhiều email.
4. Redeploy.
5. Kiểm tra bằng nút **"Gửi email thử nghiệm"** ở trang **Cảnh báo**: gọi `POST /api/test-email`, không cần nhập secret, giới hạn 1 mail / 60 giây / IP. Hoặc dùng curl tới `/api/cron/test-email` (cần `CRON_SECRET`):

```bash
curl -X POST https://<ten-project>.vercel.app/api/cron/test-email \
  -H "Authorization: Bearer <CRON_SECRET>"
```

Kết quả `{"status":"sent",...}` nghĩa là Gmail hoạt động; email nằm trong hộp thư đến (hoặc Spam lần đầu).

Khi lần cập nhật mới có giá khác kỳ đã lưu trước đó, backend gửi một email liệt kê các loại xăng đổi giá, mức tăng/giảm, thời điểm hiệu lực và link nguồn. Lỗi gửi email không làm hỏng việc lưu giá. Gmail cá nhân giới hạn khoảng 500 email mỗi ngày, đủ cho mục đích này. Cấu hình hiện tại gửi tới danh sách người nhận do quản trị viên khai báo, chưa phải hệ thống để người dùng tự đăng ký.

## Cron

`vercel.json` cấu hình hai lịch chạy theo UTC:

- `10 8 * * *` → 15:10 ICT mỗi ngày
- `30 9 * * *` → 16:30 ICT mỗi ngày

Mỗi lần chạy, backend quét trang thông báo Bộ Công Thương; nếu phát hiện giá mới khác kỳ đã lưu thì lưu lại và gửi email cảnh báo. Khả năng dùng Vercel Cron phụ thuộc gói Vercel. Cơ chế refresh khi dữ liệu cũ vẫn được giữ trong API.

## Lưu ý

Giá hiển thị là giá tham chiếu theo thông báo nguồn, không cam kết giá bán tại từng cửa hàng. Không đưa `.env`, mật khẩu ứng dụng Gmail, `DATABASE_URL` hoặc `CRON_SECRET` lên GitHub.

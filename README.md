# EcoRide Việt Nam — Vietnam Fuel Calculator

Ứng dụng web tính tiền xăng theo hai chiều, theo dõi lịch sử giá tham chiếu và tùy chọn nhận email cảnh báo qua Gmail. Frontend tĩnh (một file HTML tự chứa, 3 trang) được phục vụ từ root; backend FastAPI chạy dưới `/api` trên Vercel.

## Cấu trúc

```text
├── api/index.py            # FastAPI backend (giữ nguyên)
├── index.html              # Frontend self-contained (CSS+JS inline)
├── landing.html            # Trang giới thiệu 2 trạng thái (cuộn/vuốt/phím), tự chứa font và ảnh SVG
├── sw.js                   # Service worker (cache v2)
├── manifest.webmanifest    # PWA manifest (EcoRide)
├── icon.svg
├── public/                 # Bản frontend đồng bộ để tương thích
├── .env.example
├── requirements.txt
├── vercel.json
├── README.md
├── DEPLOY_PHONE.md
└── REDESIGN.md             # Nhật ký thay đổi UI/UX so với bản gốc
```

Frontend hiện tại là một file `index.html` duy nhất (inline CSS + JS, không build step). Không còn `style.css` / `app.js` riêng — toàn bộ giao diện gói gọn trong `index.html`.

## Giao diện

Ba trang, chuyển bằng liên kết hash thường (`#tinh-tien`, `#gia`, `#canh-bao`):

| Trang | Nội dung |
|---|---|
| **Tính tiền** (trang chủ) | H1, dòng giá hiệu lực và nguồn, máy tính (theo số tiền / số lít), 5 phép tính gần nhất, bảng giá hiện tại |
| **Giá và lịch sử** | Biểu đồ hai đường E5/E10, bảng các kỳ giá |
| **Cảnh báo email** | Trạng thái cấu hình email, nút gửi email thử, các lần đổi giá gần đây |

Giao diện sáng mặc định, tự chuyển tối theo cài đặt máy (`prefers-color-scheme`), không có nút đổi giao diện. Khi không kết nối được API, trang hiện banner vàng và dùng dữ liệu mẫu có gắn nhãn.

## Chức năng

- Tính số lít từ số tiền và tính tiền từ số lít.
- Mức tiền nhanh: 20.000đ, 50.000đ, 100.000đ, 200.000đ, 300.000đ, 500.000đ.
- Lịch sử giá E5 RON92 và E10 RON95-III từ dữ liệu đã lưu trong PostgreSQL.
- Thống kê giá gần nhất và so sánh với kỳ trước (KPI + stats card + bảng).
- Lưu 5 phép tính gần đây trên trình duyệt (localStorage).
- Giao diện tối theo cài đặt máy.
- Email cảnh báo qua Gmail (tùy chọn) khi giá được cập nhật và có thay đổi.
- Fallback demo data khi API chưa kết nối (preview local / trước khi deploy backend).

## Vercel deployment

Import repository vào Vercel, giữ Root Directory mặc định. Frontend nằm ở root (`index.html` self-contained); FastAPI nằm trong `api/index.py`.

Environment Variables:

- `DATABASE_URL`: PostgreSQL connection string.
- `CRON_SECRET`: secret ngẫu nhiên dùng bảo vệ endpoint Cron.
- `GMAIL_USER`: địa chỉ Gmail dùng để gửi (tùy chọn).
- `GMAIL_APP_PASSWORD`: mật khẩu ứng dụng 16 ký tự của Google (tùy chọn).
- `NOTIFY_EMAIL_TO`: người nhận, cách nhau bằng dấu phẩy; bỏ trống thì gửi cho chính `GMAIL_USER` (tùy chọn).

Không commit các secret lên GitHub.

## PostgreSQL

Khi API chạy lần đầu, ứng dụng tự tạo bảng `fuel_prices`. Mỗi kỳ giá được lưu theo `code` và `effective_at`; dữ liệu lịch sử sẽ tăng dần theo các lần cập nhật giá thành công. Nếu nguồn Bộ Công Thương lỗi, giá đã xác nhận trước đó vẫn được giữ.

## API

- `GET /api/health` (kiểm tra API và database; không hiển thị trên giao diện)
- `GET /api/prices`
- `GET /api/prices/{code}`
- `GET /api/history?limit=500`
- `GET /api/history?code=E5_RON92&limit=100`
- `GET /api/cron/update-prices` (Vercel Cron)
- `POST /api/cron/update-prices` (kiểm tra thủ công)
- `POST /api/cron/test-email` (gửi email thử, cần `CRON_SECRET` — cho cron/admin curl)
- `POST /api/test-email` (gửi email thử cho nút UI, **không cần `CRON_SECRET`** — throttle 1 mail/60s/IP, người nhận cố định)

`/api/history` trả bản ghi theo thứ tự thời gian tăng dần để biểu đồ vẽ chính xác. Nếu database trước đây chỉ có một vài kỳ giá, biểu đồ không thể tự tạo lại dữ liệu cũ chưa từng được lưu.

Frontend gọi cùng contract `/api/prices` và `/api/history?limit=500` — không thay đổi backend khi redesign.

## Thông báo Gmail

1. Bật **Xác minh 2 bước** cho tài khoản Google (Quản lý tài khoản Google → Bảo mật).
2. Vào **Mật khẩu ứng dụng** (myaccount.google.com/apppasswords), tạo mật khẩu mới, đặt tên bất kỳ (ví dụ EcoRide) và sao chép dãy 16 ký tự.
3. Thêm vào Vercel → Settings → Environment Variables: `GMAIL_USER` (địa chỉ Gmail), `GMAIL_APP_PASSWORD` (dãy 16 ký tự), và `NOTIFY_EMAIL_TO` nếu muốn gửi tới email khác hoặc nhiều email.
4. Redeploy.
5. Kiểm tra bằng email thử:

```bash
curl -X POST https://<ten-project>.vercel.app/api/cron/test-email \
  -H "Authorization: Bearer <CRON_SECRET>"
```

Kết quả `{"status":"sent",...}` nghĩa là Gmail hoạt động; email nằm trong hộp thư đến (hoặc Spam lần đầu).

**Cách dễ hơn — nút trên web:** sau khi redeploy, mở trang **Cảnh báo email** và bấm **"Gửi email thử"**. Nút gọi `POST /api/test-email` (endpoint riêng, không cần `CRON_SECRET`), gửi thẳng tới người nhận đã cấu hình, giới hạn 1 mail / 60 giây / IP để tránh lạm dụng. Không phải nhập secret gì cả.

Khi lần cập nhật mới có giá khác kỳ đã lưu trước đó, backend gửi một email liệt kê các loại xăng đổi giá, mức tăng/giảm, thời điểm hiệu lực và link nguồn. Lỗi gửi email không làm hỏng việc lưu giá. Gmail cá nhân giới hạn khoảng 500 email mỗi ngày, đủ cho mục đích này. Cấu hình hiện tại gửi tới danh sách người nhận do quản trị viên khai báo, chưa phải hệ thống để người dùng tự đăng ký.

## Cron và quy trình lấy giá

`vercel.json` khai báo hai cron gọi `/api/cron/update-prices` mỗi ngày, theo giờ UTC: `10 8 * * *` (15:10 ICT) và `30 9 * * *` (16:30 ICT). Khả năng dùng Cron phụ thuộc gói Vercel.

Ngoài cron, `GET /api/prices` tự kiểm tra lại nguồn khi dữ liệu đã lưu cũ hơn 6 giờ, và cứ 10 phút một lần từ 15:00 thứ Năm (giờ Việt Nam) cho đến khi có giá của kỳ mới.

Quy trình trong `api/index.py`:

1. Tìm thông báo "Điều hành giá bán xăng dầu" mới nhất trên trang thông báo của Bộ Công Thương.
2. Dùng regex trích giá E5 RON92 và E10 RON95-III (đồng/lít) theo nhãn.
3. Kiểm tra giá nằm trong khoảng hợp lý và hai giá không trùng nhau; nếu không, giữ giá cũ.
4. Lưu vào bảng `fuel_prices` với ràng buộc `UNIQUE(code, effective_at)`. Lỗi nguồn không ghi đè dữ liệu đã lưu.
5. Nếu giá khác kỳ trước, gửi một email tổng hợp (khi đã cấu hình Gmail).

## Thông số kỹ thuật

- Backend: FastAPI (`fastapi>=0.117`), ứng dụng version 3.0.0, chạy dưới `/api` trên Vercel.
- Database: PostgreSQL qua `psycopg`.
- Phân tích trang nguồn: `requests` + `beautifulsoup4`.
- Frontend: HTML/CSS/JS thuần, một file, không build step.

## Lưu ý

Giá hiển thị là giá tham chiếu theo thông báo nguồn, không cam kết giá bán tại từng cửa hàng. Không đưa `.env`, mật khẩu ứng dụng Gmail, `DATABASE_URL` hoặc `CRON_SECRET` lên GitHub.

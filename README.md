# EcoRide Việt Nam — Vietnam Fuel Calculator

Ứng dụng web tính tiền xăng theo hai chiều, theo dõi lịch sử giá tham chiếu và tùy chọn nhận email cảnh báo qua Gmail. Frontend tĩnh (single self-contained HTML, đa tab) được phục vụ từ root; backend FastAPI chạy dưới `/api` trên Vercel.

## Cấu trúc

```text
├── api/index.py            # FastAPI backend (giữ nguyên)
├── index.html              # Frontend self-contained (CSS+JS inline, đa tab)
├── sw.js                   # Service worker (cache v3, cinematic assets)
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

## Giao diện đa tab

Bản redesign chia tính năng thành 5 tab (xem `REDESIGN.md` để biết chi tiết thay đổi):

| Tab | Mục đích |
|---|---|
| **Trang chủ** | Hero, 4 KPI card, quick calculator, timeline biến động gần đây |
| **Tính tiền** | Máy tính đầy đủ (theo số tiền / số lít), preset, lịch sử phép tính |
| **Thị trường** | Biểu đồ SVG 2 đường E5/E10, stats card, bảng lịch sử các kỳ |
| **Cảnh báo** | Trạng thái Gmail, timeline đổi giá, hướng dẫn cấu hình, nút test email |
| **Hệ thống** | DevOps view: health card API/DB/Cron, thông số triển khai, methodology |

Dark/light mode lưu theo thiết bị. Responsive: desktop ≥ 900px dùng navbar ngang, mobile < 900px dùng hamburger menu.

## Cinematic visual system (MotionSites-inspired)

- Hero full-bleed dùng ảnh trạm xăng/xe máy EcoRide được tạo riêng (`assets/ecoride-night.webp`).
- Bố cục, typography mask reveal, oversized wordmark, warm ivory/copper palette và motion easing được chuyển thể từ file tham chiếu `forge-gate.html` (Embers Foundry).
- Hai font Archivo Wide và Onest được lưu local trong `assets/`.
- Không dùng video frame-cache/WebCodecs: app giữ scroll và điều hướng đa tab để bảo toàn khả năng sử dụng.
- `public/index.html`, `public/sw.js` và `public/assets/` được đồng bộ với bản root.

## Chức năng

- Tính số lít từ số tiền và tính tiền từ số lít.
- Mức tiền nhanh: 20.000đ, 50.000đ, 100.000đ, 200.000đ, 300.000đ, 500.000đ.
- Lịch sử giá E5 RON92 và E10 RON95-III từ dữ liệu đã lưu trong PostgreSQL.
- Thống kê giá gần nhất và so sánh với kỳ trước (KPI + stats card + bảng).
- Lưu 5 phép tính gần đây trên trình duyệt (localStorage).
- Dark mode lưu theo thiết bị.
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

- `GET /api/health`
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

**Cách dễ hơn — nút trên web:** sau khi redeploy, mở tab **Cảnh báo** và bấm **"Gửi email thử nghiệm"**. Nút gọi `POST /api/test-email` (endpoint riêng, không cần `CRON_SECRET`), gửi thẳng tới người nhận đã cấu hình, giới hạn 1 mail / 60 giây / IP để tránh lạm dụng. Không phải nhập secret gì cả.

Khi lần cập nhật mới có giá khác kỳ đã lưu trước đó, backend gửi một email liệt kê các loại xăng đổi giá, mức tăng/giảm, thời điểm hiệu lực và link nguồn. Lỗi gửi email không làm hỏng việc lưu giá. Gmail cá nhân giới hạn khoảng 500 email mỗi ngày, đủ cho mục đích này. Cấu hình hiện tại gửi tới danh sách người nhận do quản trị viên khai báo, chưa phải hệ thống để người dùng tự đăng ký.

## Cron

`vercel.json` hiện cấu hình lịch chạy theo UTC. Khả năng sử dụng Cron phụ thuộc gói Vercel. Cơ chế refresh khi dữ liệu cũ vẫn được giữ trong API.

## Lưu ý

Giá hiển thị là giá tham chiếu theo thông báo nguồn, không cam kết giá bán tại từng cửa hàng. Không đưa `.env`, mật khẩu ứng dụng Gmail, `DATABASE_URL` hoặc `CRON_SECRET` lên GitHub.

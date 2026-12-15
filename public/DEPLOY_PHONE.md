# Deploy EcoRide Việt Nam bằng điện thoại

1. Tạo PostgreSQL database trên Supabase hoặc Neon và lấy connection string.
2. Upload **toàn bộ nội dung bên trong thư mục project** lên GitHub repository.
3. Đảm bảo `index.html`, `manifest.webmanifest`, `sw.js`, `icon.svg` nằm ở root; thư mục `api/` cũng nằm ở root. (Frontend hiện self-contained trong `index.html` — không còn `app.js` / `style.css` riêng.)
4. Vào Vercel → Add New → Project → import repository.
5. Giữ Root Directory mặc định; không chọn thư mục `public`.
6. Trong Environment Variables thêm:
   - `DATABASE_URL`
   - `CRON_SECRET`
   - `GMAIL_USER`, `GMAIL_APP_PASSWORD`, `NOTIFY_EMAIL_TO` (tùy chọn, để nhận email khi giá đổi)
7. Deploy.
8. Mở `https://<ten-project>.vercel.app/api/health` để kiểm tra API và database.
9. Mở `https://<ten-project>.vercel.app/api/prices?refresh=true` để khởi tạo/đồng bộ giá.
10. Mở trang chính trên điện thoại; có thể chọn Add to Home Screen.

Gmail: bật Xác minh 2 bước, tạo Mật khẩu ứng dụng tại myaccount.google.com/apppasswords, rồi khai báo `GMAIL_USER` và `GMAIL_APP_PASSWORD` trên Vercel. Không đưa mật khẩu hoặc connection string lên GitHub.

Nếu dùng Vercel Cron, kiểm tra mục Cron Jobs và Function Logs trên Vercel. Tần suất Cron phụ thuộc gói Vercel.

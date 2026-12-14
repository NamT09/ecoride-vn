# Deploy FuelWise Việt Nam bằng điện thoại

1. Tạo PostgreSQL database trên Supabase hoặc Neon và lấy connection string.
2. Upload **toàn bộ nội dung bên trong thư mục project** lên GitHub repository.
3. Đảm bảo `index.html`, `app.js`, `style.css`, `manifest.webmanifest`, `sw.js`, `icon.svg` nằm ở root; thư mục `api/` cũng nằm ở root.
4. Vào Vercel → Add New → Project → import repository.
5. Giữ Root Directory mặc định; không chọn thư mục `public`.
6. Trong Environment Variables thêm:
   - `DATABASE_URL`
   - `CRON_SECRET`
   - `TELEGRAM_BOT_TOKEN` (tùy chọn)
   - `TELEGRAM_CHAT_ID` (tùy chọn)
7. Deploy.
8. Mở `https://<ten-project>.vercel.app/api/health` để kiểm tra API và database.
9. Mở `https://<ten-project>.vercel.app/api/prices?refresh=true` để khởi tạo/đồng bộ giá.
10. Mở trang chính trên điện thoại; có thể chọn Add to Home Screen.

Telegram: tạo bot bằng BotFather, nhấn Start trong cuộc trò chuyện với bot, lấy Chat ID và khai báo hai biến Telegram trên Vercel. Không đưa token hoặc connection string lên GitHub.

Nếu dùng Vercel Cron, kiểm tra mục Cron Jobs và Function Logs trên Vercel. Tần suất Cron phụ thuộc gói Vercel.

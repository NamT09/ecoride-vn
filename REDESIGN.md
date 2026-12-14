# REDESIGN — Nhật ký thay đổi UI/UX

Bản này redesign lại toàn bộ frontend của dự án (trước là FuelWise Việt Nam, single-page scroll). Brand được đổi thành **EcoRide Việt Nam** theo tên zip gốc `ecoride-vn-main`. Backend `api/index.py` và contract API giữ nguyên — không cần thay đổi server.

## Vấn đề bản gốc (góc nhìn DevOps)

- Toàn bộ calculator + biểu đồ + panel cảnh báo + panel thông tin xếp dọc trong 1 cột 760px → không có navigation architecture, người dùng phải cuộn tìm tính năng.
- Mixed concerns: tác vụ (calculator) + tham khảo (market data) + config (alert setup) + system info nằm chung, không phân luồng.
- Không có view trạng thái hệ thống (health / API / cron) cho DevOps.
- Đồ họa tĩnh, chỉ 1 orbit CSS đơn giản.
- Footer 1 dòng, không có taxonomy links.

## Tham chiếu thiết kế

| Site | Lấy gì |
|---|---|
| motionsites.ai | Navbar ngang sticky + backdrop blur, badge pill cạnh tab link, CTA "Tính ngay →", hero với typographic split-gradient |
| 60fps.design | Tab indicator trượt spring-easing, chart draw với drop-shadow glow, hover lift transform-only (GPU), filter pills (range switch), `prefers-reduced-motion` fallback |
| footer.design | Footer 5 cột (Brand + Sản phẩm + Nguồn dữ liệu + Tài nguyên + Pháp lý) với tag badge, social row, bottom legal bar |

## Kiến trúc đa tab (5 tab)

| Tab | Mục đích | Nội dung |
|---|---|---|
| **Trang chủ** | Landing + quick action | Hero typography lớn, 4 KPI card (giá E5/E10 + delta, last update, source), quick calculator widget, timeline 6 kỳ đổi giá gần nhất |
| **Tính tiền** | Tác vụ chính | Fuel selector, mode switch (theo số tiền / số lít), 6 preset, result box lớn, history 5 phép tính (localStorage), refresh + link nguồn |
| **Thị trường** | Tham khảo | Stats card E5/E10 + delta, range switch (1T / 3T / 6T / 1N), SVG chart 2 đường với gradient fill + tooltip, bảng lịch sử 20 kỳ gần nhất |
| **Cảnh báo** | Config | Status Gmail, timeline đổi giá, 4-step setup Vercel, nút test email |
| **Hệ thống** | DevOps view | 6 health card (API / DB / Cron / Source / LastCheck / Notif), thông số triển khai, tech stack chips, methodology 5 bước (Discover → Parse → Validate → Persist → Notify) |

## Thay đổi file

| File | Hành động |
|---|---|
| `index.html` | **Thay toàn bộ** — self-contained (inline CSS + JS), 5 tab, dark/light mode, responsive. Không còn `<link rel="stylesheet" href="/style.css">` hay `<script src="/app.js">`. |
| `style.css` | **Xóa** — gộp vào `index.html` (inline `<style>`) |
| `app.js` | **Xóa** — gộp vào `index.html` (inline `<script>`) |
| `sw.js` | **Update** — cache version `ecoride-static-v2`, ASSETS list bỏ `/style.css` và `/app.js` |
| `manifest.webmanifest` | **Update** — name `EcoRide Việt Nam`, short_name `EcoRide`, theme_color `#070b16`, background_color `#070b16` |
| `README.md` | **Update** — reflect cấu trúc mới (không app.js/style.css), mô tả đa tab |
| `DEPLOY_PHONE.md` | **Update** — danh sách file ở root bỏ app.js/style.css |
| `api/index.py` | **Giữ nguyên** — backend không đổi |
| `vercel.json` | **Giữ nguyên** |
| `requirements.txt` | **Giữ nguyên** |
| `.env.example` | **Giữ nguyên** |
| `.gitignore` | **Giữ nguyên** |
| `icon.svg` | **Giữ nguyên** |
| `public/` | **Mirror** root (index.html, sw.js, manifest — đã sync) |

## Tính năng kỹ thuật mới

- **Dark / light mode**: toggle lưu `localStorage`, re-render chart với màu tương ứng khi đổi theme.
- **Tab indicator trượt**: `cubic-bezier(.34,1.56,.64,1)` spring easing, transform-only → 60fps.
- **Chart SVG**: 2 polyline + area gradient fill + circle tooltip + drop-shadow glow, không dùng thư viện ngoài.
- **Fallback demo data**: khi `fetch /api/prices` fail (preview local / trước khi deploy backend), tự dùng sample prices + 24 tháng history, hiện badge "Chế độ demo". Khi deploy cùng backend trên Vercel, badge tự đổi sang "Đã kết nối API".
- **Responsive**: đã test overflow = 0px ở 3 viewport (desktop 1280, tablet 768, mobile 375). Breakpoint 900px: ≥ 900px navbar ngang, < 900px hamburger menu.
- **Accessibility**: `role="tab"` / `role="tabpanel"`, `aria-selected`, `aria-live` cho kết quả, `prefers-reduced-motion` tắt animation.
- **Service worker**: cache `ecoride-static-v2`, precache `/`, `/index.html`, `/manifest.webmanifest`, `/icon.svg`; fetch strategy stale-while-revalidate cho non-API.

## Kiểm tra đã thực hiện

- Tag balance: tất cả thẻ div/section/button/select/svg/script/style/table/tr/td/ul/li cân bằng.
- Không còn placeholder `TODO` / `XXX` / `undefined` / `NaN` / `【` / `待补充` trong text.
- Không còn markdown leakage (`**`, `##`, `|---|`) trong text.
- Chart render đúng: 2 polyline (E5 + E10), 6 data circles, 8 axis labels.
- KPI delta tính đúng từ history (vd: E5 ▲ Tăng 270 đ so với kỳ trước).
- History table: 40 rows (20 ngày × 2 loại xăng), cột delta có màu up/down.
- Timeline: phát hiện đúng số kỳ đổi giá.
- Không JS error trong app logic (fetch fail trong `file://` là expected → fallback demo).

## Để revert brand về FuelWise

Nếu muốn giữ brand FuelWise thay vì EcoRide, chỉ cần trong `index.html`:
- Đổi `<title>EcoRide Việt Nam · ...</title>` → `FuelWise Việt Nam · ...`
- Đổi brand mark `E` → `F` và text `ECORIDE` → `FUELWISE`
- Đổi `manifest.webmanifest`: name/short_name về FuelWise, theme_color `#101a30`, background_color `#f2f5fa`
- Đổi `sw.js`: cache name về `fuelwise-static-v2`

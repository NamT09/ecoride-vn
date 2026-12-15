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
| footer.design | Footer 3 cột (Brand + Sản phẩm + Nguồn dữ liệu) với tag badge, social row. Cột Tài nguyên + Pháp lý và thanh legal dưới cùng đã bỏ (link dẫn tới #system không có nội dung thật → gây lộ). |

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

## Bản sửa #2 (sau phản hồi người dùng)

1. **Bỏ 2 nhóm footer Tài nguyên + Pháp lý** (và thanh legal `Terms/Privacy/Disclaimer` dưới cùng): các link này đều trỏ tới `#system` nhưng không có nội dung Terms/Privacy/Methodology thật → bấm vào gây lộ (mở tab Hệ thống mà không thấy gì liên quan). Footer còn 3 cột: Brand + Sản phẩm + Nguồn dữ liệu; grid `1.6fr 1fr 1fr`.

2. **Sửa điều hướng tab**: trước đây `setTab()` gọi `window.scrollTo({top:0})` sau khi đổi panel → trang cuộn về đầu, hiện lại hero ("khung trên cùng") thay vì nhảy tới nội dung panel đích. Giờ `setTab()` cuộn tới vị trí panel đích (trừ chiều cao nav sticky + 12px), chỉ tab **home** giữ `top:0` để xem landing. Áp dụng cho mọi phần tử `[data-tab]`: 5 nút tab, CTA "Tính ngay →" / "Bắt đầu tính tiền" / "Xem biểu đồ giá" / "Mở máy tính đầy đủ" / "Xem hướng dẫn cấu hình", footer links, socials. Verified headless: mỗi click active đúng panel + heading panel nhìn thấy trong viewport + scrollY > 0.

## Bản sửa #3 (sau phản hồi người dùng)

1. **Sửa nút "Gửi email thử nghiệm" (CRON_SECRET)**: trước đây nút chỉ hiện toast "Cần CRON_SECRET để xác thực" mà không gọi API → báo lỗi. Giờ tab Cảnh báo có ô input `CRON_SECRET` (type=password) cạnh nút. Bấm gửi → `fetch("POST /api/cron/test-email", {headers:{"Authorization":"Bearer "+secret}})`. Phân biệt lỗi theo status backend trả về: **401** = sai secret, **400** = Gmail chưa cấu hình (thiếu `GMAIL_USER`/`GMAIL_APP_PASSWORD`), **500** = server chưa set `CRON_SECRET` trong env, **502** = gửi email thất bại (kèm detail). Secret lưu `localStorage` (chỉ trong trình duyệt), tự điền lại khi reload — **không hardcode vào mã nguồn** (sẽ lộ khi lên git). Verified headless (mock route): request là `POST` + header đúng `Bearer <secret>`, empty click không fetch, localStorage persist + restore OK.

2. **Tooltip biểu đồ thị trường**: trước đây chỉ có `<title>` native trên circle r=4 (diện tích hover quá nhỏ, gần như không bấm được). Giờ `drawChart` thêm: một `<rect>` vô hình phủ toàn plot area (bắt sự kiện hover), một guide line dọc + 2 highlight dot (E5/E10). Di chuột vào bất kỳ đâu trong chart → tìm mốc thời gian gần con trỏ nhất → hiện guide line + dot tại giá ngày đó + tooltip HTML gồm ngày (dd/mm/yyyy) và giá cả hai loại xăng. Rời chuột → ẩn hết. Verified headless: hover giữa chart → guide opacity 1 (x=380), tooltip hiện "01/11/2026 / E5 RON92 22.600 đ / E10 RON95-III 23.900 đ", 2 dot hiện; leave → opacity 0.

## Bản sửa #4 (sau phản hồi người dùng — bỏ ô nhập CRON_SECRET)

**Vấn đề:** Bản sửa #3 bắt người dùng dán `CRON_SECRET` vào ô input mỗi lần muốn test email → bất tiện, dễ quên. Người dùng hỏi: sao không tự dùng secret từ env var? — vì trình duyệt **không thể** đọc env var của server (lỗ hổng bảo mật). Cách đúng không phải là bắt trình duyệt giữ secret, mà là **bỏ luôn yêu cầu secret ở nút test**.

**Giải pháp — endpoint public `/api/test-email` (không cần CRON_SECRET):**
- Backend (`api/index.py`): thêm `@app.api_route("/api/test-email", methods=["GET","POST"])` gọi thẳng `send_test_email()`, **không** qua `check_cron_secret`. An toàn vì: (1) người nhận **cố định** (`NOTIFY_EMAIL_TO` / `GMAIL_USER`, không nhận địa chỉ tùy ý từ request), (2) **throttle 1 mail / 60s / IP** qua bảng DB `test_email_log` (log IP + thời gian, tự dọn log > 7 ngày), (3) chỉ gửi khi Gmail đã cấu hình. Trả **400** (Gmail chưa cấu hình), **429** (throttle), **502** (gửi fail).
- Frontend: **bỏ hẳn ô input CRON_SECRET** + logic localStorage + restore-on-load. Nút "Gửi email thử nghiệm" giờ là **1 chạm**: `fetch("POST /api/test-email")` không header auth. Toast phân biệt 200/400/429/502.
- Endpoint cũ `/api/cron/test-email` (có CRON_SECRET) **giữ nguyên** cho cron / admin curl.

**Kết quả:** test email không cần nhập gì, không cần nhớ secret. CRON_SECRET chỉ còn vai trò bảo vệ cron server-to-server (tự auth qua Vercel), đúng nghĩa thiết kế. Verified headless (mock route): `hasInput=false`, request `POST /api/test-email` với `auth=null` (không header), click lần 2 vẫn `POST auth=null` (throttle xử lý qua status 429), `localStorage` không chứa secret. 0 page error.

## Để revert brand về FuelWise

Nếu muốn giữ brand FuelWise thay vì EcoRide, chỉ cần trong `index.html`:
- Đổi `<title>EcoRide Việt Nam · ...</title>` → `FuelWise Việt Nam · ...`
- Đổi brand mark `E` → `F` và text `ECORIDE` → `FUELWISE`
- Đổi `manifest.webmanifest`: name/short_name về FuelWise, theme_color `#101a30`, background_color `#f2f5fa`
- Đổi `sw.js`: cache name về `fuelwise-static-v2`

## Bản redesign #5 — EcoRide Mobility / Automotive

### Định hướng thị giác
- Chuyển giao diện từ dark neon/cyan/blue và orbit sci-fi sang **Modern Mobility / Automotive / Fintech**.
- Light mode là mặc định: nền off-white, surface trắng, forest green và lime làm màu nhận diện; dark mode dùng tông xanh rừng sâu.
- Giảm gradient, glow, shadow nặng, card bo tròn quá mức và hiệu ứng trang trí không phục vụ tác vụ.
- Điều chỉnh typography, border, radius, spacing, tab active state, KPI strip, form controls, buttons, footer và responsive breakpoints.

### Hero mới
- Thay cụm orbit + icon cây xăng bằng minh họa SVG vector tự dựng: canopy trạm nhiên liệu, trụ bơm, xe máy và đường hành trình.
- Thêm scene label, price callout và caption theo định hướng mobility.
- Animation nhẹ: scene entrance và callout float; tắt theo `prefers-reduced-motion`.
- Không phụ thuộc ảnh stock hoặc URL ảnh bên ngoài; SVG được nhúng trực tiếp để tránh asset bị hỏng và layout shift.

### UX / Navigation
- Hero và KPI strip chỉ xuất hiện ở tab Trang chủ; khi chuyển sang Tính tiền / Thị trường / Cảnh báo / Hệ thống, hai khu vực này được ẩn để người dùng tập trung đúng tác vụ.
- Giữ nguyên hệ thống 5 tab, API contract, logic tính toán, localStorage history, chart, email test và health panel.
- Giữ cuộn trang tự nhiên; không khóa wheel hoặc ép chuyển section toàn màn hình.

### PWA / Cache
- Đổi service worker cache từ `ecoride-static-v2` sang `ecoride-static-v3` để trình duyệt tải lại giao diện mới.
- Đồng bộ `index.html`, `sw.js`, `manifest.webmanifest` trong `public/` với bản root.
- Manifest theme/background color cập nhật theo light theme mặc định.

### Kiểm tra
- JavaScript inline đã kiểm tra cú pháp bằng `node --check`.
- CSS đã parse bằng `tinycss2`: không có parse error.
- `manifest.webmanifest` và bản public mirror là JSON hợp lệ.
- Backend `api/index.py`, `vercel.json`, `.env.example` và business logic không bị thay đổi.
- Browser screenshot automation không chạy được trong môi trường build hiện tại do Chromium bị môi trường chặn truy cập trang local; cần kiểm tra lại trực tiếp sau khi chạy/deploy trên trình duyệt thật.

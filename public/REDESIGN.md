# REDESIGN — Nhật ký thay đổi UI/UX

Bản này làm lại giao diện EcoRide Việt Nam theo bộ tiêu chí "nhận ra web quá AI" (xem tài liệu tiêu chí đính kèm). Mục tiêu: trang nhìn như do một người làm web bình thường viết cho một công cụ tra giá xăng, không như landing page SaaS do AI tạo. Backend `api/index.py` và hợp đồng API giữ nguyên.

## Vấn đề bản trước (5 tab, dark AI)

Bản redesign trước đạt cả 12 dấu hiệu "quá AI" trong tài liệu tiêu chí: hero lớn đẩy công cụ xuống dưới, 3 vòng orbit xoay vô hạn, emoji ⛽ và ký tự ✦ ✧, chữ gradient + glow cyan/lime, nền xanh đen #070b16 mặc định, eyebrow IN HOA giãn chữ khắp nơi, card bo 18px khắp nơi, 4 KPI card + ô icon ↗ vô nghĩa, 3 họ font (Manrope + Inter + JetBrains Mono), ~31 chuyển động nhỏ (spring, sheen, pulse, float, hover lift), footer "mạng xã hội" toàn link nội bộ, và tab "Hệ thống" kiểu DevOps (health card, tech stack chip, methodology 5 bước tiếng Anh, hướng dẫn cấu hình Vercel cho người dùng cuối).

Ngoài ra còn lỗi sự thật: UI ghi cron "thứ 5 15:00 ICT" trong khi `vercel.json` chạy hằng ngày (15:10 và 16:30 ICT); ghi "FastAPI 3.0" trong khi 3.0.0 là version app, requirements.txt yêu cầu `fastapi>=0.117`; ghi "Cache Policy: no-store · 6h TTL" nhưng api/index.py không có cache; ký tự Hán 燃料 lọt vào câu tiếng Việt; trạng thái "OK/MOIT/Vercel" và chấm "Live" hardcoded hiện cả ở chế độ demo.

## Tham chiếu (theo tài liệu tiêu chí, Phần B)

EcoRide thuộc nhóm trang tra cứu giá xăng. Tham chiếu là các trang cùng nhóm (webgia.com, momo.vn — đọc 15/12/2026), không phải site showcase cho designer. Cách sắp xếp học từ đó: bảng giá và nguồn nằm gần đầu trang, không hero, không trang trí. Bản trước lấy cảm hứng từ motionsites.ai, 60fps.design, footer.design — đây là gốc vấn đề, vì các site đó trưng bày hiệu ứng, còn người dùng EcoRide chỉ muốn biết đổ bao nhiêu tiền thì được bao nhiêu lít. Bản này bỏ hẳn cách tiếp cận đó.

## Kiến trúc 3 trang (hash routing)

| Trang | Mục đích | Nội dung |
|---|---|---|
| **Tính tiền** (`#home`) | Tác vụ chính, trang chủ | H1 "Tính tiền xăng theo giá hôm nay" + dòng "Giá hiệu lực từ 15:00 ngày … · Nguồn: Bộ Công Thương"; máy tính ngay dưới H1 (chọn loại, mode tiền/lít, preset, kết quả); bảng giá hiện tại 3 cột (Loại, Giá đ/lít, Thay đổi); phép tính gần đây (localStorage 5) |
| **Giá và lịch sử** (`#history`) | Tham khảo | Biểu đồ SVG 2 đường E5/E10 + bảng các kỳ giá (Ngày, Loại, Giá, Thay đổi) |
| **Cảnh báo** (`#alerts`) | Cảnh báo email | Trạng thái Gmail, giải thích, nút gửi email thử, các lần đổi giá gần đây |

Chuyển trang bằng link/hash thường, không có thanh tab có đường trượt. Không còn tab Hệ thống, không còn hướng dẫn cấu hình Vercel trong giao diện (chuyển sang README.md).

## Quy tắc hình thức (theo Phần B3)

| Yếu tố | Bản trước | Bản này |
|---|---|---|
| Font | 3 họ (Manrope, Inter, JetBrains Mono) | 1 họ (Inter); số dùng `font-variant-numeric: tabular-nums` |
| Nền | Tối mặc định, 2 radial-gradient | Sáng mặc định, nền phẳng; dark theo `prefers-color-scheme` |
| Màu nhấn | cyan, lime, amber, blue cùng lúc | 1 màu nhấn xanh lá (`#2e7d46` sáng / `#5FA36A` tối); đỏ/xanh chỉ cho tăng/giảm giá |
| Bo góc | 18/28/12/9px | 6–8px thống nhất |
| Đổ bóng/glow | box-shadow màu cyan, drop-shadow | Không đổ bóng; chỉ viền 1px |
| Gradient | chữ, nút, nền | Không dùng (0 `gradient(`) |
| Icon | emoji ⛽, ký tự ✦ ✧ ↗ → | Không; icon lá xanh đơn sắc duy nhất ở favicon/PWA |
| Chuyển động | animation vô hạn, spring, hover lift | Chỉ `transition` 150ms đổi màu; 0 animation vô hạn; `prefers-reduced-motion` tắt hết |
| Nhãn | eyebrow IN HOA giãn chữ + badge CHART/EMAIL/LIVE | Không; tiêu đề phần đủ rõ |
| Bố cục | card khắp nơi, grid đều | Một cột nội dung 960px; bảng dùng `<table>` thật có kẻ dòng; chỉ dùng card cho máy tính |

## Giọng văn (theo Phần B4)

Câu ngắn, động từ cụ thể, không tính từ đánh giá, không trộn tiếng Anh khi có từ Việt.

| Trước | Sau |
|---|---|
| Đổ xăng thông minh. Chi tiêu chủ động. | Tính tiền xăng theo giá hôm nay |
| Tính nhanh trong 5 giây | (bỏ) |
| Không bỏ lỡ biến động | Nhận email khi giá xăng thay đổi |
| Bạn sẽ nhận được khoảng … lít xăng | Số lít: … |
| Các kỳ điều hành | Lịch sử giá |
| Trạng thái hệ thống, Methodology | Bỏ khỏi giao diện; chuyển sang README.md |
| Chế độ demo (API chưa kết nối) | Banner vàng: "Đang hiển thị dữ liệu mẫu vì không kết nối được máy chủ" |

## Sửa sự thật kỹ thuật (theo Phần C bước 1)

- Bỏ ký tự 燃料 (lỗi sinh văn bản).
- Bỏ "FastAPI 3.0" và mọi thông số kỹ thuật trong giao diện (chuyển sang README.md, ghi đúng requirements.txt `fastapi>=0.117`).
- Bỏ "Cache Policy: no-store · 6h TTL" (api/index.py không có cache).
- Bỏ "0 15 * * 4", "kỳ điều hành thứ 5", "mỗi thứ 5 lúc 15:00 ICT" — cron thật trong `vercel.json` là hằng ngày (`10 8 * * *` và `30 9 * * *` UTC = 15:10 và 16:30 ICT).
- Bỏ chấm "Live" và trạng thái "OK/MOIT/Vercel" hardcoded.
- Dữ liệu mẫu chỉ hiện khi có banner vàng rõ ràng; khi API hoạt động, mọi số là dữ liệu thật từ `/api/prices` và `/api/history`.

## Thay đổi file

| File | Hành động |
|---|---|
| `index.html` | **Thay toàn bộ** — 3 trang hash, 1 font Inter, nền sáng + dark `prefers-color-scheme`, 1 accent xanh lá, không gradient/glow/emoji/eyebrow/orbit/hero, banner demo vàng |
| `icon.svg` | **Thay** — lá xanh đơn sắc trên nền trắng, bỏ palette navy/cyan cũ |
| `manifest.webmanifest` | **Update** — theme_color `#2e7d46`, background_color `#f6f7f5`, mô tả đúng 3 trang |
| `sw.js` | **Update** — cache `ecoride-static-v3` |
| `README.md` | **Update** — 3 trang, bỏ tab Hệ thống, cron đúng, hướng dẫn Gmail |
| `api/index.py` | **Giữ nguyên** (bản trước đã thêm `/api/test-email` public) |
| `vercel.json` / `requirements.txt` / `.env.example` / `.gitignore` / `DEPLOY_PHONE.md` | Giữ nguyên |
| `public/` | **Mirror** root (index.html, icon.svg, manifest, sw.js — đã sync) |

## Kiểm tra đã thực hiện (theo Phần D)

Ngưỡng đo được bằng grep trên `index.html`:

| Chỉ số | Bản trước | Bản này (mục tiêu) |
|---|---|---|
| Số họ font | 3 | 1 ✓ |
| `gradient(` trong CSS | 20 | 0 ✓ |
| animation `infinite` | 8 | 0 ✓ |
| Emoji/ký tự trang trí (⛽ ✦ ✧ ↗ → ▲ ▼ …) | 11 | 0 ✓ |
| `.eyebrow` | 14 | 0 ✓ |
| Số trang chính | 5 | 3 ✓ |
| Chữ tiếng Anh không cần thiết | nhiều | 0 ✓ |
| Ký tự CJK lạc | 1 | 0 ✓ |

Checklist nghiệm thu (verified headless, 15/15 pass, 0 page error):
- Mở trang thấy ngay máy tính, không cuộn qua hero ✓
- H1 nói đúng việc, có dòng giá hiệu lực và nguồn ✓
- Không còn gradient, glow, orbit, emoji ✓
- Một họ font, một màu nhấn, bo góc thống nhất ✓
- Không còn tab Hệ thống, không còn hướng dẫn Vercel ✓
- Mọi thông số kỹ thuật còn lại đúng vercel.json và api/index.py ✓
- Chế độ demo có banner vàng rõ ràng ✓
- Biểu đồ và bảng lịch sử hoạt động với dữ liệu /api/history ✓
- Đúng ở 390px: không cuộn ngang ✓
- public/index.html đồng bộ; REDESIGN.md và README.md đã cập nhật ✓

## Lịch sử các bản sửa trước

- **Bản sửa #2**: bỏ footer Tài nguyên + Pháp lý, sửa điều hướng tab cuộn tới panel đích.
- **Bản sửa #3**: wire nút test email với ô input CRON_SECRET + thêm tooltip hover cho biểu đồ.
- **Bản sửa #4**: bỏ ô input CRON_SECRET, thêm endpoint public `/api/test-email` (không cần secret, throttle 1 mail/60s/IP, người nhận cố định). Nút test email thành 1 chạm. (Xem chi tiết trong commit/git history; bản Phần C này giữ nguyên endpoint `/api/test-email` đó.)

## Để revert brand

Nếu muốn đổi tên thương hiệu, chỉ cần trong `index.html`:
- Đổi `<title>` và text brand "EcoRide" sang tên mới.
- Đổi `manifest.webmanifest`: name/short_name, `theme_color` và `background_color` theo bảng màu mới.
- Đổi `sw.js`: cache name sang version mới.
- Đổi `icon.svg` nếu muốn đổi mark.

# REDESIGN — Nhật ký thay đổi giao diện

Backend `api/index.py` và hợp đồng API (`/api/prices`, `/api/history`, `/api/health`, `/api/test-email`) giữ nguyên. Chỉ `index.html` và nội dung chữ trên giao diện thay đổi.

## Lý do sửa bản redesign trước

Bản redesign trước dựng giao diện như landing page SaaS (hero, vòng orbit, gradient, glow, 5 tab, trang "Hệ thống") cho một công cụ chỉ có hai việc: tính tiền xăng và xem giá. Nó lấy cảm hứng từ các site trưng bày hiệu ứng, không phải từ các trang tra cứu giá xăng, nên người dùng phải đi qua phần trang trí mới tới công cụ.

## Tham chiếu

Các trang cùng nhóm tra cứu giá xăng, chỉ lấy cách sắp xếp, không lấy quảng cáo:

- Webgia, giá bán lẻ Petrolimex (webgia.com/gia-xang-dau): H1 nói thẳng nội dung kèm giờ cập nhật, bảng giá ngay đầu trang, nguồn dưới bảng.
- MoMo, bảng giá xăng dầu (momo.vn/tien-ich-giao-thong/gia-xang): đoạn dẫn ngắn, bảng giá, công cụ ước tính chi phí, giải thích chu kỳ cập nhật.

## Cấu trúc trang

1. Thanh điều hướng: tên sản phẩm bằng chữ, 3 liên kết (Tính tiền, Giá và lịch sử, Cảnh báo email).
2. H1 "Tính tiền xăng theo giá hôm nay" kèm dòng giá hiệu lực và nguồn.
3. Máy tính ngay dưới H1.
4. Bảng giá hiện tại: loại, giá (đ/lít), thay đổi so với kỳ trước.
5. Trang Giá và lịch sử: biểu đồ E5/E10 và bảng các kỳ giá.
6. Footer một dòng: ghi chú giá tham chiếu và link nguồn.

## Quy tắc hình thức

| Yếu tố | Chuẩn dùng |
|---|---|
| Font | Một họ font hệ thống; số dùng `tabular-nums` |
| Nền | Sáng, phẳng; tối theo `prefers-color-scheme`, không có nút đổi |
| Màu | Một màu nhấn xanh lá; đỏ/xanh chỉ dùng cho tăng/giảm giá |
| Bo góc | 6px |
| Bóng, glow, gradient | Không dùng |
| Icon | Không dùng emoji hay ký tự trang trí |
| Chuyển động | Chỉ chuyển màu 150ms ở nút và link |
| Nhãn | Không dùng eyebrow IN HOA hay badge |
| Bố cục | Một cột tối đa 960px; bảng dùng `<table>`; chỉ máy tính là card |

## Thay đổi so với bản trước

- 5 tab giảm còn 3 trang; bỏ hero, 4 KPI card, quick calculator trùng lặp, trang "Hệ thống" và hướng dẫn cấu hình Vercel (nội dung chuyển sang `README.md`).
- Sửa các chi tiết sai: lịch cron (thực tế hai cron hằng ngày theo `vercel.json`), dòng "Cache Policy" (không có cache trong `api/index.py`), "FastAPI 3.0" (3.0.0 là version của app), ký tự lạc trong câu tiếng Việt, trạng thái "OK/Live" ghi sẵn.
- Chế độ demo: banner vàng ở đầu trang; dữ liệu mẫu có nhãn "Dữ liệu mẫu, không phải giá thật" ở dòng giá, biểu đồ và bảng. Khi API lịch sử lỗi mà API giá chạy, trang báo lỗi thay vì hiện dữ liệu mẫu.
- Viết lại chữ theo giọng trung tính: câu ngắn, không tính từ đánh giá, không trộn tiếng Anh khi có từ Việt.
- `sw.js`: cache `ecoride-static-v3`. `manifest.webmanifest` và `icon.svg`: đổi sang màu nhấn xanh lá. `public/` đồng bộ với root.

## Giữ nguyên

Hai chế độ tính (số tiền ra số lít, số lít ra số tiền), 6 mức tiền nhanh, 5 phép tính gần nhất trong `localStorage`, biểu đồ hai đường E5/E10 có tooltip khi rê chuột, bảng lịch sử, nút cập nhật giá, nút gửi email thử.

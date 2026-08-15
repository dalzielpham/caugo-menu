# Menu Cầu Gỗ — bản web tĩnh

Thực đơn À La Carte 2026 dưới dạng site tĩnh, deploy trên Vercel.
Không dùng PDF.js, không flipbook — chỉ là ảnh WebP responsive tải lười.

## Cấu trúc

```
index.html        ← sinh tự động bởi build.py, KHÔNG sửa tay
build.py          ← PDF → WebP + sinh index.html
sections.json     ← bản đồ "số trang → tên chương" cho thanh điều hướng
source/menu.pdf   ← file PDF gốc
covers/           ← bìa trước và bìa sau, nằm ngoài PDF
pages-v2/w800/*.webp  ← bản cho điện thoại
pages-v2/w1400/*.webp ← bản cho desktop / màn retina
vercel.json       ← cache header
```

## Cập nhật menu

1. Thay `source/menu.pdf` bằng bản mới.
2. Nếu thứ tự chương thay đổi, sửa `sections.json`.
3. Chạy:

```bash
pip install Pillow
sudo apt install poppler-utils   # cần pdftoppm

python3 build.py
git add -A && git commit -m "update menu 2026" && git push
```

Vercel tự deploy sau khi push.

## Deploy lần đầu

```bash
git init && git add -A && git commit -m "init"
gh repo create caugo-menu --private --source=. --push
```

Rồi vào vercel.com → Add New Project → import repo này.
Framework Preset: **Other**. Không cần build command, không cần output directory.

## Ghi chú kỹ thuật

- `RENDER_DPI = 150` trong build.py là điểm cân bằng. Tăng lên 200 nếu chữ nhỏ
  trên trang danh sách bị rỗ, nhưng dung lượng tăng ~60%.
- Ảnh trong `pages/` được set cache 1 năm `immutable`. Vì vậy khi đổi menu
  phải chạy lại build.py để ghi đè file cùng tên — trình duyệt cũ có thể còn
  cache. Nếu đổi menu lớn, đổi tên thư mục thành `pages-v2/` cho chắc.
- Thanh CTA gọi `tel:` và `m.me` — cả hai mở app native trên điện thoại.


## Bìa trước và bìa sau

Hai ảnh bìa không nằm trong file PDF nên được ghép riêng, khai báo ở đầu build.py:

```python
COVER_FRONT = "covers/cover-front.png"   # chèn trước trang 1
COVER_BACK  = "covers/cover-back.png"    # chèn sau trang cuối
```

Thay bìa: ghi đè hai file trong `covers/` rồi chạy lại build.py. Đặt `None`
nếu muốn bỏ bìa.

Lưu ý: số trang trong `sections.json` tính SAU khi đã ghép bìa. Thêm hay bỏ
bìa trước sẽ làm lệch toàn bộ bản đồ chương mục.

Ảnh bìa xuất từ phần mềm thiết kế có 1px bán trong suốt ở cạnh phải và cạnh
dưới. `CROP_RIGHT_PX` và `CROP_BOTTOM_PX` cắt bỏ, tránh vạch trắng mờ.


## Vì sao thư mục tên là `pages-v2`

Ảnh được cache 1 năm với cờ `immutable` — trình duyệt sẽ KHÔNG kiểm tra lại.
Nếu giữ nguyên tên `pages/` mà đổi nội dung (ví dụ chèn thêm bìa làm mọi
trang lùi một bậc), khách đã từng xem menu sẽ thấy ảnh cũ ở số thứ tự mới,
tức là menu lẫn lộn hoàn toàn.

Đổi tên thư mục sinh ra URL mới, cache cũ không còn khớp, khách luôn thấy
đúng bản mới.

**Quy tắc:** mỗi lần thay đổi làm lệch thứ tự trang (thêm/bớt trang, chèn
bìa), tăng số trong `PAGES_URL` ở đầu build.py: `pages-v3`, `pages-v4`…
đồng thời sửa `source` trong `vercel.json` cho khớp.

Nếu chỉ thay ảnh một trang mà giữ nguyên tổng số và thứ tự, không cần đổi.

Thư mục `pages/` cũ trên GitHub (nếu còn) không còn được dùng tới. Có thể
xoá cho gọn, hoặc để nguyên cũng không ảnh hưởng tốc độ trang — khách không
bao giờ tải tới chúng.

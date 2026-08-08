# Menu Cầu Gỗ — bản web tĩnh

Thực đơn À La Carte 2026 dưới dạng site tĩnh, deploy trên Vercel.
Không dùng PDF.js, không flipbook — chỉ là ảnh WebP responsive tải lười.

## Cấu trúc

```
index.html        ← sinh tự động bởi build.py, KHÔNG sửa tay
build.py          ← PDF → WebP + sinh index.html
sections.json     ← bản đồ "số trang → tên chương" cho thanh điều hướng
source/menu.pdf   ← file PDF gốc
pages/w800/*.webp ← bản cho điện thoại
pages/w1400/*.webp← bản cho desktop / màn retina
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

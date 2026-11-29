# Nội dung Bài viết & Đầu tư

Mỗi mục là 1 thư mục: `posts/` (Bài viết) và `invest/` (Đầu tư). Cách thêm một bài:

1. Tạo file Markdown `posts/<slug>.md` — `slug` viết thường, không dấu, nối bằng gạch ngang. Ví dụ `posts/ngan-hang-q3-2026.md`.
2. Khai báo bài trong `posts/index.json`:

```json
[
  {
    "slug": "ngan-hang-q3-2026",
    "title": "Ngành ngân hàng Q3/2026: lợi nhuận tăng 20%",
    "date": "2026-11-26",
    "category": "Ngân hàng",
    "summary": "Một câu tóm tắt hiện trong danh sách bài."
  }
]
```

- `category` dùng để lọc bài theo mục (tự hiện thành nút lọc khi có từ 2 mục).
- Bài mới nhất tự xếp lên đầu theo `date`.
- Bài sẽ có địa chỉ `/bai-viet/<slug>` (hoặc `/dau-tu/<slug>`).

Mục Đầu tư dùng y hệt, khai báo trong `invest/index.json` dạng `{ "items": [ ... ] }` hoặc mảng `[ ... ]`.

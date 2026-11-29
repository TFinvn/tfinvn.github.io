# TFin

Web phân tích đầu tư, chạy tĩnh trên GitHub Pages (không cần máy chủ, không đăng nhập).

## Bản đồ trang (định tuyến bằng dấu #)
| Địa chỉ | Trang |
|---|---|
| `#/` | Trang chủ |
| `#/so-lieu/<ngành>/<tong-quan\|chi-tiet\|so-sanh>` | Số liệu ngành: `ngan-hang`, `chung-khoan`, `bat-dong-san`, `doanh-nghiep-khac` (sắp có). Chi tiết 1 mã: `?ma=MBB` |
| `#/bai-viet`, `#/bai-viet/<slug>` | Bài viết |
| `#/dau-tu`, `#/dau-tu/<slug>` | Đầu tư |
| `admin.html` | Quản trị: bật/tắt biểu đồ |

## Cấu trúc thư mục
```
index.html            khung chung: menu chính + vùng nội dung
admin.html            trang quản trị (bật/tắt biểu đồ, lưu thẳng vào GitHub)
assets/css, assets/img
vendor/               Chart.js, marked
js/main.js            khai báo trang + menu chính
js/router.js          định tuyến bằng dấu #
js/lib/               format.js, dom.js, charts.js (biểu đồ + logo mờ)
js/pages/             home.js, data.js (Số liệu), content.js (Bài viết & Đầu tư)
js/sectors/           cấu hình từng ngành
js/admin.js           trang quản trị
data/sectors/*.json   số liệu ngành (sinh từ file Excel)
config/display.json   bật/tắt biểu đồ (trang quản trị ghi vào đây)
content/posts, content/invest   bài viết (Markdown + index.json), xem content/README.md
scripts/              bộ đọc Excel, chụp màn hình kiểm tra
```

## Cập nhật số liệu mỗi quý
| Ngành | Lệnh |
|---|---|
| Ngân hàng | `python3 -I scripts/extract_bank.py "File Ngân hàng Q?.xlsm" data/sectors/bank.json` |
| Chứng khoán | `python3 -I scripts/extract_securities.py "File Chứng khoán Q?.xlsm" data/sectors/securities.json` |
| Bất động sản | `python3 -I scripts/extract_realestate.py "File Bất động sản Q?.xlsx" data/sectors/realestate.json` |

Sau đó tăng `TFIN_VERSION` trong `index.html` (để trình duyệt không giữ số cũ), rồi đẩy lên GitHub. Thêm chỉ số/ngành mới: chạy `python3 -I scripts/make_display_config.py` để bổ sung mục vào `config/display.json`.

## Trang quản trị `admin.html`
- Lần đầu trên mỗi máy: nhập tài khoản/kho/nhánh (tự đoán từ địa chỉ web) và một **GitHub fine-grained token** chỉ có quyền *Contents: Read and write* cho kho này. Token chỉ lưu trên trình duyệt của máy đó; bấm "Ngắt kết nối GitHub" để xoá.
- Bỏ tick → *Lưu thay đổi* → GitHub tự cập nhật web sau khoảng 1–3 phút.

## Lưu ý
- GitHub Pages miễn phí yêu cầu kho công khai → mã nguồn và số liệu ai cũng xem được.
- Đường dẫn trong web đều là tương đối, chạy được cả ở `<tên>.github.io` lẫn `<tên>.github.io/<kho>/` và tên miền riêng.

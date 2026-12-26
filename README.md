# GP4 Vision · Theo dõi mã QR trên khuôn

Phần giao diện giám sát trong đồ án robot Yaskawa GP4. Đầu đọc Omron V430-F giải mã QR. Chương trình Python nhận mã qua TCP và lấy ảnh gần nhất qua HTTP để hiển thị trên trình duyệt. Phần điều khiển chuyển động của robot nằm ngoài kho này.

## Cách hoạt động

- **Theo dõi tự động** — Khi PLC kích đầu đọc, ứng dụng nhận kết quả qua cổng TCP 10002. Mở giao diện không tự gửi lệnh chụp.
- **Chụp thủ công** — Nút **Chụp và đọc QR** gửi yêu cầu đến camera qua cổng TCP 10001.
- **Hiển thị kết quả** — Mã `1` và `2` tương ứng với hai loại khuôn. Giao diện phân biệt trường hợp không đọc được mã và mã nằm ngoài danh sách.

Có lúc camera trả mã trước khi ảnh mới xuất hiện. Chương trình so sánh dữ liệu ảnh giữa hai lần nhận và thử tải lại ảnh mà không phát thêm lệnh chụp. Hai ảnh giống hệt nhau có thể khiến chương trình chưa xác nhận được ảnh mới.

## Chạy trên máy tính

1. Cài Python 3.9 trở lên. Chương trình chỉ dùng thư viện chuẩn.
2. Kiểm tra địa chỉ camera trong [app.py](app.py) cùng địa chỉ TCP và liên kết WebLink trong [index.html](index.html). Chỉ kết nối thiết bị bạn có quyền sử dụng.
3. Trên Windows, chạy [Mo_GP4.cmd](Mo_GP4.cmd) hoặc mở terminal tại thư mục dự án và chạy `python app.py`.
4. Trình duyệt mở tại `http://127.0.0.1:8080/`. Nhấn `Ctrl+C` trong terminal để dừng chương trình.

Bạn có thể mở trực tiếp [index.html](index.html) sau khi tải về để xem bố cục giao diện. Khi mở theo cách này, nút chụp bị vô hiệu hóa. Để xem kết quả thực tế cần có máy chủ Python và đầu đọc đã cấu hình.

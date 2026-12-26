# GP4 Vision · Đọc mã QR trên khuôn

Giao diện theo dõi hai loại khuôn trong đồ án robot Yaskawa GP4. Camera Omron V430-F giải mã QR. Python nhận chuỗi kết quả qua TCP, tải ảnh qua HTTP rồi gửi cả hai về trình duyệt.

![Ảnh chụp giao diện mô phỏng khi nhận mã 1](demo.png)

## Xem thử khi không có camera

Mở [index.html](index.html) sau khi tải thư mục về máy. Trên Windows cũng có thể mở [Mo_GP4.cmd](Mo_GP4.cmd). Khi chưa cấu hình địa chỉ camera, ứng dụng chạy ở chế độ mô phỏng.

Dùng danh sách **Tình huống mô phỏng** để chuyển giữa bốn trường hợp.

| Dữ liệu mẫu | Kết quả hiển thị |
|---|---|
| Mã 1 | Khuôn 1, ký tự ASCII `0x31` |
| Mã 2 | Khuôn 2, ký tự ASCII `0x32` |
| Mã 3 | Mã ngoài danh sách |
| Không đọc được | Xóa kết quả cũ và báo không đọc được mã |

Ảnh QR và kết quả trong demo được chuẩn bị sẵn. Demo chạy ngay trong trình duyệt và không gửi lệnh đến thiết bị.

## Phần kết nối camera

[app.py](app.py) dùng thư viện chuẩn Python. Trong chế độ thiết bị, mở trang chỉ theo dõi kết quả. Khi người dùng bấm nút chụp, chương trình gửi một yêu cầu chụp tới camera. Nếu ảnh chưa đổi, chương trình thử tải lại ảnh và tránh dùng lại ảnh cũ.

Một trường hợp cần chú ý là camera trả về mã trước khi ảnh mới xuất hiện. Chương trình so sánh nội dung ảnh trước và sau lượt đọc. Hai ảnh giống hệt nhau có thể khiến giao diện báo chưa có ảnh mới. Đây là giới hạn của cách so sánh theo dữ liệu ảnh.

Địa chỉ camera được đọc từ biến môi trường cục bộ `GP4_CAMERA_IP`. Chỉ đặt biến này khi dùng thiết bị tương thích đã được phép sử dụng. Chạy `python app.py` để mở giao diện cục bộ. Trước lần chạy demo, bỏ biến này hoặc mở thẳng `index.html`.

Phạm vi kho mã là giao diện và chương trình nhận dữ liệu. Chương trình PLC và quỹ đạo chuyển động của robot nằm ngoài phạm vi này.

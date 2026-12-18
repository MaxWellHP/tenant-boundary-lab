# Học cách kiểm tra phân quyền trong 15 phút

Mở file `docs/report.html` đã tải về bằng trình duyệt, chọn **Tiếng Việt**.
Bạn có thể xem ngay, không cần cài Python. Mỗi ô lấy kết quả từ một lượt chạy
riêng với dữ liệu giả. Đổi ô chỉ đổi kết quả đang xem.

## 1. Thử làm người review trước khi xem đáp án

David là nhân viên ở North và là người duyệt ở South. Alice là người duyệt ở North.
Nhân viên chỉ được đọc hóa đơn của mình. Người duyệt có thể đọc mọi hóa đơn
trong công ty hiện tại nhưng không được duyệt hóa đơn do chính mình lập.

1. Chọn **Đọc**, hàng David tại North, cột 102. Vì sao David không đọc được hóa đơn của Alice?
2. Chọn **Duyệt**, cột 201. So sánh hai hàng của David. Tên người dùng có thay đổi không?
3. Vẫn ở **Duyệt**, chọn hàng Alice, cột 102. Vì sao quyền duyệt vẫn chưa đủ?
4. So sánh cột 999 với hóa đơn bị ẩn. Người gọi có thấy lý do chi tiết như người học không?

Trong phiên bản điện thoại, tiêu đề 102 là viết tắt của INV-102.

## 2. Đối chiếu với code

Mở [service.py](../boundary/service.py). Lần theo ba hàm theo thứ tự sau.

- `resolve` tìm tài khoản và công ty từ phiên do hệ thống cấp. Vai trò lấy từ dữ liệu hiện tại.
- `valid` chỉ chấp nhận hai trường `action` và `invoice`. Tự gửi thêm `username` sẽ bị từ chối.
- `decide` tìm hóa đơn trong công ty của phiên rồi kiểm tra chủ sở hữu và quyền duyệt.

`not_found` có thể có nghĩa là không tồn tại hoặc không được xem.
`conflict` ở đây có nghĩa là người đủ quyền đang yêu cầu duyệt lại hóa đơn đã duyệt.
Bảng chỉ hiển thị lý do nội bộ để minh họa. Người gọi không nhận lý do này.

## 3. Tự tạo bằng chứng

Trong thư mục dự án, chạy lần lượt các lệnh sau.

```sh
python -m boundary demo
python -m boundary.review
python -m unittest -v
python -m boundary check
```

Lệnh đầu chạy liên tiếp sáu yêu cầu. Vì dùng chung dữ liệu, lần duyệt thứ hai
của David ở South nhận kết quả khác lần đầu. Trong báo cáo mỗi ô dùng bộ dữ liệu
mới nên việc bấm lại không tạo ra giao dịch.

Tự viết một nhận xét tiếng Anh trước khi mở [bài mẫu](review.md).
Có thể dùng khung này và thay phần trong ngoặc bằng dữ liệu bạn đã kiểm tra.

> I expected [result] for [session and invoice], but suggestion [A/B] returned
> [result]. The missing check is [condition]. I would verify the fix by [test].

Bạn đã hiểu bài khi giải thích được vì sao cùng một người có thể nhận hai quyết định
khác nhau, tìm được một ca cấp quyền sai của từng phương án và nêu được ca hợp lệ
phải tiếp tục được phép sau khi sửa.

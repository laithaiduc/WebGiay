# Tuấn Anh Store

[Truy cập website](https://webgiay-woad.vercel.app/) · [Mã nguồn bản Vercel](https://github.com/laithaiduc/WebGiay/tree/webgiay-vercel) · [Hướng dẫn cài đặt](https://github.com/laithaiduc/WebGiay/blob/webgiay-vercel/README.md#chạy-trên-windows)

## Tổng quan

Tuấn Anh Store là ứng dụng mua sắm và sưu tầm sneaker. Người dùng có thể xem giày từ nhiều góc, thử phối đồ trên nhân vật 3D và quản lý những đôi mình sở hữu trong một tủ giày riêng.

![Phòng phối đồ 3D trên website Tuấn Anh Store](https://raw.githubusercontent.com/laithaiduc/WebGiay/webgiay-vercel/docs/screenshots/outfit-studio.jpg)

### Khám phá bản đang chạy

- **[Cửa hàng](https://webgiay-woad.vercel.app/)** có 27 mẫu giày thuộc 8 loại và [6 bộ sưu tập](https://webgiay-woad.vercel.app/collections/). Có thể lọc theo cỡ, màu, giá và loại giày trước khi xem sản phẩm ở chế độ 3D.
- **[Tủ giày cá nhân](https://webgiay-woad.vercel.app/closet/)** lưu những đôi đã nhận hoặc thêm thủ công. Người dùng có thể sắp xếp các ngăn, tùy chỉnh đèn, theo dõi lượt sử dụng và lưu những đôi muốn mua vào tủ mơ ước.
- **[Outfit Studio](https://webgiay-woad.vercel.app/closet/#studio)** cho phép phối giày với áo, quần và phụ kiện, đổi màu, xoay nhân vật 360° và xuất ảnh. Sau khi đăng nhập, bạn có thể thử giày mẫu ngay cả khi tủ còn trống.
- **[Cộng đồng](https://webgiay-woad.vercel.app/closet/community/)** hiển thị những tủ được chủ sở hữu công khai. Giá mua và lịch sử đơn hàng luôn được giữ riêng.

Bản triển khai dùng **Django 6**, **Django REST Framework**, **Three.js** và **PostgreSQL trên Neon**. Website ghi nhận đơn hàng, chưa tích hợp cổng thanh toán trực tuyến. Giày chưa có mô hình GLB được minh họa từ ảnh.

## Chọn mã nguồn

Nhánh `main` lưu phiên bản backend trước đây. Để chạy cả cửa hàng, tủ giày và phòng phối đồ như trên Vercel, lấy nhánh [`webgiay-vercel`](https://github.com/laithaiduc/WebGiay/tree/webgiay-vercel).

```sh
git clone --branch webgiay-vercel https://github.com/laithaiduc/WebGiay.git
cd WebGiay
```

Hai nhánh có lịch sử migration khác nhau. Khi thử bản mới, hãy dùng cơ sở dữ liệu riêng. Xem [README của bản triển khai](https://github.com/laithaiduc/WebGiay/blob/webgiay-vercel/README.md) để cài đặt, kiểm thử và cấu hình Vercel.

Giao diện của phiên bản trước được lưu tại [FrontendShoeWeb-](https://github.com/laithaiduc/FrontendShoeWeb-).

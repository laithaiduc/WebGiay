# Tuấn Anh Store

[Mở cửa hàng](https://webgiay-woad.vercel.app/) · [Bộ sưu tập](https://webgiay-woad.vercel.app/collections/) · [Phối đồ 3D](https://webgiay-woad.vercel.app/closet/#studio) · [API sản phẩm](https://webgiay-woad.vercel.app/api/products/)

## Tổng quan

Tuấn Anh Store là cửa hàng sneaker có tủ giày cá nhân và phòng phối đồ 3D. Bạn có thể tìm giày theo môn thể thao, xem mẫu từ nhiều góc rồi thử phối với quần áo. Sau khi bạn xác nhận đã nhận hàng, đôi giày sẽ xuất hiện trong tủ cùng đúng cỡ đã mua.

![Phòng phối đồ với nhân vật 3D, giày, áo, quần và phụ kiện tùy chọn](docs/screenshots/outfit-studio.jpg)

### Trải nghiệm trong vài phút

1. Mở [danh mục giày chạy bộ cỡ 42](https://webgiay-woad.vercel.app/?category=running&size=42#products). Chọn **Xem 3D** và kéo để xoay giày. Danh mục mẫu có 27 sản phẩm, 8 loại giày và 6 bộ sưu tập.
2. [Tạo tài khoản](https://webgiay-woad.vercel.app/register/) và mở **Tủ giày → Phối đồ**. Khi tủ trống, bạn có thể thử giày mẫu, đổi màu áo, quần và phụ kiện, xoay nhân vật 360° rồi tải ảnh PNG.
3. Để lưu một bộ đồ, vào **Bộ sưu tập → Thêm giày** trong tủ. Bạn có thể chọn mẫu có sẵn hoặc nhập một đôi mua ở nơi khác. Trở lại phòng phối đồ, chọn đôi vừa thêm, đặt tên và bấm **Lưu outfit**.

![Tủ giày thử nghiệm với sáu đôi giày, đèn từng ngăn và tùy chọn gợi ý giày](docs/screenshots/closet.jpg)

Tủ mặc định ở chế độ riêng tư. Bạn có thể kéo thả để sắp xếp giày, theo dõi lượt đi, mở khóa chủ đề và xem tổng kết năm. **Tủ mơ ước** lưu mẫu cùng cỡ muốn mua dưới dạng hologram. Khi chia sẻ tủ, giá mua, ghi chú và lịch sử đơn hàng vẫn được giữ riêng.

**Phạm vi bản triển khai.** Hệ thống ghi nhận đơn hàng và hỗ trợ xác nhận đã nhận hàng thủ công. Chưa tích hợp thanh toán trực tuyến hoặc theo dõi vận chuyển. Nhân vật dùng vóc dáng cố định. Giày chưa có tệp GLB được dựng gần đúng từ ảnh.

### Cấu trúc dự án

| Thành phần | Vai trò |
| --- | --- |
| [cart/](cart/) | Danh mục, bộ lọc, tài khoản, giỏ hàng, đơn hàng, giao diện Django và REST API |
| [closet/](closet/) | Tủ cá nhân, quyền chia sẻ, trang phục, huy hiệu và tổng kết năm |
| [frontend/](frontend/) | Mã nguồn Three.js, trình dựng hình bằng CPU và công cụ tạo nhân vật |
| [static/](static/) | JavaScript đã đóng gói, CSS, phông chữ, ảnh sản phẩm và mô hình 3D |
| [tuananhstore/](tuananhstore/) | Cấu hình Django, định tuyến, SQLite khi phát triển và PostgreSQL trên Vercel |

Nhánh `webgiay-vercel` chứa mã của bản đang chạy. Nếu tải dự án lần đầu, dùng lệnh sau rồi thực hiện các bước cài đặt bên dưới.

```sh
git clone --branch webgiay-vercel https://github.com/laithaiduc/WebGiay.git
cd WebGiay
```

## Chạy trên Windows

Cần Python 3.12 trở lên. Dự án đã được kiểm thử với Python 3.13. Khi đã có môi trường `venv`, bỏ qua bước tạo môi trường.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py seed_store
.\venv\Scripts\python.exe manage.py runserver
```

Mở [cửa hàng](http://127.0.0.1:8000/) hoặc [trang quản trị](http://127.0.0.1:8000/admin/). Lệnh `seed_store` thêm các mẫu còn thiếu theo đường dẫn ảnh và tạo bộ sưu tập theo slug. Tạo tài khoản quản trị bằng `python manage.py createsuperuser` trong môi trường đã kích hoạt.

## Tài khoản khách hàng

- [Đăng ký](http://127.0.0.1:8000/register/) với tên đăng nhập, email và mật khẩu. Tài khoản tạo qua API cũng dùng được tại [trang đăng nhập](http://127.0.0.1:8000/login/) với tên đăng nhập và mật khẩu.
- Sau khi đăng nhập, bấm vào chữ cái ở góc phải để mở [hồ sơ](http://127.0.0.1:8000/profile/), xem [đơn hàng](http://127.0.0.1:8000/profile/orders/) hoặc [đăng xuất](http://127.0.0.1:8000/logout/). Trang xác nhận đăng xuất chỉ kết thúc phiên sau khi gửi POST.
- Hồ sơ lưu họ tên, email, số điện thoại và địa chỉ. [Đổi mật khẩu](http://127.0.0.1:8000/profile/password/) cần mật khẩu hiện tại. Địa chỉ trong hồ sơ chưa được dùng để giao hàng.
- Đăng nhập hoặc đăng ký trên web gộp giỏ khách và mục yêu thích vào tài khoản. Nếu trùng sản phẩm và cỡ, số lượng được cộng lại tới 99 đôi và có thông báo khi vượt giới hạn. Lịch sử chỉ gồm đơn đặt bằng tài khoản đó, không chuyển các đơn đã đặt khi là khách.
- Khi cập nhật bản cũ, cài lại requirements.txt để có Pillow và chạy `python manage.py migrate` cho cả cart và closet. Người dùng đã có tài khoản không cần đăng ký lại.

## Virtual Sneaker Closet

- Mỗi tài khoản có một [tủ riêng](http://127.0.0.1:8000/closet/). Bấm **Thêm giày** để chọn mẫu có sẵn hoặc khai báo giày mua bên ngoài. Ảnh tùy chọn nhận JPG, PNG hoặc WebP tối đa 2 MB và 16 megapixel. Hệ thống lưu bản WebP tối đa 1.200 px mỗi chiều, bỏ thông tin EXIF.
- Trong [Đơn hàng](http://127.0.0.1:8000/profile/orders/), bấm **Đã nhận hàng**. Quản trị viên cũng có thể xác nhận trong Orders. Mỗi đôi trong đơn của tài khoản vào một ngăn. Xác nhận lại không thêm trùng. Đơn khách vãng lai không gán cho tài khoản. Cửa hàng chưa kết nối đơn vị vận chuyển để xác minh giao hàng.
- [Tủ mơ ước](http://127.0.0.1:8000/closet/#dream) lưu riêng từng mẫu và cỡ EU, độc lập với danh sách yêu thích. Thêm từ tủ hoặc trang sản phẩm. Khi nhận đúng mẫu và cỡ, hologram chuyển thành đôi đã sở hữu. Thông báo giảm giá và có lại cỡ hiển thị trong tủ sau khi tải lại. Cần lưu sản phẩm qua Admin hoặc `Product.save()` để kích hoạt thông báo. Cập nhật hàng loạt bằng `QuerySet.update()` bỏ qua tín hiệu này.
- Kéo tay nắm hoặc bấm vào đó để chọn ngăn. Bấm vào giày để ghi lượt đi, đánh giá, ghi chú, cập nhật bảo hành, chỉnh LED riêng hoặc mua lại mẫu có bán. **Hôm nay đi giày gì?** tính theo dịp, thời tiết và tông màu do bạn chọn, kết hợp lịch sử sử dụng.
- Chọn **Xem 3D** ngay trong chi tiết giày có liên kết với sản phẩm của cửa hàng. Tính năng này dùng chung trình xem với trang sản phẩm, áp dụng cho cả tủ mơ ước và tủ công khai. Đóng trình xem để tiếp tục chỉnh sửa ghi chú.
- Mục **Tùy chỉnh** có bảy chủ đề. Sáu cấp có mốc 0, 50, 120, 240, 420 và 700 XP. Mỗi đôi nhận qua đơn cộng 50 XP, đôi thêm tay cộng 20 XP, đánh giá sao cộng 15 XP mỗi đôi, mỗi outfit cộng 20 XP và hồ sơ đủ họ tên, email, điện thoại, địa chỉ cộng 50 XP. XP và huy hiệu tính theo dữ liệu hiện còn, có thể giảm khi xóa. Chọn **Huy hiệu** để xem điều kiện mở khóa.
- [Phối đồ 3D](http://127.0.0.1:8000/closet/#studio) hiển thị nhân vật mặc áo, quần, phụ kiện và đôi giày đã chọn. Tủ trống có thể thử giày mẫu trước. Cần ít nhất một đôi trong bộ sưu tập để lưu outfit. Nút **Xem 3D** mở lại bộ đã lưu, kể cả trên trang được chia sẻ.
- Kéo ngang hoặc dùng phím mũi tên để xoay 360°. Bấm **Tự xoay** để xem liên tục. Dùng nút + và − hoặc chụm hai ngón để thu phóng. Kéo dọc sau khi phóng to để thay đổi vùng nhìn. **Chân dung** đưa máy ảnh đến khuôn mặt và vai, **Giày** chuyển đến cận cảnh chân, **Đặt lại** hoặc Home trở về toàn thân. Nút máy ảnh lưu PNG 1080 × 1350 theo góc đang xem.
- Nhân vật dùng [tài nguyên MakeHuman và trang phục đã chỉnh sửa](frontend/character-assets.md). Trình duyệt tải khoảng 1,87 MB mô hình và vật liệu từ máy chủ của cửa hàng khi mở phòng thử. Nếu thiếu tệp nhân vật, phòng thử dùng mẫu 3D đơn giản.
- Nhân vật và trang phục là mô hình minh họa theo một vóc dáng cố định, không đo độ vừa vặn. Với GLB, nên cung cấp một chiếc giày có trục Y hướng lên, mũi hướng -X hoặc +Z. Giày chỉ có ảnh dùng hình khối ước lượng.
- Nếu trình duyệt không khởi tạo được WebGL 2, Outfit Studio tự vẽ cùng mô hình 3D bằng CPU lên Canvas. Bạn vẫn xoay, thay đồ, xem cận cảnh và chụp ảnh được. Chuyển động có thể chậm hơn và ánh sáng có thể khác. Bản phối 2D chỉ xuất hiện trong khung thử đồ nếu không thể chạy trình xem 3D.
- [Wrapped](http://127.0.0.1:8000/closet/#wrapped) tính theo năm chọn từ những đôi còn trong tủ, có ngày mua trước hoặc trong năm đó. Lượt dùng ban đầu được ghi vào ngày mua. Các lần bấm **Đã đi hôm nay** được ghi theo ngày thực tế. Ảnh PNG tải về mặc định ẩn tổng giá.
- Có thể tải ảnh PNG 1080 × 1350 của outfit đã lưu ngay cả khi tủ riêng tư. Ảnh gồm tên outfit, hình trang phục, ảnh giày, tên giày và màu. Tải ảnh không thay đổi trạng thái chia sẻ trên web.
- Khi bật công khai, [Cộng đồng](http://127.0.0.1:8000/closet/community/) hiển thị tủ, tên và ảnh giày đã sở hữu, cỡ, màu cùng các outfit được cho phép chia sẻ. Thành viên có thể thả tim hoặc theo dõi. Giá mua, ghi chú, đánh giá, lượt dùng, tủ mơ ước và đơn hàng luôn riêng tư. Chuyển tủ về riêng tư cũng tắt chia sẻ từng outfit. Để gửi liên kết cho bạn bè ngoài máy, cần triển khai website ở địa chỉ họ truy cập được.

## Danh mục và bộ sưu tập

- Cơ sở dữ liệu mới có 27 mẫu thuộc 8 loại sau khi chạy migrate và seed_store. Với bản cũ đã có 3 đôi, chạy lại hai lệnh này để bổ sung 24 mẫu TA và 6 bộ sưu tập. Lệnh giữ tên, giá và cỡ đã chỉnh, bổ sung màu chính còn trống cho ba mẫu gốc. Nếu đã xóa mẫu demo hoặc đổi đường dẫn ảnh, chạy lại lệnh sẽ tạo lại mẫu theo đường dẫn ban đầu.
- Mở [Bộ sưu tập](http://127.0.0.1:8000/collections/) để xem các chủ đề. Quản trị viên tạo bìa và nội dung trong Collections, sau đó chọn một hoặc nhiều bộ sưu tập trong Products. Chỉ bộ sưu tập có sản phẩm mới xuất hiện trong danh sách. Ba bộ đầu tiên theo mã được giới thiệu trên trang chủ.
- Trong Products, nhập màu chính và cỡ EU nhỏ nhất, lớn nhất. Điền **Cỡ tạm hết** như `[39, 42]` để loại các cỡ hết hàng khỏi bộ lọc và ngăn mua. Hệ thống chưa trừ tồn theo số lượng. Đặt **Giá trước giảm** cao hơn giá hiện tại để hiện viền giảm giá trong tủ mơ ước. Đánh dấu **Phiên bản giới hạn** cho huy hiệu Rare Hunter.
- Nút Bộ lọc kết hợp loại giày, màu chính, giá và cỡ EU. Có thể chọn nhiều loại và nhiều màu. Ví dụ [giày chạy bộ cỡ 42](http://127.0.0.1:8000/?category=running&size=42#products). Điều kiện lọc được giữ trong URL khi sắp xếp và phân trang.
- Các tham số tương ứng của [API sản phẩm](http://127.0.0.1:8000/api/products/?category=running&size=42) gồm `q`, `category`, `color`, `size`, `price` (under-1, 1-2, 2-3, over-3 theo triệu đồng), `collection` (slug) và `sort` (asc, desc). Lặp lại category hoặc color để chọn nhiều giá trị.
- 24 mẫu TA là dữ liệu minh họa. Tên mẫu, giá, cỡ và hình ảnh cần được đối chiếu trước khi bán. Ảnh nằm trong `static/images/catalog/`. Xem [prompt tạo ảnh](frontend/catalog-prompts.md).

## Sản phẩm và chế độ 3D

- Trường `image` lưu đường dẫn tương đối trong thư mục `static/`, ví dụ `images/gtcut.jpg`. Chọn ảnh ngang, mũi hướng sang trái, nền trắng.
- Bấm **Xem 3D** ở trang chủ hoặc trang chi tiết. Kéo, cuộn hoặc chụm hai ngón tay để điều khiển. Khi vùng xem có tiêu điểm, dùng phím mũi tên, +, − và Home. Esc đóng cửa sổ.
- Trong Admin → Products, chọn sản phẩm rồi tải lên trường `model_3d` một tệp GLB 2.0 tự chứa, tối đa 20 MB. Nên dùng hình học và texture nhúng tiêu chuẩn, không nén Draco, Meshopt hoặc KTX2. Trang chỉ tải Three.js và mô hình khi mở trình xem.
- Nếu chưa có GLB hoặc không tải được, trình xem dựng mô hình minh họa từ ảnh ngang. Ba mẫu gốc có đường viền trong `frontend/shoe.js`, 24 mẫu TA dùng dữ liệu đường viền và màu dây trong `frontend/catalog.json`. Ảnh khác dùng khung giày chung. Hai mặt dùng chung ảnh, chiều rộng, dây, lót và đế được ước lượng. Cần GLB thật để thể hiện chính xác mọi góc. Khi WebGL 2 không hoạt động, trình xem giày cũng hỗ trợ dựng 3D bằng CPU.
- Đã đóng gói `static/js/viewer.js` và phông chữ cục bộ. Khi sửa mã Three.js, chạy `npm ci` rồi `npm run build`.

## Dữ liệu và cấu hình

Mặc định dùng SQLite trong `db.sqlite3`. Để dùng PostgreSQL, đặt biến môi trường trước khi chạy migrate và khởi động lại máy chủ. Sao lưu dữ liệu trước khi nâng cấp.

```powershell
$env:POSTGRES_DB = "tuananhstore_db"
$env:POSTGRES_USER = "postgres"
$env:POSTGRES_HOST = "localhost"
$env:POSTGRES_PORT = "5432"
# Cấp POSTGRES_PASSWORD qua môi trường hoặc trình quản lý bí mật.
.\venv\Scripts\python.exe manage.py migrate
```

- Migration 0003 giữ các giỏ và đơn cũ ở trạng thái chưa gán chủ. Chỉ quản trị viên mới thấy chúng. Kiểm tra lại danh mục cũ vì giá trị mặc định là Bóng rổ.
- Khi triển khai, đặt `DJANGO_DEBUG=0`, cấp `DJANGO_SECRET_KEY` mới và đặt `DJANGO_ALLOWED_HOSTS` theo tên miền, phân cách bằng dấu phẩy. Đổi mật khẩu PostgreSQL cũ từng lưu trong mã nguồn. Chỉ đặt `CORS_ALLOWED_ORIGINS` cho các nguồn tin cậy.
- Dùng HTTPS, chạy `python manage.py collectstatic`, phục vụ `/static/` từ `staticfiles/` và `/media/` từ `media/`. Cấu hình máy chủ trả GLB với MIME `model/gltf-binary`. Sao lưu cả thư mục media và cơ sở dữ liệu.

## Triển khai Vercel

Ứng dụng chạy Django qua WSGI trên Python 3.13 ở Singapore. Khi sửa Three.js, chạy `npm run build` để cập nhật `static/js/viewer.js` trước khi triển khai. Vercel thu thập tệp tĩnh từ Django. Tệp `.vercelignore` loại dữ liệu SQLite trên máy, môi trường ảo, thư mục kiểm thử và bản dự án lồng bên trong.

- Bản xem thử dùng `vercel deploy --prod --env CATALOG_PREVIEW=1 --build-env CATALOG_PREVIEW=1`. Danh mục SQLite độc lập được tạo trong lúc build. Bản này cho phép xem và phối đồ với giày mẫu, chặn đăng nhập, cập nhật dữ liệu và đặt hàng. Biến này chỉ được cấp cho lần triển khai xem thử.
- Để chạy bản đầy đủ, đặt `DJANGO_SECRET_KEY` dạng Sensitive và liên kết PostgreSQL qua `DATABASE_URL` hoặc `POSTGRES_URL` trong môi trường Production. Triển khai bằng `vercel deploy --prod` khi không đặt `CATALOG_PREVIEW`. Lệnh build chạy migration và chỉ thêm sản phẩm mẫu nếu danh mục trống. Không tự động chuyển dữ liệu khách hàng từ máy phát triển.
- Các tên miền do Vercel cấp lấy từ biến hệ thống. Khai báo tên miền riêng trong `DJANGO_ALLOWED_HOSTS` nếu có. Trên Vercel, tệp GLB do quản trị viên tải lên lưu trong PostgreSQL, giới hạn 4 MiB mỗi tệp. Ảnh tủ giày vẫn lưu cùng từng đôi và sử dụng quyền xem của tủ.

## API và kiểm thử

- GET `/api/products/` và `/api/products/<id>/` trả dữ liệu công khai. Chỉ nhân viên có quyền ghi.
- POST `/api/add-to-cart/` nhận `{"product_id":1,"size":40,"quantity":1}`. POST `/api/add-multiple-to-cart/` nhận danh sách tối đa 100 mục. Hỗ trợ cỡ EU 30–50 và 1–99 đôi mỗi cỡ.
- GET `/api/cart-items/` trả giỏ hiện tại. POST `/update-quantity/<id>/`, `/delete-item/<id>/` và `/checkout/` thay đổi giỏ. Đặt hàng ghi nhận đơn và giá tại thời điểm đặt, chưa thu tiền qua cổng thanh toán.
- Trình duyệt gửi cookie phiên và CSRF token với các thao tác POST. Ứng dụng dùng JWT lấy token tại `/api/token/`, gửi `Authorization: Bearer <access>`. GET `/api/orders/` yêu cầu đăng nhập và giới hạn theo chủ đơn, nhân viên có thể xem toàn bộ.
- Chạy `python manage.py test` để kiểm thử Django. Để kiểm thử giao diện, cài Chrome và `python -m pip install playwright`, sau đó chạy `python manage.py test cart.browser_checks closet.browser_checks`. Các bài kiểm thử dùng cơ sở dữ liệu thử nghiệm. Đặt `$env:CLOSET_SCREENSHOTS="1"` trong PowerShell nếu muốn lưu ảnh tủ thử nghiệm vào `.qa/`.

## Tham khảo thiết kế

[Taste Skill](https://github.com/Leonxlnx/taste-skill), [Vercel Web Design Guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) và [Awesome DESIGN.md](https://github.com/VoltAgent/awesome-design-md).

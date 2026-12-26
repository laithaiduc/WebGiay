# Nhân vật Outfit Studio

Dự án dùng dữ liệu tạo hình và vật liệu [MakeHuman Community](https://static.makehumancommunity.org/about/license.html) thuộc phạm vi [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Tệp dựng sẵn nằm trong `static/closet/model/`. Django phục vụ trực tiếp các tệp này. Khi dùng cửa hàng, trình duyệt không cần kết nối dịch vụ tạo người, tải gói nguồn hoặc gửi ảnh người dùng đi đâu.

## Dựng lại tài nguyên

Chỉ cần bước này nếu thay đổi hình học hoặc bản đồ vật liệu. Từ thư mục gốc dự án, lưu các tệp dưới đây trong `.qa/` theo đúng tên ở cột đầu. Giữ nguyên gói ZIP. Các giá trị SHA-256 giúp xác định đúng phiên bản nguồn khi nhánh chính thay đổi.

| Tệp đầu vào | SHA-256 |
| --- | --- |
| [base.obj](https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/3dobjs/base.obj) | `8E761E6624B8F54536409135D1636DA63B32486A90D4897F84E121D144F6FB4C` |
| [asian-male-young.target](https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/targets/macrodetails/asian-male-young.target) | `ED2E8C191CB6B87B4A2D97C80486ACB2604FA549316C7AA2A738A5D5A14334DC` |
| [caucasian-male-young.target](https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/targets/macrodetails/caucasian-male-young.target) | `70E228BA7164737DAE664454394536FC5935FA48D333C1A97D77E2DC6EACC5F5` |
| [default_weights.mhw](https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/rigs/default_weights.mhw) | `0F3641D651AE3D00AD6B4CCEE43142EDB109D3BD909D27D9E4139EF1BEED8625` |
| [mh.zip](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip) | `B542127A8E25547C7C29C19F2D1D2ADB9A664C80396ECD694095DBC8028A0107` |

Sau khi cài các thư viện Python trong `requirements.txt`, chạy lệnh sau.

```powershell
.\venv\Scripts\python.exe -B frontend/build-character.py .qa
```

Script trộn hai hình mẫu nam trưởng thành theo tỉ lệ 76/24, chỉnh tay và chân bằng trọng số khớp, loại bỏ phần cơ thể khuất dưới đồ, giữ tọa độ UV và tính pháp tuyến trước khi tách đường nối. Các bộ `male_casualsuit02`, `04`, `06` được chỉnh lại thành ba kiểu áo và ba kiểu quần. Bộ tệp gồm `studio.glb` và chín bản đồ WebP cho da, mắt, tóc, lông mày, lông mi và vải. GLB chứa từng phần riêng để phối trong ứng dụng. Mở mỗi GLB bằng trình xem thông thường sẽ thấy nhiều lớp quần áo chồng lên nhau.

## Chỉnh cách hiển thị

- `human.js` chọn từng lớp, áp vật liệu và thêm bo cổ, lai áo, mũ, túi, tất và hình in. `tryon.js` ghép giày, đặt đèn và điều khiển góc nhìn. Đây là một vóc dáng và tư thế cố định, chưa mô phỏng lực tác động lên vải hay đo kích thước người dùng.
- Sau khi sửa JavaScript, chạy `npm ci` nếu thiếu thư viện rồi `npm run build`. Cần triển khai cùng lúc thư mục mô hình và gói `static/js/viewer.js`.
- Để kiểm tra trên Chrome với Playwright đã cài, chạy `python manage.py test closet.browser_checks.VirtualCloset` trong môi trường ảo. Đặt `$env:CLOSET_SCREENSHOTS="1"` trước khi chạy để lưu ảnh kiểm tra vào `.qa/`. Ca kiểm tra mất tệp mô hình chủ động chặn yêu cầu GLB và có thể ghi lỗi tải tài nguyên trong nhật ký thử nghiệm.

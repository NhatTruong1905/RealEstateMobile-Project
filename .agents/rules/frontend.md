---
trigger: always_on
description: "Quy tắc bắt buộc khi thiết kế, chỉnh sửa hoặc refactor frontend web/mobile và chiến lược ưu tiên Web trước."
---

# Quy tắc phát triển Frontend & Chế độ Web-First

Áp dụng cho `real_estate_frontend-web/` và `real_estate_frontend-mobile/`.

## 1. Chiến lược giai đoạn hiện tại: Web-First, Mobile-Deferred

- Hiện dự án tập trung hoàn thiện và chuẩn hóa **`real_estate_frontend-web`** trước; phần **`real_estate_frontend-mobile` (Flutter)** sẽ triển khai/refactor ở giai đoạn sau dựa trên tài liệu bàn giao.
- **Không tự ý sửa mã nguồn trong `real_estate_frontend-mobile/`** khi đang làm việc trên Web, Backend hoặc AI, trừ khi người dùng yêu cầu rõ ràng thực hiện cho Mobile.
- Khi có bất kỳ thay đổi nào ở `real_estate_frontend-web/` (hoặc thay đổi API/hợp đồng dữ liệu ở `real-estate-backend/` và `real-estate-ai/` có tác động tới client), **bắt buộc** cập nhật tài liệu bàn giao theo quy tắc tại [web-to-mobile-handoff.md](web-to-mobile-handoff.md) trước khi kết thúc lượt trả lời.

## 2. Quy tắc kiểm thử & Chất lượng mã Frontend

- Không tự tạo thư mục test mới và không tự viết thêm unit test, trừ khi người dùng yêu cầu rõ ràng.
- Không tự xóa hoặc sửa các test hiện có chỉ để áp dụng quy tắc này.
- Kiểm chứng mọi thay đổi trên Web bằng lệnh `build`, `lint` (TypeScript/ESLint/Oxlint) và kiểm tra trực quan/thao tác thực tế trên trình duyệt khi công cụ hỗ trợ.
- Chỉ ghi nhận một tính năng là **"Đã triển khai trên Web"** trong tài liệu bàn giao sau khi đã thay đổi mã thực tế và vượt qua bước kiểm tra `build`/`lint`.

## 3. Tổ chức mã nguồn khi phát triển mở rộng (Scale-Ready)

- **Trên Web (`real_estate_frontend-web/src/`)**: Ưu tiên tách biệt hiển thị (UI) khỏi xử lý trạng thái/mạng (headless custom hooks & API adapters). Tuân thủ luồng phụ thuộc một chiều `app -> pages/screens -> features -> entities -> shared`; dữ liệu và component dùng chung giữa nhiều nghiệp vụ (như `Property`, `PropertyCard`, `Session`) đặt ở tầng dùng chung/`entities`, tránh để các `features` import chéo nhau.
- **Khi đến giai đoạn làm Mobile (`real_estate_frontend-mobile/lib/`)**: Luôn đọc [WEB_TO_MOBILE_HANDOFF.md](../../docs/handoffs/WEB_TO_MOBILE_HANDOFF.md) trước khi sửa mã; không viết thêm logic mới vào `lib/mixin/api/` hay biến toàn cục (như `globalProperties`, `userFavoriteIds`), mà chuyển sang `ApiClient` tập trung + `Repository` + State Notifier/Controller.

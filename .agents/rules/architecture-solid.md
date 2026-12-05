---
trigger: model_decision
description: "Định hướng kiến trúc SOLID và cấu trúc thư mục mở rộng (Scale-Ready) cho 4 phân hệ Backend, AI, Web và Mobile khi refactor hoặc thêm tính năng lớn."
---

# Định hướng Kiến trúc SOLID & Cấu trúc Thư mục Mở rộng

Áp dụng khi thiết kế module mới, tách God-class hoặc thực hiện refactor kiến trúc theo lộ trình tại [SOLID_ARCHITECTURE_REDESIGN.md](../../docs/researchs/SOLID_ARCHITECTURE_REDESIGN.md).

## 1. Nguyên tắc chung toàn Monorepo (`Strangler Fig`)
- Chuyển đổi cuốn chiếu từng luồng nghiệp vụ, giữ tương thích API hiện hành và luôn kiểm chứng `build`/`lint` sau mỗi chặng; không đập đi viết lại đồng loạt.
- Chuẩn hóa phản hồi lỗi REST API từ Backend về một định dạng thống nhất (`ProblemDetail` RFC 7807) để Web và Mobile không phải đoán lỗi theo đường dẫn URL.
- Lưu trữ đặc tả hợp đồng dùng chung tại `contracts/` (nếu tạo mới) và bàn giao hành vi client tại `docs/handoffs/`.

## 2. Cấu trúc mục tiêu theo từng phân hệ

### A. `real_estate_frontend-web` (Feature-Sliced thực dụng)
- Thứ tự phụ thuộc một chiều nghiêm ngặt: `app` → `pages` (hoặc `screens`) → `features` → `entities` → `shared`.
- **`shared/`**: Chỉ chứa hạ tầng kỹ thuật (`api/httpClient`, `lib/sse`, `ui/` nguyên tử, formatters) — tuyệt đối không rẽ nhánh theo nghiệp vụ trong `http.ts`.
- **`entities/`**: Chứa kiểu dữ liệu, base API và UI hiển thị cốt lõi dùng chung nhiều nơi (`property/`, `user/`), giúp các `features/*` **không import chéo lẫn nhau**.
- **`features/`**: Đóng gói từng hành động nghiệp vụ (`auth`, `property-filter`, `toggle-favorite`, `post-property`, `assistant-chat`) với custom hook xử lý state riêng và component trình bày gọn nhẹ.

### B. `real_estate_frontend-mobile` (Khi bước sang giai đoạn Mobile)
- Giữ nguyên chất lượng hiển thị/UI sẵn có, tập trung dọn tầng dữ liệu & trạng thái:
  - Dùng duy nhất 1 `ApiClient` (dựa trên `Dio` + Auth Interceptor) tại `lib/core/network/`; loại bỏ dần `lib/mixin/api/*` và gói `http` trùng lặp.
  - Thay biến toàn cục (`globalProperties`, `userFavoriteIds`) và việc đọc `SharedPreferences` rải rác bằng `SessionController` & `FavoritesController` tập trung.
  - Đồng bộ tên `entities/` và `features/` tương ứng 1-1 với Web để chuyển giao nghiệp vụ nhanh nhất; chỉ tạo abstract interface cho Repository khi thực sự có nhiều nguồn dữ liệu/strategy.

### C. `real-estate-backend` (Pragmatic Modular Monolith)
- Chia theo miền nghiệp vụ `modules/{auth, property, user, catalog, interaction}` + `shared/`.
- Không ép buộc 4 lớp cứng nhắc cho module CRUD đơn giản (`catalog`), nhưng tách rõ **CQRS nhẹ + Domain Events (`@TransactionalEventListener`) + Ports/Adapters** ở các module phức tạp (`property`, `auth`).
- Không lưu trạng thái phiên/OTP trong RAM (`ConcurrentHashMap`) để đảm bảo scale ngang nhiều instance; tách bạch controller REST (`web/api`) và Admin Thymeleaf (`web/admin`).

### D. `real-estate-ai` (Clean RAG Pipeline)
- Khởi tạo dependency tập trung qua FastAPI `lifespan` (`bootstrap.py`), bỏ biến singleton toàn cục.
- Tách bạch luồng ghi chỉ mục (`PropertyIndexWriter`) và luồng đọc tìm kiếm (`HybridPropertyRetriever`), dùng Connection Pool cho Postgres kèm GIN Index cho tìm kiếm từ khóa.
- Tách thư mục `prompts/` và `evals/` độc lập với `adapters/` để dễ tinh chỉnh prompt và đo kiểm chất lượng RAG.

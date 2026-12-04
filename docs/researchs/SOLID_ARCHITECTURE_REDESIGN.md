# Đề Xuất Tái Thiết Kế Kiến Trúc & Design Pattern Theo Chuẩn SOLID

> **Phạm vi áp dụng**: Toàn bộ monorepo `real-estate-platform` gồm `real-estate-backend` (Spring Boot), `real-estate-ai` (FastAPI RAG), `real_estate_frontend-web` (React + TypeScript) và `real_estate_frontend-mobile` (Flutter).
> **Mục tiêu**: Chỉ rõ **những thư mục, tệp mã nguồn và nghiệp vụ cụ thể** đang vi phạm nguyên lý SOLID, đồng thời đề xuất **Design Pattern + cấu trúc thư mục mới** khả thi để chuyển đổi dần (Strangler Fig) mà không làm gián đoạn hệ thống đang vận hành.

---

## 1. Bức Tranh Tổng Thể Hiện Trạng & Điểm Nghẽn SOLID

Qua rà soát toàn bộ mã nguồn của 4 phân hệ, dự án đã có một số điểm sáng ở các module viết mới (ví dụ `services/storage/ObjectStorage` → `R2ObjectStorage`, `services/property/PropertyIndexSender` → `RabbitPropertyIndexSender` ở Backend, hay tách bước `chunking` / `retrieval` ở AI). Tuy nhiên, phần lớn mã nguồn cốt lõi vẫn đang gặp 5 nhóm vấn đề kiến trúc điển hình:

| Nguyên lý SOLID | Biểu hiện thực tế nổi bật trong dự án | Hệ quả khi mở rộng / bảo trì |
| :--- | :--- | :--- |
| **S — Single Responsibility (SRP)** | `PropertyServiceImpl` (inject 12 dependency), `APILoginController` (tự gọi HTTP Facebook/Google + tạo user + ký JWT), `QdrantParentStore` (quản lý schema + gọi HTTP backend + embed + hybrid search), `PostPropertyScreen.tsx` (474 dòng), `ChatService.dart` (God Singleton). | Sửa một chi tiết nhỏ (ví dụ đổi rule duyệt tin, đổi format mail, đổi storage) dễ làm hỏng luồng khác trong cùng class. |
| **O — Open/Closed (OCP)** | Chuỗi `if` nối tiếp khi lọc tin (`PropertyServiceImpl`), phân nhánh OAuth theo từng hàm cứng trong controller, `if llm_provider == "gemini"` trong `llm_client.py`, dịch lỗi theo `path` cứng trong `http.ts`. | Mỗi lần thêm tiêu chí tìm kiếm, thêm nhà cung cấp OAuth (Apple/Zalo) hoặc thêm model AI phải sửa trực tiếp vào class trung tâm. |
| **L — Liskov Substitution (LSP)** | `PropertyService.createOrUpdateProperty()` trả `void` nhưng âm thầm mutate ngược đối tượng đầu vào bằng `BeanUtils.copyProperties(saved, request)` để phục vụ form Admin, khác hẳn hợp đồng bất biến của các hàm `saveOwnedProperty()` trong cùng interface. | Client gọi qua interface dễ gặp side-effect ngoài dự đoán; khó thay thế implementation khi viết test hoặc tách module. |
| **I — Interface Segregation (ISP)** | `PropertyService` gom chung hành vi của Khách, Chủ tin, Nhân viên duyệt tin và cả Tin yêu thích; `UserService` vừa kế thừa `UserDetailsService` (Spring Security) vừa gánh CRUD Admin và Profile khách; Mobile dùng `ApiPropertyMixin` kéo hàng chục hàm API vào mọi màn hình. | Màn hình/controller chỉ cần 1 hành vi đọc nhưng bị phụ thuộc vào toàn bộ các hàm ghi/xóa/duyệt không liên quan. |
| **D — Dependency Inversion (DIP)** | `APILoginController` gọi thẳng `HttpURLConnection` & SDK Google; `EmailServiceImpl` phụ thuộc cứng `ResendMailClient`; `OtpServiceImpl` khóa cứng `ConcurrentHashMap` trong RAM; Mobile `Mixin` gọi thẳng `http`, `SharedPreferences` và `GoogleSignIn` ngay trong tầng UI. | Khó unit test độc lập, không thể scale ngang nhiều instance trên Railway (mất OTP trong RAM), tầng nghiệp vụ bị trói chặt vào thư viện/hạ tầng cụ thể. |

```mermaid
flowchart TB
    subgraph Target["Kiến trúc mục tiêu chung cho từng phân hệ (Clean / Ports & Adapters)"]
        direction TB
        UI["Presentation / Delivery Layer<br/>(REST/MVC Controllers, FastAPI Routes, React Screens, Flutter Widgets)"]
        APP["Application / UseCase Layer<br/>(Commands, Queries, Orchestrators, State Controllers)"]
        DOM["Domain Layer<br/>(Entities, Value Objects, State Machines, Domain Events, Port Interfaces)"]
        INF["Infrastructure / Adapters Layer<br/>(JPA/Postgres, Qdrant, RabbitMQ, R2, Resend, OAuth SDKs, HTTP/WS Clients)"]

        UI --> APP
        APP --> DOM
        INF -. "implements Ports (DIP)" .-> DOM
    end
```

---

## 2. Phân Hệ 1: `real-estate-backend` (Spring Boot)

### 2.1. Các nghiệp vụ & thư mục đang vi phạm SOLID cần thiết kế lại

#### (A) Nghiệp vụ Quản lý, Tìm kiếm & Xét duyệt Bất động sản
- **Tệp hiện tại**:
  - `src/main/java/com/ndnt/services/PropertyService.java`
  - `src/main/java/com/ndnt/services/impl/PropertyServiceImpl.java`
  - `src/main/java/com/ndnt/controllers/api/APIPropertyController.java`
  - `src/main/java/com/ndnt/controllers/admin/PropertyController.java`
- **Vấn đề cụ thể**:
  1. **God Service (`SRP`)**: `PropertyServiceImpl` tiêm 12 dependency (`PropertyRepository`, `PropertyConverter`, `FavoritePropertyService`, `ImageStorageService`, `AddressParseService`, `WardRepository`, `PropertyAccess`, `PropertyMailOutbox`, `PropertyIndexOutbox`, `UserRepository`, `PropertyTypeRepository`, `PropertyCategoryRepository`). Hàm `save(request, adminRoute, rejectedDraft)` dùng 2 cờ boolean để trộn chung 4 nghiệp vụ: khách đăng tin mới, khách sửa tin bị từ chối, admin tạo/sửa tin, và nhân viên duyệt/từ chối tin.
  2. **Interface phình to (`ISP`)**: `PropertyService` trộn lẫn truy vấn công khai, thao tác của chủ sở hữu, thao tác kiểm duyệt của Admin/Staff và cả truy vấn danh sách yêu thích (`getFavoritePropertiesByUser`).
  3. **Đóng cứng điều kiện lọc & chuyển trạng thái (`OCP`)**: 15 khối `if` tạo `Predicate` nằm cứng trong `getProperties()`; luật chuyển trạng thái `PENDING` / `PUBLISHED` / `REJECTED` / `DELETED` kiểm tra thủ công bằng chuỗi ở nhiều chỗ.
  4. **Dính chặt tác vụ phụ (`SRP`, `OCP`)**: Lưu tin phải trực tiếp gọi `mailOutbox.enqueue(...)` và `indexOutbox.enqueue(...)`. Nếu sau này thêm thông báo đẩy FCM (Mobile) hoặc ghi Audit Log, lại phải sửa hàm `save()`.
- **Design Pattern áp dụng**:
  - **CQRS nhẹ + ISP**: Tách thành 3 cổng ứng dụng rõ ràng:
    - `PropertyCatalogQuery` (tìm kiếm công khai, xem chi tiết).
    - `SellerPropertyUseCase` (đăng tin, lưu nháp bị từ chối, gửi duyệt lại, xóa tin chính chủ).
    - `PropertyModerationUseCase` (phê duyệt, từ chối kèm lý do, gỡ tin vi phạm, phân công nhân viên).
  - **State Pattern (hoặc Rich Domain State trong `PropertyStatus`)**: Đóng gói luật chuyển trạng thái hợp lệ (`submit()`, `approve(reviewer)`, `reject(reviewer, reason)`, `resubmit()`, `softDelete()`) ngay trong đối tượng miền, loại bỏ hoàn toàn cờ `boolean adminRoute, boolean rejectedDraft`.
  - **Specification Pattern**: Tách bộ lọc động sang lớp `PropertySearchSpecification` độc lập.
  - **Domain Events + Observer (`ApplicationEventPublisher` & `@TransactionalEventListener(phase = BEFORE_COMMIT)`)**: Phát sự kiện miền (`PropertySubmittedEvent`, `PropertyApprovedEvent`, `PropertyRejectedEvent`, `PropertyContentUpdatedEvent`, `PropertyDeletedEvent`). Các listener của Mail Outbox và AI Index Outbox tự động bắt sự kiện và ghi bảng outbox trong cùng transaction.

#### (B) Nghiệp vụ Xác thực, Đăng nhập MXH (Google/Facebook) & Quên mật khẩu OTP
- **Tệp hiện tại**:
  - `src/main/java/com/ndnt/controllers/api/APILoginController.java`
  - `src/main/java/com/ndnt/services/UserService.java` & `services/impl/UserServiceImpl.java`
  - `src/main/java/com/ndnt/services/impl/OtpServiceImpl.java`
  - `src/main/java/com/ndnt/services/impl/EmailServiceImpl.java` & `services/ResendMailClient.java`
- **Vấn đề cụ thể**:
  1. **Controller ôm trọn logic hạ tầng & nghiệp vụ (`SRP`, `DIP`, `OCP`)**: `APILoginController` trực tiếp khởi tạo `GoogleIdTokenVerifier`, tự mở `HttpURLConnection` gọi `graph.facebook.com`, tự parse JSON bằng `Gson`, tự sinh số điện thoại giả (`"gg_..."`, `"fb_..."`) + mật khẩu ngẫu nhiên và phát hành JWT.
  2. **Lưu trạng thái OTP trong bộ nhớ tiến trình (`DIP`, khả năng mở rộng)**: `OtpServiceImpl` dùng `ConcurrentHashMap` lưu OTP và ResetToken. Khi redeploy hoặc chạy nhiều replica trên Railway, người dùng đang nhập OTP sẽ bị báo lỗi không hợp lệ.
  3. **Hai cơ chế gửi mail song song & phụ thuộc cứng (`DIP`, `DRY`)**: `EmailServiceImpl` inject trực tiếp class cụ thể `ResendMailClient`, trong khi `services/property/` lại định nghĩa interface `PropertyMailer` riêng.
  4. **Vi phạm `ISP` & lộ Entity ở `UserService`**: Vừa kế thừa `UserDetailsService`, vừa lộ `UserEntity findEntityByIdentifier(...)` ra tầng Controller, vừa gộp chung CRUD quản trị viên (hardcode mật khẩu mặc định `"123456"`) với hồ sơ người dùng.
- **Design Pattern áp dụng**:
  - **Strategy + Factory Pattern (`OAuthIdentityProvider`)**: Tạo port `OAuthIdentityProvider` nhận loại provider (`GOOGLE`, `FACEBOOK`, mở rộng `APPLE`, `ZALO`) và trả về `VerifiedExternalProfile`. Các adapter `GoogleTokenVerifierAdapter` và `FacebookGraphAuthAdapter` nằm ở tầng `infrastructure/security/oauth`.
  - **Repository / Store Port cho OTP (`PasswordResetChallengeStore`)**: Tách interface lưu trữ mã OTP/ResetToken; cung cấp adapter DB/Redis cho môi trường production và In-Memory cho test.
  - **Adapter Pattern thống nhất cho Mail (`MailSenderPort`)**: Hợp nhất `EmailService` và `PropertyMailer` về một cổng `MailSenderPort` duy nhất, với `ResendMailAdapter` là implementation hạ tầng.
  - **Tách nhỏ UseCase người dùng (`ISP`)**: `AuthenticationUseCase`, `PasswordRecoveryUseCase`, `UserProfileUseCase`, `AdminUserUseCase`, và `SpringSecurityUserDetailsAdapter`.

#### (C) Nghiệp vụ Phản hồi HTTP, Validation & Tách biệt Admin Thymeleaf với REST API
- **Tệp hiện tại**: `controllers/admin/*`, `controllers/api/*`, `converter/*`, `controlleradvices/*`.
- **Vấn đề cụ thể**: Cách trả lỗi đang phân mảnh (nơi trả chuỗi thuần, nơi trả `Map`, nơi trả `ResponseDTO`, nơi ném `PropertyProblem` theo chuẩn ProblemDetail); `APIPropertyController` viết hàm `switch (error.getField())` thủ công để dịch lỗi kiểu dữ liệu.
- **Design Pattern áp dụng**:
  - **Adapter riêng cho từng kênh giao tiếp**: Web MVC (`admin`) và REST (`api`) gọi chung các UseCase trả về **Immutable Result/Record** (xóa bỏ kiểu hàm `void` dùng `BeanUtils.copyProperties` ghi đè ngược tham số đầu vào).
  - **Centralized Exception Translation (`@RestControllerAdvice` thống nhất)**: Chuẩn hóa toàn bộ lỗi REST về một cấu trúc duy nhất (ProblemDetail / `ApiErrorResponse`).

### 2.2. Cấu trúc thư mục đề xuất cho `real-estate-backend` (Package-by-Feature + Clean Layers)

Thay vì gom tất cả vào `controllers/`, `services/impl/`, `converter/`, `repositories/` cấp gốc, chuyển dần sang chia theo **bounded context / nghiệp vụ**:

```text
real-estate-backend/src/main/java/com/ndnt/
├── shared/                              # Thành phần dùng chung toàn hệ thống
│   ├── error/                           # ProblemException, GlobalApiExceptionHandler
│   ├── event/                           # Giao diện DomainEvent cơ sở
│   ├── mail/                            # Port MailSenderPort + EmailMessage
│   └── storage/                         # Port ObjectStorage + ImageStorageService (giữ & chuẩn hóa từ services/storage)
├── modules/
│   ├── auth/                            # Nghiệp vụ Đăng nhập, Đăng ký, OAuth2, OTP Quên mật khẩu
│   │   ├── api/                         # AuthRestController, Request/Response DTO
│   │   ├── application/                 # LoginUseCase, RegisterUseCase, OAuthLoginUseCase, PasswordRecoveryUseCase
│   │   ├── domain/                      # OAuthIdentityProvider (Strategy port), PasswordResetChallengeStore, TokenIssuer
│   │   └── infrastructure/              # GoogleOAuthAdapter, FacebookOAuthAdapter, JwtTokenIssuer, DbOtpChallengeStore
│   ├── user/                            # Nghiệp vụ Hồ sơ cá nhân & Quản trị người dùng/nhân viên
│   │   ├── api/                         # UserProfileRestController, AdminUserMvcController
│   │   ├── application/                 # UserProfileUseCase, AdminUserManagementUseCase, StaffAssignmentUseCase
│   │   ├── domain/                      # User, Role, UserRepositoryPort
│   │   └── infrastructure/              # JpaUserRepository, SecurityUserDetailsAdapter, UserMapper
│   ├── property/                        # Nghiệp vụ Tin đăng, Tìm kiếm, Duyệt tin, Yêu thích & Đồng bộ AI/Mail
│   │   ├── api/                         # PublicPropertyRestController, SellerPropertyRestController, AdminPropertyMvcController, AIInternalPropertyController
│   │   ├── application/                 # PropertyCatalogQuery, SellerPropertyUseCase, PropertyModerationUseCase, FavoritePropertyUseCase
│   │   ├── domain/                      # PropertyAggregate, PropertyStatus (State machine), PropertyEvents, PropertySearchCriteria
│   │   └── infrastructure/              # JpaPropertyRepository, PropertySearchSpecification, AddressParseAdapter, outbox/ (Mail & RabbitMQ Index)
│   ├── catalog/                         # Nghiệp vụ Danh mục tĩnh (District, Ward, PropertyType, PropertyCategory)
│   │   ├── api/
│   │   ├── application/
│   │   └── infrastructure/
│   └── interaction/                     # Nghiệp vụ Tương tác khách hàng & Chat STOMP WebSocket
│       ├── api/                         # InteractionRestController, ChatWebSocketController, AdminInteractionMvcController
│       ├── application/                 # RecordInteractionUseCase, ChatMessagingUseCase
│       ├── domain/                      # Interaction, ChatMessage
│       └── infrastructure/              # JpaInteractionRepository, StompBrokerConfig
└── RealEstateBackendApplication.java
```

---

## 3. Phân Hệ 2: `real-estate-ai` (FastAPI Python RAG)

### 3.1. Các nghiệp vụ & thư mục đang vi phạm SOLID cần thiết kế lại

#### (A) Điều phối RAG Pipeline (`src/pipeline.py`)
- **Vấn đề (`SRP`, `DIP`)**:
  - `RAGPipeline.initialize()` trực tiếp đọc biến môi trường và khởi tạo cứng `QdrantParentStore`, `Reranker`, `create_llm`, `create_embedding`.
  - Mỗi lần gọi `prepare_context()` hoặc `_prepare_inputs()` lại `new ContextBuilder(...)` và `new ConversationManager(...)` ngay bên trong thân hàm.
  - `stream_events()` kiêm luôn logic hậu xử lý chuỗi và dùng biểu thức chính quy `r"\bProperty ID\s*:?\s*(\d+)\b"` để trích xuất thẻ bất động sản.
  - Biến singleton toàn cục `rag_service = RAGPipeline()` ở cuối file khiến `routes.py` bị buộc chặt vào instance này.
- **Design Pattern áp dụng**:
  - **Dependency Injection + Composition Root**: Khởi tạo toàn bộ dependency tại `src/bootstrap.py` (gắn vào `app.state` của FastAPI qua `lifespan` và truyền qua `Depends()`), xóa bỏ singleton toàn cục `rag_service`.
  - **Facade mỏng (`ChatOrchestrator`)**: Chỉ điều phối các collaborator đã được inject sẵn qua constructor (`ConversationAnalyzer`, `RetrievalPipeline`, `AnswerGenerator`, `CitationExtractor`).

#### (B) Lưu trữ Vector, Trạng thái Cha–Con & Đọc nguồn dữ liệu (`src/vectordb/` & `src/ingestion/`)
- **Vấn đề (`SRP`, `ISP`, `DIP`)**:
  - `QdrantParentStore` (`src/vectordb/vector_store.py`) gánh cùng lúc 4 việc: (1) kiểm tra schema & `manifest` contract, (2) chunking + gọi embedding + ghi/xóa Qdrant & Postgres (`_sync_one`), (3) tự khởi tạo client HTTP gọi Backend (`self.source = PropertySource(settings)`), và (4) tìm kiếm hybrid (dense Qdrant + lexical Postgres + RRF fusion + đối chiếu nhất quán với Backend).
  - `IndexState` (`src/vectordb/index_state.py`) tự mở kết nối TCP `pg8000` mới trên mỗi câu lệnh thay vì nhận một Connection Pool / Unit of Work trừu tượng, đồng thời trộn lẫn quản lý khóa (`pg_advisory_xact_lock`), lưu trữ cha (`parents`) và tìm kiếm toàn văn (`search_text`).
- **Design Pattern áp dụng**:
  - **CQRS / Tách vai trò Ghi và Đọc (`ISP`, `SRP`)**:
    - `PropertyIndexWriter` (phục vụ CLI sync và RabbitMQ `worker.py`): chỉ nhận dữ liệu đã chuẩn hóa, cắt chunk, embed, lưu Qdrant + Parent Store.
    - `HybridPropertyRetriever` (phục vụ API chat): chỉ thực hiện tìm kiếm dense + lexical, RRF fusion và xác thực bản ghi.
  - **Ports & Adapters (`typing.Protocol`)**: Định nghĩa `VectorStorePort`, `ParentDocumentStorePort`, `LexicalSearchPort`, `PropertySourcePort` để test offline mà không cần mock sâu vào hàm nội bộ của `qdrant_client` hay `pg8000`.

#### (C) Luồng xây dựng ngữ cảnh & Khởi tạo Model (`src/retrieval/context.py`, `src/llm/`, `src/embeddings/`)
- **Vấn đề (`OCP`, `SRP`)**:
  - `ContextBuilder.build()` nối cứng nhiều bước xử lý (chặn câu chào → tìm tin tham chiếu → hybrid search → lọc tiêu chí → lexical fusion → rerank → cắt ngân sách ký tự) và trả về các chuỗi đánh dấu đặc biệt (`"CHỈ_CHÀO_HỎI_..."`, `"KHÔNG_CÓ_BĐS_..."`) để ép prompt hiểu ngầm.
  - `create_llm()` dùng `if settings.llm_provider == "gemini"` và đọc thẳng `os.environ` cho nhánh còn lại; `create_embedding()` khóa cứng vào Gemini.
- **Design Pattern áp dụng**:
  - **Chain of Responsibility / Pipeline Steps + Typed Result (`RetrievalResult`)**: Thay magic string bằng kiểu dữ liệu tường minh (`status: GREETING | REFERENCE_NOT_FOUND | NO_MATCH | MATCHED`, kèm `documents` và `context_text`). Mỗi bước lọc/xếp hạng là một step độc lập dễ bật/tắt hoặc hoán đổi.
  - **Registry / Abstract Factory Pattern** cho `llm` và `embeddings`: Đăng ký provider theo tên trong dictionary registry, chỉ nhận dữ liệu từ đối tượng `Settings` (tuyệt đối không đọc trực tiếp `os.environ` rải rác).

### 3.2. Cấu trúc thư mục đề xuất cho `real-estate-ai`

```text
real-estate-ai/src/
├── bootstrap.py                         # Composition Root: lắp ghép DI cho FastAPI lifespan, Worker và CLI
├── config.py                            # Settings bất biến (nguồn cấu hình duy nhất)
├── domain/                              # Mô hình miền & Cổng giao tiếp (không phụ thuộc LangChain/Qdrant/FastAPI)
│   ├── models.py                        # PropertyRecord, SearchCriteria, RetrievalResult (Enum trạng thái rõ ràng), CitedProperty
│   └── ports.py                         # Protocol: LLMClientPort, EmbedderPort, VectorIndexPort, ParentStorePort, RerankerPort, PropertySourcePort
├── application/                         # Điều phối nghiệp vụ (UseCases)
│   ├── chat_usecase.py                  # Điều phối hội thoại, gọi retrieval pipeline, stream câu trả lời & trích xuất citation
│   ├── indexing_usecase.py              # Điều phối đồng bộ tin đăng (chunk -> embed -> lưu cha/con -> xóa point cũ)
│   └── retrieval_pipeline.py            # Chain các bước: GreetingGuard -> ReferenceResolver -> HybridSearch -> CriteriaFilter -> Rerank -> ContextPacker
├── adapters/                            # Triển khai cụ thể các Port ở domain/ports.py
│   ├── llm/                             # Registry + GeminiLLMAdapter, OpenAICompatibleLLMAdapter, PromptTemplates
│   ├── embeddings/                      # Registry + GeminiEmbedderAdapter, EmbeddingContract
│   ├── chunking/                        # RecursiveTextChunkerAdapter
│   ├── qdrant/                          # QdrantVectorAdapter (chỉ làm việc với Qdrant points)
│   ├── postgres/                        # PostgresConnectionPool, PostgresParentStoreAdapter, PostgresLexicalSearchAdapter
│   ├── reranker/                        # VllmHttpRerankerAdapter, NoopRerankerAdapter (Null Object Pattern khi tắt rerank!)
│   ├── backend_source/                  # HttpPropertySourceAdapter
│   └── rabbitmq/                        # PikaConsumerAdapter (cho worker)
├── api/                                 # Tầng giao tiếp HTTP (FastAPI routes, SSE serializer, Pydantic request/response)
└── cli/                                 # Lệnh vận hành dev.py, setup_check.py
```

> **Điểm nhấn Pattern**: Khi `RERANK_ENABLED=false`, thay vì để `Reranker` chứa `if not enabled: return docs` khắp nơi, dùng **Null Object Pattern** (`NoopRerankerAdapter`) giúp `retrieval_pipeline.py` hoàn toàn không cần kiểm tra cờ bật/tắt.

---

## 4. Phân Hệ 3: `real_estate_frontend-web` (React + TypeScript)

### 4.1. Các nghiệp vụ & thư mục đang vi phạm SOLID cần thiết kế lại

1. **Nghiệp vụ Đăng tin & Sửa tin bị từ chối (`src/screens/seller/PostPropertyScreen.tsx` — 474 dòng)**:
   - *Vi phạm `SRP`*: Một file gánh đồng thời tải dữ liệu tin cũ (`EditRejectedProperty`), nạp danh mục `options`, quản lý state wizard 3 bước, quản lý vòng đời `URL.createObjectURL`, đọc trực tiếp DOM `HTMLInputElement.validity`, nén ảnh `resizePropertyImage`, tạo `FormData` và render toàn bộ JSX.
   - *Thiết kế lại*: Áp dụng **Headless Hook / Presenter Pattern**:
     - Tách hook `usePropertyOptions()` và `usePropertyDraftForm(revision)` chứa toàn bộ state machine 3 bước, danh sách ảnh và submit logic.
     - Tách giao diện thành các component nhỏ đơn trách nhiệm: `PropertyBasicInfoStep`, `PropertyMediaStep`, `PropertyReviewSummaryStep`.
2. **Nghiệp vụ Trợ lý AI Chatbot (`src/components/chat/ChatWidget.tsx` & `src/services/api/chat/chatApi.ts`)**:
   - *Vi phạm `SRP` & `DIP`*: `ChatWidget.tsx` trực tiếp thao tác `localStorage`, lắng nghe sự kiện `storage` kiểm tra tên khóa cứng `"real-estate-web-token"` (phụ thuộc ngầm vào chi tiết lưu trữ của `session.ts`), quản lý `AbortController` và ghép mảnh chuỗi streaming. Trong khi đó `chatApi.ts` trộn lẫn giao thức phân tách frame SSE (`event:` / `data:`) với lời gọi `fetch` và kiểm tra kiểu dữ liệu bất động sản.
   - *Thiết kế lại*:
     - Áp dụng **Observer Pattern** trên `session` (`session.onClear(callback)`) để `ChatWidget` không bao giờ chạm vào khóa `"real-estate-web-token"`.
     - Tách bộ đọc luồng **`parseSseFrames(stream)`** dùng chung tại `shared/lib/sse.ts`.
     - Rút toàn bộ state hội thoại, lưu trữ lịch sử và hủy luồng vào custom hook **`useAssistantChat()`**; `ChatWidget` chỉ còn nhiệm vụ hiển thị.
3. **Tầng gọi HTTP dùng chung (`src/services/api/core/http.ts`)**:
   - *Vi phạm `OCP`*: Hàm hạ tầng `request<T>()` chứa câu lệnh rẽ nhánh theo đường dẫn nghiệp vụ (`path === "/auth/login"`, `path.startsWith("/auth/")`, `init.method === "POST"`) để đổi thông báo lỗi tiếng Việt.
   - *Thiết kế lại*: Áp dụng **Error Mapper Strategy** — `http.ts` chỉ xử lý kết nối, gắn Bearer token, tự đăng xuất khi `401` và ném `HttpError` chuẩn; mỗi module (`auth`, `property`, `seller`) truyền hoặc bọc `ErrorMapper` riêng cho ngữ cảnh nghiệp vụ của mình.

### 4.2. Cấu trúc thư mục đề xuất cho `real_estate_frontend-web` (Feature-Based Architecture)

```text
real_estate_frontend-web/src/
├── app/                                 # Khởi tạo ứng dụng, Router, Route guards, Global layouts (Header, Footer)
├── shared/                              # Chỉ chứa hạ tầng & UI nguyên tử không mang nghiệp vụ riêng
│   ├── api/                             # httpClient thuần túy, session store (Observer), sse stream parser
│   ├── ui/                              # LoadingButton, State, Navigation, Modal...
│   ├── lib/                             # format.ts, imageDelivery.ts, imagePrefetch.ts
│   └── styles/                          # Design tokens & base CSS
└── features/                            # Mỗi nghiệp vụ tự đóng gói API + Hook/Model + UI riêng (High Cohesion)
    ├── auth/                            # api/ (authApi, authErrorMapper), model/ (useAuth), ui/ (AuthScreen)
    ├── properties/                      # api/ (propertyApi), model/ (usePropertySearch, usePropertyDetail), ui/ (Card, Map, Gallery, Screens)
    ├── favorites/                       # api/ (favoriteApi), model/ (useFavorites), ui/ (SavedScreen, FavoriteToggleButton)
    ├── seller/                          # api/ (sellerApi), model/ (usePropertyDraftForm, useSellerProperties), ui/ (Wizard steps, SellerScreens)
    ├── account/                         # api/ (accountApi), model/ (useProfile), ui/ (AccountScreen)
    ├── assistant-chat/                  # api/ (chatApi), model/ (useAssistantChat, chatHistoryStorage), ui/ (ChatWidget, PropertySuggestionCard)
    └── support/                         # ui/ (FAQ, Terms, Privacy)
```

---

## 5. Phân Hệ 4: `real_estate_frontend-mobile` (Flutter)

Đây là phân hệ có mức độ đan xen trách nhiệm cao nhất hiện tại và cần ưu tiên chuẩn hóa kiến trúc rõ nhất.

### 5.1. Các nghiệp vụ & thư mục đang vi phạm SOLID cần thiết kế lại

#### (A) Toàn bộ thư mục `lib/mixin/api/` (`APIPropertyMixin.dart`, `ApiLoginMixin.dart`, `APIInteractionMixin.dart`, `ApiUserMixin.dart`)
- **Vấn đề nghiêm trọng (`SRP`, `ISP`, `DIP`, Global State)**:
  1. **Lạm dụng `mixin` làm tầng Data/API**: Các màn hình `StatefulWidget` trộn thẳng `with ApiPropertyMixin, ApiLoginMixin` vào `State`. Tầng giao diện bị dính chặt trực tiếp với `package:http`, `SharedPreferences`, `GoogleSignIn` (kèm `serverClientId` đặt cứng trong `ApiLoginMixin.dart:72`), `FacebookAuth` và `ChatService()`.
  2. **Biến toàn cục có thể thay đổi (`Global Mutable State`)**: `Set<int> userFavoriteIds = {};` khai báo cấp cao nhất ngoài class trong `APIPropertyMixin.dart:11`, dễ gây lệch trạng thái giữa các màn hình hoặc khi đổi tài khoản.
  3. **Lặp mã hạ tầng ở mọi hàm**: Hàng chục hàm trong 4 file mixin tự lặp lại việc mở `SharedPreferences.getInstance()`, đọc `'jwt_token'`, ghép header `'Authorization': 'Bearer $token'`, `utf8.decode(response.bodyBytes)` và `jsonDecode`.
- **Design Pattern áp dụng**:
  - **Xóa bỏ hoàn toàn `lib/mixin/api/`**, thay bằng **Repository Pattern + Authenticated HTTP Client (Decorator / Interceptor)**:
    - Tạo một `ApiClient` duy nhất tự động đính kèm token từ `SessionStorage` và xử lý giải mã UTF-8/JSON + chuẩn hóa lỗi (`ApiException`).
    - Tách các interface miền gọn nhẹ (`AuthRepository`, `PropertyRepository`, `FavoriteRepository`, `UserRepository`, `InteractionRepository`).
  - **Strategy / Adapter cho Đăng nhập MXH**: Tách `SocialAuthProvider` (`GoogleSignInAdapter`, `FacebookSignInAdapter`) nhận cấu hình từ `AppConfig` / `--dart-define`, không hardcode client ID trong logic đăng nhập.

#### (B) Nghiệp vụ Nhắn tin thời gian thực (`lib/services/ChatService.dart` cùng các file `part`)
- **Vấn đề (`SRP`, `DIP`, Singleton ôm trạng thái UI)**:
  - `ChatService` là một Singleton khổng lồ vừa quản lý kết nối socket `dart:io`, vừa tự ghép chuỗi giao thức khung `STOMP` (`CONNECT\naccept-version...`), vừa tự đọc `SharedPreferences`, vừa lưu biến tĩnh của giao diện (`static int? activeChatPropertyId`, `activeChatReceiverId`), vừa đồng bộ lịch sử qua REST fallback và local storage.
- **Design Pattern áp dụng**:
  - **Tách lớp theo trách nhiệm (`Adapter` + `Codec` + `Repository` + `State Controller`)**:
    - `StompFrameCodec`: Chỉ đóng gói/giải mã khung giao thức STOMP (thuần Dart, dễ kiểm thử).
    - `StompWebSocketClient`: Quản lý kết nối `WebSocket`, heartbeat và tự động kết nối lại.
    - `ChatRepository`: Kết hợp nguồn realtime (`StompWebSocketClient`), REST fallback và bộ nhớ phiên cục bộ (`ChatLocalSessionStore`).
    - `ChatController` / `ActiveConversationTracker`: Quản lý trạng thái hội thoại đang mở và thông báo tin nhắn chưa đọc cho UI thông qua `ValueNotifier` / `ChangeNotifier` (hoặc `Riverpod`/`Bloc`), bỏ biến `static` rời rạc.

#### (C) Tổ chức màn hình & Quản lý trạng thái (`lib/screens/*`, `lib/dto/*`)
- **Vấn đề**: Hiện tại các file màn hình cha (`Home.dart`, `PropertyList.dart`, `PostProperty.dart`, `Auth.dart`) vừa giữ toàn bộ biến trạng thái bất đồng bộ (`isLoading`, `error`, danh sách dữ liệu), vừa gọi mixin mạng, rồi truyền hàng loạt callback xuống `*_view.dart`.
- **Design Pattern áp dụng**: **MVVM / Presentation-Controller (`ChangeNotifier` hoặc `Riverpod`)**:
  - Màn hình (`*_screen.dart` / `*_view.dart`) chỉ lắng nghe đối tượng `ViewState` bất biến (`loading`, `data`, `error`) từ `Controller`/`ViewModel` và gửi hành động của người dùng lên.

### 5.2. Cấu trúc thư mục đề xuất cho `real_estate_frontend-mobile`

```text
real_estate_frontend-mobile/lib/
├── app/                                 # Khởi tạo app, Dependency Injection container, Router, Theme
├── core/                                # Hạ tầng dùng chung toàn ứng dụng
│   ├── config/                          # AppConfig (đọc --dart-define cho URL API/AI/WS & OAuth Client IDs)
│   ├── network/                         # ApiClient (tự gắn Bearer token, decode UTF-8, map ApiException)
│   ├── storage/                         # SessionStorage interface + SecureSessionStorageAdapter
│   ├── stomp/                           # StompFrameCodec + StompWebSocketClient (tách khỏi nghiệp vụ chat)
│   └── utils/                           # PriceFormatter, Validators thuần hàm
└── features/                            # Chia theo đúng miền nghiệp vụ tương đồng với Web & Backend
    ├── auth/
    │   ├── domain/                      # AuthRepository, SocialAuthStrategy, AuthSession
    │   ├── data/                        # RemoteAuthRepository, GoogleAuthStrategy, FacebookAuthStrategy
    │   └── presentation/                # AuthController, ForgotPasswordController, screens & widgets
    ├── properties/
    │   ├── domain/                      # Property, PropertyFilter, PropertyRepository
    │   ├── data/                        # RemotePropertyRepository, PropertyDtoMapper
    │   └── presentation/                # HomeController, PropertyListController, PropertyDetailController, views
    ├── favorites/
    │   ├── domain/                      # FavoriteRepository
    │   ├── data/                        # RemoteFavoriteRepository
    │   └── presentation/                # FavoritesStateNotifier (thay thế biến toàn cục userFavoriteIds!), SaveNewsScreen
    ├── seller/
    │   ├── domain/                      # SellerPropertyRepository,SellerCustomerRepository
    │   ├── data/                        # RemoteSellerRepository
    │   └── presentation/                # PostPropertyController, SellerPropertiesController, SellerOverviewController, views
    ├── live_chat/
    │   ├── domain/                      # ChatMessage, ChatRepository
    │   ├── data/                        # HybridChatRepository (STOMP + REST + LocalSessionStore)
    │   └── presentation/                # ChatRoomController, UnreadBadgeNotifier, ChatScreen
    ├── ai_assistant/
    │   ├── domain/                      # AssistantStreamRepository
    │   ├── data/                        # SseRagChatRepository (tái cấu trúc từ RagChatService)
    │   └── presentation/                # RagChatController, RagChatModal
    └── profile/
        ├── domain/                      # UserProfileRepository
        ├── data/                        # RemoteUserProfileRepository
        └── presentation/                # ProfileController, AccountScreen, UserProfileScreen, ChangePasswordScreen
```

---

## 6. Đồng Bộ Hợp Đồng Giữa Các Phân Hệ Cấp Monorepo

Khi nhìn ở cấp độ toàn dự án `real-estate-platform/`, có 3 điểm giao cắt đang gây lặp code và dễ lệch hành vi giữa Backend – AI – Web – Mobile:

1. **Chuẩn hóa một định dạng lỗi REST API duy nhất**:
   - Hiện Web (`http.ts`) và Mobile (`APIPropertyMixin.dart`) đều phải viết hàm phỏng đoán lỗi vì Backend trả lẫn lộn `String`, `Map<String, String>`, `ResponseDTO` và `ProblemDetail`.
   - **Giải pháp**: Thống nhất Backend trả chuẩn **RFC 7807 ProblemDetail** (kèm `code` và `fields: Record<string, string>` khi lỗi dữ liệu đầu vào) cho tất cả `/api/**`. Web và Mobile chỉ cần đúng 1 `ProblemDetailParser` ở tầng `core/network`.
2. **Hợp đồng dữ liệu nội bộ Backend ↔ AI (`/api/internal/ai`) & SSE v2 (`/api/chat-rag/v2/stream`)**:
   - Ghi nhận rõ schema JSON tại `docs/integrations/` (hoặc xuất `openapi.json`) để khi Backend thêm trường bất động sản mới, cả `AIPropertySourceService` (Java) và `PropertyRecord` (Python) cùng đối chiếu trên một hợp đồng duy nhất.
3. **Đồng bộ quy tắc kiểm tra dữ liệu đăng tin (Validation Rules)**:
   - Bộ giới hạn giá, diện tích, số tầng/phòng, số lượng ảnh tối đa (5 ảnh JPG/PNG) nên được mô tả tập trung trong tài liệu hợp đồng để `PropertyRequestDTO`/`PropertyDTO` (Backend), `propertyValidation.ts` (Web) và `Validators` (Mobile) luôn khớp nhau.

---

## 7. Lộ Trình Chuyển Đổi An Toàn Theo Từng Giai Đoạn (Strangler Fig)

Không tái cấu trúc đồng loạt kiểu "đập đi xây lại". Thực hiện cuốn chiếu theo 4 chặng nhỏ, mỗi chặng đều giữ nguyên API bên ngoài và kiểm chứng build/test ngay:

| Giai đoạn | Hạng mục ưu tiên cao nhất | Giá trị đạt được ngay |
| :--- | :--- | :--- |
| **Chặng 1 — Khóa ranh giới hạ tầng (`DIP`)** | • **Backend**: Hợp nhất `MailSenderPort`; tách `PasswordResetChallengeStore` (bỏ `ConcurrentHashMap` cho prod); rút Google/Facebook ra `OAuthIdentityProvider` khỏi `APILoginController`.<br/>• **Mobile**: Tạo `core/network/ApiClient` + `SessionStorage`, xóa biến toàn cục `userFavoriteIds` bằng `FavoritesStateNotifier`. | Hết rủi ro mất OTP khi scale/restart trên Railway; thêm OAuth dễ dàng; chuẩn bị nền tảng bỏ `mixin` trên Mobile. |
| **Chặng 2 — Tách God-Class nghiệp vụ lõi (`SRP`, `ISP`, `OCP`)** | • **Backend**: Tách `PropertyServiceImpl` thành `PropertyCatalogQuery`, `SellerPropertyUseCase`, `PropertyModerationUseCase` + `PropertyStatus` state machine + `Domain Events` cho Mail/AI Outbox.<br/>• **AI**: Tách `QdrantParentStore` thành `PropertyIndexWriter` và `HybridPropertyRetriever`; áp dụng `NoopRerankerAdapter` và `RetrievalResult` có kiểu tường minh. | Nghiệp vụ quan trọng nhất (Tin đăng & RAG) trở nên gọn nhẹ, tách biệt rõ Đọc/Ghi/Duyệt, dễ mở rộng tính năng mới mà không sửa chồng chéo. |
| **Chặng 3 — Làm mỏng tầng UI trên Web & Mobile (`SRP`)** | • **Mobile**: Thay thế hoàn toàn 4 file `lib/mixin/api/*` bằng các `Repository`; tách `ChatService` thành `StompFrameCodec` + `StompWebSocketClient` + `ChatRepository`.<br/>• **Web**: Tách `PostPropertyScreen.tsx` thành wizard hooks + step components; tách `useAssistantChat` & `parseSseFrames` khỏi `ChatWidget.tsx`; gỡ logic rẽ nhánh endpoint khỏi `http.ts`. | UI trên cả 2 nền tảng chỉ còn lo hiển thị; dễ đồng bộ nghiệp vụ Web ↔ Mobile theo quy tắc bàn giao của dự án. |
| **Chặng 4 — Quy hoạch lại thư mục theo Feature (`High Cohesion`)** | • Sắp xếp lại cây thư mục sang `modules/*` (Backend), `domain/application/adapters` (AI) và `features/*` (Web & Mobile); chuẩn hóa toàn bộ lỗi REST về `ProblemDetail`. | Kiến trúc đồng nhất xuyên suốt cả 4 phân hệ trong monorepo, đạt chuẩn SOLID bền vững cho phát triển dài hạn. |

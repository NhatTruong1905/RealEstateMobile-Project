# Kế hoạch deploy web lên Cloudflare Pages và backend lên Railway

Ngày lập kế hoạch 29/11/2026. Dự kiến bắt đầu thực hiện ngày 30/11/2026, theo giờ Việt Nam.

Cập nhật hướng dẫn cho agent: 30/11/2026 (Asia/Saigon). Đây là tài liệu đầu vào để triển khai; các ô chưa đánh dấu là việc chưa có bằng chứng hoàn tất.

Trạng thái hiện tại (cập nhật 04/12/2026, Asia/Saigon): Đã triển khai **frontend web** lên Cloudflare Pages (`nha-that-web`, nhánh `main`) và gắn domain chính `https://nhtr.id.vn` (redirect 301 từ `www.nhtr.id.vn`). **Chưa kết nối Backend & AI production** vì 2 URL Railway cũ trong `AppConfig.dart` đang trả `HTTP 404 (Application not found)`; cần deploy/xác minh lại Backend & AI, đặt `VITE_API_BASE_URL` + `VITE_AI_BASE_URL` trên Pages rồi redeploy và nghiệm thu mục 7.

## 0. Agent bắt đầu từ đây

### 0.1. Phạm vi và thứ tự thực hiện

1. Đọc [AGENTS.md](../../AGENTS.md). Nếu sửa frontend, đọc [quy tắc frontend](../../.agents/rules/frontend.md), cập nhật [bàn giao web sang mobile](../handoffs/WEB_TO_MOBILE_HANDOFF.md) và kiểm tra theo quy tắc đó.
2. Điền bảng đầu vào bên dưới từ repo và dashboard đã được cấp quyền. Chỉ hỏi người dùng về dữ liệu còn thiếu sau khi đã kiểm tra các nguồn này. Không ghi secret vào tài liệu, log hoặc ảnh bàn giao.
3. Nếu yêu cầu chỉ deploy frontend: kiểm tra backend/AI hiện hữu và giữ URL đang hoạt động; không cần tạo lại backend, database, bucket hay AI. Các domain `api` và `ai` trong tài liệu là tùy chọn; URL HTTPS Railway hiện có vẫn dùng được.
4. Xác định commit/nhánh sẽ phát hành, kiểm tra local, tạo Pages theo mục 5, kiểm tra trên `pages.dev`, rồi gắn domain theo mục 6 và nghiệm thu mục 7. Xác định cấu hình DNS và sao lưu bản ghi trước khi đổi nameserver.
5. Chỉ thực hiện mục 3–4 khi cần triển khai/cập nhật các dịch vụ tương ứng trong phạm vi người dùng giao. Việc có tài liệu này không tự xác nhận đã được yêu cầu deploy. Khi được giao triển khai, tiếp tục trong phạm vi đã được cho phép; chỉ cần người dùng hỗ trợ khi thiếu quyền, lựa chọn bắt buộc hoặc gặp bước đăng nhập/xác minh thủ công.

### 0.2. Bảng thông tin đầu vào

Điền giá trị thật trước khi phát hành; không để URL `example.com` đi vào bundle.

| Thông tin | Giá trị/trạng thái cần ghi |
| --- | --- |
| Domain web chính và domain redirect | Domain chính: `https://nhtr.id.vn`; redirect 301 giữ path/query từ `https://www.nhtr.id.vn` sang `https://nhtr.id.vn` |
| Nơi đăng ký domain; nơi quản lý DNS; nameserver hiện tại | Quản lý DNS tại Cloudflare (zone `a162090f5be5cb0e9d04f1036f696038`, status `active`); NS `milan.ns.cloudflare.com`, `roxy.ns.cloudflare.com`; DNSSEC `disabled`. Bản sao DNS web cũ trước khi đổi: `A nhtr.id.vn -> 112.213.89.148` (proxied), `A www.nhtr.id.vn -> 112.213.89.148` (proxied); giữ nguyên toàn bộ bản ghi mail/Resend (`MX`, `TXT resend._domainkey`, `CNAME mail/rsend/send`) |
| Cloudflare account/zone; Pages project | Account `1a395e9b0cd0fa78e99460108371a2dd`; Zone `nhtr.id.vn` (`a162090f5be5cb0e9d04f1036f696038`); Pages project `nha-that-web` (`90b7ec5b-7596-4e69-8969-92c2f48b8a6d`, `nha-that-web.pages.dev`) |
| Repository; production branch; commit SHA | `NhatTruong1905/real-estate-platform`; branch `main`; commit `3a1d4958bc2019085d0557dabdd75eba5dbe0cbf` (Merge PR #38) |
| Backend HTTPS base URL | Chưa có bản sống — URL cũ `https://realestatemobile-project-production.up.railway.app/api` trả `HTTP 404`; cần cập nhật `VITE_API_BASE_URL` (có `/api`) trên Pages sau khi Backend live |
| AI HTTPS base URL | Chưa có bản sống — URL cũ `https://real-estate-ai-production-e985.up.railway.app/api` trả `HTTP 404`; cần cập nhật `VITE_AI_BASE_URL` (có `/api`) trên Pages và đặt `CHAT_CORS_ORIGINS=https://nhtr.id.vn` trên AI sau khi AI live |
| Origin ảnh công khai | `https://pub-3a202c83324042f09a359ff8b934e8db.r2.dev` (R2 bucket `real-estate-media`, đã đặt vào `VITE_IMAGE_ORIGIN`) |
| Node/npm dùng build | Local: Node `v24.21.0`, npm `11.19.0`. Cloudflare Pages build log: `nodejs@22.23.4`, `npm@10.9.9` (`NODE_VERSION=22`, build image v3) |
| Origin dùng nghiệm thu | `https://nhtr.id.vn` (và `https://nha-that-web.pages.dev` nếu thử nghiệm trên Pages URL) |
| Phạm vi chức năng | Đợt 1 (04/12/2026): chỉ deploy tĩnh frontend web + domain + HTTPS + redirect `www`. API/AI/ảnh/email/OAuth chờ Backend & AI live; WebSocket realtime chưa triển khai trên web |
| Bản production trước đó | Chưa có (deploy lần đầu lên Cloudflare Pages); DNS rollback về `A nhtr.id.vn` và `A www.nhtr.id.vn -> 112.213.89.148` nếu cần |
| Quyền truy cập còn thiếu | Đã có quyền Cloudflare API (MCP); chưa kết nối dashboard Railway để xem/deploy lại Backend & AI |

### 0.3. Những điểm đã đối chiếu trong mã nguồn

| Điểm kiểm tra | Hiện trạng ngày 30/11/2026 | Việc agent cần làm |
| --- | --- | --- |
| Web API và AI | Có fallback localhost trong `src/services/api/core/http.ts` và `src/services/api/chat/chatApi.ts` | Đặt đủ biến build production và kiểm tra Network thực tế |
| REST CORS Spring Boot | `ApiSecurityConfig.java` chứa origin pattern `*`, bật credentials | Nếu chỉnh production, thay bằng danh sách origin cụ thể; hiện chưa có biến `CORS_ORIGINS` cho lớp này, chỉ thêm biến dashboard sẽ không đổi hành vi |
| AI CORS | `main.py` đọc `CHAT_CORS_ORIGINS`, mặc định localhost | Cấu hình danh sách origin, phân cách dấu phẩy; redeploy AI để áp dụng |
| WebSocket | Backend có `/ws`, origin pattern `*`; web có `VITE_WS_URL` trong mẫu nhưng chưa có mã sử dụng biến này | Không ghi nhận realtime đã hoàn tất chỉ vì đặt biến. Kiểm tra implementation trước khi nghiệm thu; ghi rõ chưa hỗ trợ nếu vẫn chưa được triển khai |
| Workflow GitHub | `.github/workflows/backend-ci-cd.yml` chạy Maven test, không có bước phát hành | Không coi tên CI/CD là bằng chứng Railway/Pages đã tự deploy; xác minh Git integration từng dịch vụ |
| Email/domain | Có tài liệu Resend và DNS email riêng | Giữ MX/SPF/DKIM/DMARC theo [hướng dẫn email](../integrations/RESEND_EMAIL_SETUP.md); không đổi nhà cung cấp nhận thư khi chỉ deploy web |

Tài liệu này chưa xác minh dashboard, DNS công khai, HTTPS, quyền truy cập hay tình trạng chạy của các dịch vụ production.

## 1. Mô hình triển khai

| Thành phần | Nơi triển khai | Domain dự kiến | Mã nguồn |
| --- | --- | --- | --- |
| Frontend React + Vite | Cloudflare Pages | `https://example.com` | `real_estate_frontend-web` |
| API Spring Boot | Railway | `https://api.example.com` | `real-estate-backend` |
| AI FastAPI | Railway, service riêng | `https://ai.example.com` | `real-estate-ai` |
| Worker lập chỉ mục AI | Railway, service riêng nếu bật đồng bộ | Kết nối nội bộ | `real-estate-ai`, chạy `python -m src.ingestion.worker` |
| Database nghiệp vụ | PostgreSQL, ưu tiên Supabase đang dùng nếu còn hoạt động | Endpoint database | Cấu hình backend production |
| Ảnh và media | Cloudflare R2 theo cấu hình mã nguồn hiện tại | Public URL R2 hoặc domain media đang dùng | Cấu hình storage của backend |
| Vector và trạng thái lập chỉ mục | Qdrant và PostgreSQL theo chế độ AI đang bật | Endpoint dịch vụ | Cấu hình AI |
| Hàng đợi đồng bộ AI | RabbitMQ khi bật lập chỉ mục qua hàng đợi | Endpoint broker | Backend và AI worker |

Thay toàn bộ `example.com` bằng domain đã sở hữu. Tên miền chính phục vụ web, các subdomain phục vụ API và AI. Web và Flutter có thể dùng chung backend.

## 2. Chuẩn bị tài khoản và dịch vụ

- [ ] Có quyền truy cập repo GitHub, Cloudflare, Railway và nơi đang đăng ký domain.
- [ ] Ghi lại URL, cấu hình và bản deploy hiện tại của backend/AI để có thể quay lại khi cần.
- [ ] Kiểm tra chi phí, hạn mức và tài nguyên của các gói sẽ sử dụng trong dashboard.
- [ ] Kiểm tra PostgreSQL production và sao lưu dữ liệu trước thao tác thay đổi schema.
- [ ] Kiểm tra R2 bucket, quyền truy cập và public URL đang dùng.
- [ ] Chuẩn bị các biến môi trường cần thiết từ cấu hình hiện có. Lưu giá trị bí mật trong dashboard dịch vụ.
- [ ] Xác định chế độ chatbot sẽ chạy, gồm Gemini, Qdrant, trạng thái index PostgreSQL và đồng bộ RabbitMQ nếu bật.

## 3. Kiểm tra và deploy backend trước

1. Mở service Railway hiện tại để kiểm tra trạng thái và log. Nếu cần tạo mới, kết nối repo và chọn Root Directory `real-estate-backend`.
2. Dùng Dockerfile có sẵn trong thư mục backend để build Java 21 và chạy ứng dụng.
3. Đặt `SPRING_PROFILES_ACTIVE=prod` để sử dụng `application-prod.properties`.
4. Cấu hình `DATABASE_URL`, `DATABASE_USERNAME`, `DATABASE_PASSWORD`. `DATABASE_URL` phải có dạng JDBC PostgreSQL mà Spring Boot chấp nhận, ví dụ `jdbc:postgresql://HOST:5432/DB?sslmode=require`.
5. Đối chiếu cấu hình JWT, OAuth, storage, email và các secret khác với mã nguồn và service hiện tại. `application.properties` có include profile `secret`, cần bảo đảm các thuộc tính cần thiết được cung cấp trên môi trường deploy.
6. Kiểm tra schema production. Cấu hình hiện tại dùng `spring.jpa.hibernate.ddl-auto=none`, nên cần chuẩn bị schema và chạy các script hoặc migration áp dụng cho phiên bản sẽ deploy.
7. Trong Networking, thêm custom domain `api.example.com`. Tạo bản ghi DNS theo đúng giá trị Railway cung cấp và chờ HTTPS sẵn sàng.
8. Kiểm tra API, đăng nhập và kết nối database qua HTTPS trước khi build web production.

Backend hiện đọc cổng từ `PORT`, mặc định 8080. CORS trong `ApiSecurityConfig.java` đang cho phép origin rộng qua mẫu `*`. Khi cấu hình production, rà soát danh sách origin cho domain web thực tế và kiểm tra cả origin của WebSocket trong cấu hình tương ứng.

## 4. Kiểm tra và deploy AI

1. Dùng service Railway hiện tại hoặc tạo service với Root Directory `real-estate-ai` và Dockerfile có sẵn. Dockerfile chạy Uvicorn trên cổng `PORT`, mặc định 8000.
2. Đối chiếu `real-estate-ai/.env.example` với cấu hình production thực tế, bao gồm các nhóm bên dưới.

| Nhóm | Biến cần đối chiếu |
| --- | --- |
| Gemini | `LLM_PROVIDER`, `GOOGLE_API_KEY`, `GEMINI_LLM_MODEL`, `GEMINI_EMBEDDING_MODEL` |
| Qdrant và trạng thái index | `VECTOR_STORE_PROVIDER`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_COLLECTION`, `QDRANT_STATE_DATABASE_URL` và CA nếu cần |
| Đọc dữ liệu nghiệp vụ | `INDEX_SOURCE_PROVIDER`, `PROPERTY_API_URL`, `PROPERTY_API_TOKEN` |
| Cho phép web gọi AI | `CHAT_CORS_ORIGINS=https://example.com` |
| Đồng bộ qua hàng đợi | `PROPERTY_INDEX_ENABLED`, `RABBITMQ_URL`, `RABBITMQ_QUEUE_TYPE` |
| Reranker | `RERANK_ENABLED` và cấu hình dịch vụ reranker nếu bật |

3. `PROPERTY_API_URL` phải trỏ đến backend deploy, với đường dẫn `/api/internal/ai`. Đồng bộ shared token với backend theo cấu hình thực tế.
4. Nếu dùng hàng đợi, triển khai RabbitMQ và worker với lệnh `python -m src.ingestion.worker`, đồng thời kiểm tra luồng backend phát sự kiện và worker cập nhật index.
5. Kiểm tra dữ liệu Qdrant và trạng thái index còn tồn tại sau redeploy. Nếu chế độ được chọn ghi dữ liệu vào filesystem, cấu hình persistent volume cho đường dẫn tương ứng.
6. Reranker trong Compose local dùng vLLM và GPU. Nếu bật production, cần chuẩn bị endpoint có tài nguyên phù hợp. Nếu chọn tắt, đặt `RERANK_ENABLED=false` và kiểm tra chất lượng truy vấn ở chế độ đó.
7. Thêm custom domain `ai.example.com`, cập nhật DNS theo Railway và kiểm tra chatbot streaming SSE qua HTTPS.

Nếu web dùng cả domain chính và `www`, thêm các origin cần thiết vào `CHAT_CORS_ORIGINS` theo định dạng danh sách phân cách bằng dấu phẩy. Ưu tiên chọn một domain web chính và redirect domain còn lại về đó.

## 5. Deploy frontend lên Cloudflare Pages

Trong Cloudflare, vào Workers & Pages, tạo ứng dụng Pages và kết nối repo GitHub. Chọn nhánh production thực tế của repo.

| Cấu hình | Giá trị |
| --- | --- |
| Framework preset | React (Vite), nếu có |
| Root directory | `real_estate_frontend-web` |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Node.js | Vite hiện yêu cầu `^20.19.0 || >=22.12.0`; chọn Node 22 từ 22.12 trở lên hoặc bản LTS tương thích, đặt `NODE_VERSION` bằng phiên bản đã kiểm tra và xác minh build log |

Đặt các biến môi trường production trước lần build đầu tiên.

```dotenv
VITE_API_BASE_URL=https://api.example.com/api
VITE_WS_URL=wss://api.example.com/ws
VITE_AI_BASE_URL=https://ai.example.com/api
VITE_IMAGE_ORIGIN=
```

`VITE_IMAGE_ORIGIN` có thể điền origin public của R2 hoặc domain media đang dùng để thiết lập kết nối sớm. Đây là biến tùy chọn theo `.env.example` của web.

`VITE_IMAGE_ORIGIN` không đổi URL ảnh do backend trả về và không cấu hình bucket. Không thay public URL R2 nếu chưa đánh giá ảnh cũ. `VITE_WS_URL` hiện là cấu hình dự phòng trong mẫu, chưa được mã web sử dụng.

Trong Pages → Settings → Variables and Secrets, đặt biến dùng lúc build cho **Production**. Nếu dùng **Preview**, cấu hình riêng URL và CORS tương ứng; ưu tiên backend thử nghiệm để thao tác kiểm tra không tạo dữ liệu trên production. Không cấp toàn bộ `*.pages.dev` qua CORS chỉ để tiện thử nghiệm.

Chọn Git integration ngay từ đầu nếu muốn tự build khi push. Không tạo Direct Upload project với kỳ vọng có thể chuyển thẳng sang Git integration sau này. Các bước này là cấu hình **Pages**, không phải cấu hình Workers Builds. Với root directory đã chọn, output là `dist`, không phải `real_estate_frontend-web/dist`.

Lệnh kiểm tra local bằng PowerShell, bắt đầu từ thư mục gốc repo (thay URL ví dụ bằng giá trị đã xác minh):

```powershell
Set-Location real_estate_frontend-web
node --version
npm --version
npm ci
# Kiểm tra exit code từng bước; có lỗi thì xử lý trước khi chạy bước kế tiếp.
npm run lint
$env:VITE_API_BASE_URL = 'https://api.example.com/api'
$env:VITE_AI_BASE_URL = 'https://ai.example.com/api'
# Tùy chọn: $env:VITE_IMAGE_ORIGIN = 'https://images.example.com'
npm run build
npm run preview -- --host 127.0.0.1
```

Mở địa chỉ preview được Vite in ra để kiểm tra, rồi dừng bằng Ctrl+C. Backend/AI cần cho phép origin local preview nếu kiểm tra gọi API tại đó. Các biến `$env:` ở trên chỉ áp dụng cho tiến trình terminal hiện tại và không được đồng bộ lên Pages; phải đặt lại trên dashboard. Sau khi thử, xóa biến đã đặt bằng `Remove-Item Env:VITE_API_BASE_URL, Env:VITE_AI_BASE_URL` (và `Env:VITE_IMAGE_ORIGIN` nếu đã đặt) hoặc đóng terminal đó để không ảnh hưởng lần build local tiếp theo.

Các biến `VITE_*` được đưa vào bundle trình duyệt khi build và người dùng có thể đọc được. Chỉ đặt các giá trị public trong nhóm này. Sau mỗi lần thay đổi biến, build và deploy lại frontend để áp dụng.

- [x] Chạy `npm run lint`, `npm run build` trong thư mục frontend để kiểm tra trước deploy (`npm clean-install` và `npm run build` chạy sạch trên Cloudflare Pages).
- [x] Xác nhận Cloudflare build thành công và tạo URL `https://nha-that-web.pages.dev` (deployment `0119961c-0a2e-4ab6-8014-46e47adf402f`).
- [ ] Nếu thử gọi API từ URL Pages trước khi gắn domain, bổ sung chính xác origin thử nghiệm vào cấu hình CORS của các dịch vụ cần thiết *(chờ Backend & AI live)*.
- [ ] Kiểm tra truy cập trực tiếp và tải lại trang con của React Router trên trình duyệt *(đã xác minh HTTP 200 trả `index.html` cho `/` và `/properties` trên cả `nha-that-web.pages.dev` và `nhtr.id.vn`; cần kiểm tra render trình duyệt và dữ liệu sau khi nối Backend)*.

Cloudflare Pages tự fallback về `index.html` cho SPA khi thiếu asset phù hợp và không có `404.html` cấp gốc. Kiểm tra thư mục output để bảo đảm hành vi này hoạt động với bản build thực tế.

## 6. Gắn domain riêng

1. Nếu dùng domain chính `example.com` cho Pages, thêm domain vào Cloudflare và chuyển nameserver tại nơi đăng ký domain theo hướng dẫn Cloudflare.
2. Trước khi chuyển nameserver, đối chiếu và sao chép đủ bản ghi DNS đang dùng, đặc biệt MX, SPF, DKIM, DMARC và các bản ghi xác minh dịch vụ.

   Nếu domain đang bật DNSSEC tại nhà đăng ký, thực hiện quy trình chuyển DNSSEC theo Cloudflare, xử lý DS cũ trước khi đổi nameserver và chỉ công bố DS mới sau khi zone Cloudflare sẵn sàng. Không sao chép nguyên DS cũ sang DNS mới. Xác minh email vẫn nhận/gửi được sau chuyển DNS.
3. Trong Pages, mở Custom domains và thêm `example.com`. Thực hiện hướng dẫn DNS và đợi xác minh cùng chứng chỉ HTTPS.
4. Nếu dùng `www.example.com`, thêm domain này và cấu hình redirect về domain web chính đã chọn. Với subdomain Pages và DNS được quản lý bên ngoài Cloudflare, dùng CNAME theo hướng dẫn Pages.
5. Tạo các bản ghi cho `api` và `ai` bằng giá trị do Railway hiển thị. Thêm bản ghi xác minh nếu nền tảng yêu cầu.
6. Kiểm tra cả ba địa chỉ HTTPS và WebSocket WSS sau khi DNS được cập nhật.

Thêm domain trong **Pages → Custom domains trước**, rồi làm theo giá trị DNS được cấp; chỉ tự thêm CNAME mà chưa liên kết Pages có thể gây lỗi 522. Domain gốc phải nằm trong cùng Cloudflare account với Pages project. Nếu bản ghi A/AAAA/CNAME cũ đang chiếm cùng tên, ghi lại giá trị và dịch vụ cũ trước khi thay. Chọn một domain canonical và kiểm tra redirect giữ nguyên đường dẫn/query, không lặp chuyển hướng. Ban đầu dùng cache mặc định của Pages; không thêm quy tắc cache toàn bộ HTML/API.

## 7. Kiểm tra trước khi đưa người dùng vào sử dụng

- [ ] Trang chủ, danh sách và chi tiết bất động sản tải được dữ liệu thật.
- [ ] Tải lại trang con và mở link chi tiết trực tiếp hoạt động.
- [ ] Đăng nhập, đăng xuất và đăng nhập OAuth nếu đang sử dụng hoạt động trên domain mới. Cập nhật authorized origins hoặc redirect URI của nhà cung cấp theo luồng thực tế.
- [ ] Đăng tin, sửa tin, tải ảnh và hiển thị ảnh R2 hoạt động với tài khoản có quyền phù hợp.
- [ ] Nếu phiên bản phát hành có implementation nhắn tin realtime: kiểm tra kết nối WSS và gửi/nhận thực tế. Nếu chưa có, ghi “chưa triển khai trên web”; không đánh dấu đã đạt.
- [ ] Chatbot trả lời và streaming SSE hoạt động. Nếu bật đồng bộ index, thay đổi tin được phản ánh theo luồng đồng bộ đã cấu hình.
- [ ] Luồng gửi email hoạt động nếu thuộc phạm vi chức năng đang bật.
- [ ] Console và Network của trình duyệt không xuất hiện lỗi CORS, mixed content hoặc lỗi API trong các luồng trên.
- [ ] Kiểm tra Flutter với API hiện tại. Nếu đổi URL API trong mobile, cập nhật cấu hình và kiểm tra riêng bản build mobile.
- [ ] Ghi lại URL production, commit đã deploy và kết quả kiểm tra.

## 8. Xử lý khi deploy gặp lỗi

| Hiện tượng | Hướng kiểm tra |
| --- | --- |
| Web gọi `localhost` | Kiểm tra biến production và build lại Pages |
| API trả lỗi CORS | Đối chiếu origin thực tế, cấu hình Spring Boot, WebSocket và `CHAT_CORS_ORIGINS` |
| Backend không khởi động | Xem Railway logs, profile `prod`, secret, JDBC URL và schema |
| Trang con trả 404 | Kiểm tra SPA fallback và `404.html` cấp gốc trong output |
| AI truy vấn lỗi hoặc thiếu dữ liệu | Kiểm tra Gemini, Qdrant, trạng thái index, backend internal API và worker nếu bật |
| Domain chưa hoạt động | Kiểm tra nameserver, DNS theo dashboard, trạng thái xác minh và HTTPS |

Nếu bản deploy mới gây lỗi, quay về bản deploy đã hoạt động của service bị ảnh hưởng và khôi phục biến môi trường tương ứng nếu đã đổi. Kiểm tra khả năng tương thích database trước khi rollback ứng dụng sau thay đổi schema.

Với Pages: vào **Deployments**, chọn bản production thành công trước đó → **Rollback to this deployment**. Preview không phải đích rollback production. Bundle cũ chứa giá trị `VITE_*` lúc build cũ; nếu đã đổi backend/DNS, kiểm tra các URL cũ còn hoạt động. Ghi lại biến hiện tại và chỉnh lại biến build cho lần phát hành tiếp theo; rollback deployment không thay thế việc quản lý cấu hình. Nếu deploy lần đầu chưa có bản rollback, ghi rõ hạn chế này và giữ cấu hình DNS cũ để khôi phục khi cần.

### Kiểm tra kết nối bằng PowerShell

Thay URL và ID tin công khai bằng giá trị thật, chạy sau khi có bản deploy. Dùng `curl.exe` để tránh alias PowerShell:

```powershell
# HTTPS và trang con: status 200 chưa đủ, cần mở browser xác minh React render đúng.
curl.exe -I 'https://example.com/'
# Thay đường dẫn này bằng route trang con thực tế lấy từ router/link của web.
curl.exe -I 'https://example.com/DUONG_DAN_TRANG_CON_THUC_TE'
# AI health chỉ xác nhận process phản hồi, không chứng minh Gemini/Qdrant/rerank hoạt động.
curl.exe -i 'https://ai.example.com/healthz'
# Preflight đúng endpoint chatbot web đang gọi; kiểm tra Allow-Origin khớp domain.
curl.exe -i -X OPTIONS 'https://ai.example.com/api/chat-rag/v2/stream' -H 'Origin: https://example.com' -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: content-type'
```

Với backend, lấy endpoint API thật từ Network của luồng tải tin/đăng nhập rồi kiểm tra status, dữ liệu và preflight tương tự (thêm `authorization` vào requested headers nếu endpoint dùng Bearer). Không mặc định backend có `/health` hoặc Actuator. Kiểm tra chatbot bằng giao diện để xác nhận sự kiện SSE tới dần và hoàn tất; HTTP 200 vẫn có thể chứa sự kiện lỗi. Không ghi token hoặc dữ liệu tài khoản thử vào báo cáo.

### Bàn giao sau mỗi lần triển khai

Agent cập nhật bảng này hoặc đính kèm báo cáo có liên kết từ đây. Chỉ đánh dấu đạt khi đã thực sự kiểm tra; không dùng kết quả build local để kết luận cloud hoạt động.

| Hạng mục | Kết quả/bằng chứng |
| --- | --- |
| Thời điểm (Asia/Saigon), người/agent thực hiện, phạm vi | 04/12/2026 ~12:45 (Asia/Saigon), Antigravity agent theo yêu cầu người dùng; phạm vi: tạo Cloudflare Pages (Git integration), deploy frontend web trước, gắn `nhtr.id.vn` và redirect `www.nhtr.id.vn` |
| Repo, branch, commit SHA; thay đổi chưa commit nếu có | `NhatTruong1905/real-estate-platform`, branch `main`, commit `3a1d4958bc2019085d0557dabdd75eba5dbe0cbf` |
| Pages project, deployment ID, URL `pages.dev`, domain chính | Project `nha-that-web` (`90b7ec5b-7596-4e69-8969-92c2f48b8a6d`); deployment `0119961c-0a2e-4ab6-8014-46e47adf402f`; `https://nha-that-web.pages.dev` (alias deploy `https://0119961c.nha-that-web.pages.dev`); domain chính `https://nhtr.id.vn` |
| Backend/AI URL và phiên bản đang dùng | Chưa kết nối — 2 URL cũ trong `AppConfig.dart` (`realestatemobile-project-production.up.railway.app`, `real-estate-ai-production-e985.up.railway.app`) trả `HTTP 404 (Application not found)` |
| Phiên bản Node/npm; lint/build; liên kết build log | Local: Node `v24.21.0` / npm `11.19.0`, `npm run lint` 0 lỗi (1 cảnh báo `PostPropertyScreen.tsx:23`), `npm run build` thành công. Cloud: `nodejs@22.23.4` / `npm@10.9.9`, build 650ms, upload 4 file, trạng thái `deploy: success` |
| DNS, chứng chỉ, redirect và email sau chuyển DNS | Đã thay `A nhtr.id.vn` & `A www.nhtr.id.vn` (`112.213.89.148`) bằng `CNAME -> nha-that-web.pages.dev` (proxied); thêm Dynamic Redirect Rule `301` từ `www.nhtr.id.vn` sang `https://nhtr.id.vn` (giữ path/query, đã test `curl.exe -I https://www.nhtr.id.vn/properties?page=2` trả `301 -> https://nhtr.id.vn/properties?page=2`). Custom domain `nhtr.id.vn` trên Pages đã **`active`** (`verification: active`, `validation: active`, SSL `full`); `http://nhtr.id.vn/` trả `301 -> https://nhtr.id.vn/`; `/`, `/properties`, JS/CSS/favicon đều trả `HTTP 200 OK`. Toàn bộ bản ghi email (`MX`, `TXT resend._domainkey`, `CNAME mail/rsend/send`) giữ nguyên |
| Kết quả từng luồng mục 7; browser/thiết bị đã kiểm tra | Chưa kiểm tra trên trình duyệt thật do chưa gắn Backend/AI production; mới xác minh HTTP 200, HTML bundle và redirect 301 bằng `curl.exe` |
| Cấu hình public đã đổi; tên secret đã đổi (không ghi giá trị) | Biến Pages (Production & Preview): `NODE_VERSION=22`, `VITE_IMAGE_ORIGIN=https://pub-3a202c83324042f09a359ff8b934e8db.r2.dev`. Chưa đặt `VITE_API_BASE_URL` và `VITE_AI_BASE_URL`. Không thêm/sửa secret |
| Deployment/DNS dùng rollback và kết quả kiểm tra sau rollback nếu có | Deploy Pages lần đầu (chưa có deployment cũ). Rollback DNS nếu cần: khôi phục `A nhtr.id.vn -> 112.213.89.148` và `A www.nhtr.id.vn -> 112.213.89.148` (proxied) và tắt redirect rule `0df5df7edb2b4433b986c390308d856f` |
| Lỗi còn lại, chức năng chưa triển khai, bước cần người dùng | 1) Deploy/xác minh Backend & AI trên Railway (lấy URL HTTPS sống hoặc gắn `api.nhtr.id.vn`, `ai.nhtr.id.vn`). 2) Đặt `VITE_API_BASE_URL` và `VITE_AI_BASE_URL` trên Cloudflare Pages rồi trigger redeploy. 3) Đặt `CHAT_CORS_ORIGINS=https://nhtr.id.vn` trên AI service (và rà soát CORS backend). 4) Mở `https://nhtr.id.vn` kiểm tra toàn bộ luồng mục 7 |

## 9. Tài liệu tham chiếu

- [Cloudflare Pages build configuration](https://developers.cloudflare.com/pages/configuration/build-configuration/)
- [Cloudflare Pages custom domains](https://developers.cloudflare.com/pages/configuration/custom-domains/)
- [Cloudflare Pages SPA serving](https://developers.cloudflare.com/pages/configuration/serving-pages/)
- [Cloudflare Pages build image và NODE_VERSION](https://developers.cloudflare.com/pages/configuration/build-image/)
- [Cloudflare Pages Git integration](https://developers.cloudflare.com/pages/configuration/git-integration/)
- [Cloudflare Pages rollback](https://developers.cloudflare.com/pages/configuration/rollbacks/)
- [Cloudflare DNSSEC khi chuyển nameserver](https://developers.cloudflare.com/dns/dnssec/)
- [Vite: biến môi trường và build-time replacement](https://vite.dev/guide/env-and-mode)
- [Railway Dockerfiles](https://docs.railway.com/builds/dockerfiles)
- [Railway public networking](https://docs.railway.com/guides/public-networking)
- [Cấu hình web mẫu](../../real_estate_frontend-web/.env.example)
- [Cấu hình backend production](../../real-estate-backend/src/main/resources/application-prod.properties)
- [Cấu hình AI mẫu](../../real-estate-ai/.env.example)
- [Compose API và worker AI](../../real-estate-ai/compose.yaml)
- [Bàn giao nghiệp vụ web sang mobile](../handoffs/WEB_TO_MOBILE_HANDOFF.md)

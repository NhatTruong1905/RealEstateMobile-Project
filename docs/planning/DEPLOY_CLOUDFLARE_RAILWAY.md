# Kế hoạch deploy web lên Cloudflare Pages và backend lên Railway

Ngày lập kế hoạch 29/11/2026. Dự kiến bắt đầu thực hiện ngày 30/11/2026, theo giờ Việt Nam.

Trạng thái hiện tại là kế hoạch chuẩn bị. Chưa thực hiện deploy hoặc xác minh các service production trong lượt lập tài liệu này. README ghi backend và AI đã chạy trên Railway, cần kiểm tra dashboard trước khi quyết định cập nhật service cũ hoặc tạo service mới.

## 1. Mô hình triển khai

| Thành phần | Nơi triển khai | Domain dự kiến | Mã nguồn |
| --- | --- | --- | --- |
| Frontend React + Vite | Cloudflare Pages | `https://example.com` | `real_estate_frontend-web` |
| API Spring Boot | Railway | `https://api.example.com` | `real-estate-backend` |
| AI FastAPI | Railway, service riêng | `https://ai.example.com` | `real-estate-ai` |
| Worker lập chỉ mục AI | Railway, service riêng nếu bật đồng bộ | Kết nối nội bộ | `real-estate-ai`, chạy `python -m rag.worker` |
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
4. Nếu dùng hàng đợi, triển khai RabbitMQ và worker với lệnh `python -m rag.worker`, đồng thời kiểm tra luồng backend phát sự kiện và worker cập nhật index.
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
| Node.js | Chọn phiên bản tương thích với Vite và lockfile hiện tại, xác minh trong build log |

Đặt các biến môi trường production trước lần build đầu tiên.

```dotenv
VITE_API_BASE_URL=https://api.example.com/api
VITE_WS_URL=wss://api.example.com/ws
VITE_AI_BASE_URL=https://ai.example.com/api
VITE_IMAGE_ORIGIN=
```

`VITE_IMAGE_ORIGIN` có thể điền origin public của R2 hoặc domain media đang dùng để thiết lập kết nối sớm. Đây là biến tùy chọn theo `.env.example` của web.

Các biến `VITE_*` được đưa vào bundle trình duyệt khi build và người dùng có thể đọc được. Chỉ đặt các giá trị public trong nhóm này. Sau mỗi lần thay đổi biến, build và deploy lại frontend để áp dụng.

- [ ] Chạy `npm ci`, `npm run lint`, `npm run build` trong thư mục frontend để kiểm tra trước deploy.
- [ ] Xác nhận Cloudflare build thành công và tạo URL `*.pages.dev`.
- [ ] Nếu thử gọi API từ URL Pages trước khi gắn domain, bổ sung chính xác origin thử nghiệm vào cấu hình CORS của các dịch vụ cần thiết.
- [ ] Kiểm tra truy cập trực tiếp và tải lại trang con của React Router.

Cloudflare Pages tự fallback về `index.html` cho SPA khi thiếu asset phù hợp và không có `404.html` cấp gốc. Kiểm tra thư mục output để bảo đảm hành vi này hoạt động với bản build thực tế.

## 6. Gắn domain riêng

1. Nếu dùng domain chính `example.com` cho Pages, thêm domain vào Cloudflare và chuyển nameserver tại nơi đăng ký domain theo hướng dẫn Cloudflare.
2. Trước khi chuyển nameserver, đối chiếu và sao chép đủ bản ghi DNS đang dùng, đặc biệt MX, SPF, DKIM, DMARC và các bản ghi xác minh dịch vụ.
3. Trong Pages, mở Custom domains và thêm `example.com`. Thực hiện hướng dẫn DNS và đợi xác minh cùng chứng chỉ HTTPS.
4. Nếu dùng `www.example.com`, thêm domain này và cấu hình redirect về domain web chính đã chọn. Với subdomain Pages và DNS được quản lý bên ngoài Cloudflare, dùng CNAME theo hướng dẫn Pages.
5. Tạo các bản ghi cho `api` và `ai` bằng giá trị do Railway hiển thị. Thêm bản ghi xác minh nếu nền tảng yêu cầu.
6. Kiểm tra cả ba địa chỉ HTTPS và WebSocket WSS sau khi DNS được cập nhật.

## 7. Kiểm tra trước khi đưa người dùng vào sử dụng

- [ ] Trang chủ, danh sách và chi tiết bất động sản tải được dữ liệu thật.
- [ ] Tải lại trang con và mở link chi tiết trực tiếp hoạt động.
- [ ] Đăng nhập, đăng xuất và đăng nhập OAuth nếu đang sử dụng hoạt động trên domain mới. Cập nhật authorized origins hoặc redirect URI của nhà cung cấp theo luồng thực tế.
- [ ] Đăng tin, sửa tin, tải ảnh và hiển thị ảnh R2 hoạt động với tài khoản có quyền phù hợp.
- [ ] Nhắn tin realtime kết nối được qua WSS.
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

## 9. Tài liệu tham chiếu

- [Cloudflare Pages build configuration](https://developers.cloudflare.com/pages/configuration/build-configuration/)
- [Cloudflare Pages custom domains](https://developers.cloudflare.com/pages/configuration/custom-domains/)
- [Cloudflare Pages SPA serving](https://developers.cloudflare.com/pages/configuration/serving-pages/)
- [Railway Dockerfiles](https://docs.railway.com/builds/dockerfiles)
- [Railway public networking](https://docs.railway.com/guides/public-networking)
- [Cấu hình web mẫu](../../real_estate_frontend-web/.env.example)
- [Cấu hình backend production](../../real-estate-backend/src/main/resources/application-prod.properties)
- [Cấu hình AI mẫu](../../real-estate-ai/.env.example)
- [Compose API và worker AI](../../real-estate-ai/compose.yaml)
- [Bàn giao nghiệp vụ web sang mobile](../handoffs/WEB_TO_MOBILE_HANDOFF.md)

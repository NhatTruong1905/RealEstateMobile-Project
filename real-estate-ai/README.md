# Chatbot AI — Real Estate RAG

API FastAPI trả lời câu hỏi bất động sản bằng Gemini, tìm kiếm Qdrant và dữ liệu
chuẩn từ backend. Worker RabbitMQ cập nhật chỉ mục; PostgreSQL lưu trạng thái và
hỗ trợ tìm kiếm lexical. Thư mục dịch vụ trong monorepo là `real-estate-ai/`.

```text
real-estate-ai/
├── README.md
├── requirements.txt
├── .env.example
├── .env                     # Bí mật cục bộ, được Git bỏ qua
├── .gitignore
├── config.yaml              # Giá trị mặc định không chứa bí mật
├── main.py                  # Entry point FastAPI
├── src/
│   ├── config.py
│   ├── pipeline.py          # Điều phối luồng RAG
│   ├── ingestion/
│   │   ├── loader.py        # Nạp dữ liệu backend
│   │   ├── worker.py
│   │   ├── broker.py
│   │   └── messaging.py
│   ├── chunking/
│   │   └── chunker.py
│   ├── embeddings/
│   │   ├── embedder.py
│   │   └── embedding_contract.py
│   ├── vectordb/
│   │   ├── vector_store.py
│   │   └── index_state.py
│   ├── retrieval/
│   │   ├── retriever.py
│   │   ├── reranker.py
│   │   ├── ranking.py
│   │   ├── context.py
│   │   ├── conversation.py
│   │   ├── criteria.py
│   │   └── filters.py
│   ├── prompts/
│   │   └── prompt_templates.py
│   ├── llm/
│   │   └── llm_client.py
│   ├── api/
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── utils/
│   │   ├── helpers.py
│   │   └── output.py
│   └── cli/
│       ├── dev.py
│       └── setup_check.py
├── tests/
│   └── test_app.py
├── logs/
├── deploy/
├── docs/
├── models/
├── papers/
├── Dockerfile
├── compose.yaml
└── compose.postgres.yaml
```

Mỗi package trong `src/` có `__init__.py`. Nguồn dữ liệu hiện tại là backend;
`loader.py` giữ tích hợp này, chưa bổ sung bộ đọc PDF/CSV/web.

Chạy từ thư mục `real-estate-ai/`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env  # Chỉ khi chưa có .env
# Điền cấu hình dịch vụ và credential trong .env trước khi chạy API/worker.
python -m uvicorn main:app --reload --port 8000
```

API và CLI nạp `.env`. Biến môi trường được ưu tiên hơn `.env`, rồi đến
`config.yaml`, cuối cùng là mặc định trong mã. API key, token và DSN có mật khẩu
đặt trong `.env`. `config.yaml` dùng tên biến môi trường cho mặc định không bí mật.
Giữ chunk size 450 và overlap 50 để tương thích chỉ mục cũ. Đổi các thông số này
cần tạo collection và trạng thái chỉ mục riêng theo embedding contract.
Log hiện ghi ra console; `logs/` dành cho cấu hình ghi file của bộ chạy.

```powershell
python -m src.ingestion.worker
python -m src.ingestion.broker check
python -m src.cli.dev --help
python -m pytest --disable-plugin-autoload tests -q
docker compose --profile app up --build
```

Lệnh cũ `python -m rag.worker` chuyển thành `python -m src.ingestion.worker`;
`rag.broker` chuyển thành `src.ingestion.broker`; `rag.dev` chuyển thành
`src.cli.dev`. Cần cập nhật các lệnh này trong cấu hình triển khai bên ngoài repo
nếu đang sử dụng. Entry point `main:app` và các URL API giữ nguyên.

Kiểm thử trong `tests/` chạy offline, mock phần khởi tạo dịch vụ. Xem
[thiết lập chatbot](docs/SETUP_CHATBOT.md) và
[thiết lập toàn bộ stack](docs/SETUP_FULL_STACK.md) để cấu hình và kiểm tra tích hợp thật.

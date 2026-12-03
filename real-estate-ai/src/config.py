import os
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from pathlib import Path

import yaml


def positive(name, default, cast=int):
    value = cast(os.getenv(name, str(default)))
    import math
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return value


def load_defaults():
    path = Path(__file__).resolve().parents[1] / "config.yaml"
    with path.open(encoding="utf-8") as stream:
        defaults = yaml.safe_load(stream)
    if not isinstance(defaults, dict) or any(
        not isinstance(key, str) or not isinstance(value, (str, int, float, bool))
        for key, value in defaults.items()
    ):
        raise ValueError("config.yaml must contain a mapping of scalar defaults")
    return {key: str(value).lower() if isinstance(value, bool) else str(value)
            for key, value in defaults.items()}


@dataclass(frozen=True)
class Settings:
    llm_provider: str = "gemini"
    google_api_key: str = field(default="", repr=False)
    google_llm_api_key: str = field(default="", repr=False)
    google_embedding_api_key: str = field(default="", repr=False)
    llm_model: str = ""
    embedding_model: str = "models/gemini-embedding-001"
    chunk_size: int = 450
    chunk_overlap: int = 50
    vector_provider: str = "qdrant"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = field(default="", repr=False)
    collection: str = "realestate_gemini_dev_v1"
    state_database_url: str = field(default="", repr=False)
    source_provider: str = "backend"
    property_api_url: str = "http://127.0.0.1:8080/api/internal/ai"
    property_api_token: str = field(default="", repr=False)
    source_timeout: float = 10.0
    rerank_enabled: bool = False
    rerank_base_url: str = "http://127.0.0.1:8001"
    rerank_model: str = "Qwen/Qwen3-Reranker-0.6B"
    rerank_api_key: str = field(default="", repr=False)
    candidate_limit: int = 20
    lexical_fusion: bool = True
    postgres_lexical: bool = False
    top_n: int = 5
    timeout: float = 5.0
    concurrency: int = 1
    document_chars: int = 4000
    context_chars: int = 16000
    max_output_tokens: int = 2048

    @classmethod
    def from_env(cls):
        defaults = load_defaults()

        def env(name, default=""):
            return os.getenv(name, defaults.get(name, default))

        def number(name, default, cast=int):
            return positive(name, defaults.get(name, default), cast)

        enabled = env("RERANK_ENABLED", "false").lower()
        if enabled not in {"true", "false"}:
            raise ValueError("RERANK_ENABLED must be true/false")
        settings = cls(
            llm_provider=env("LLM_PROVIDER", "gemini"),
            google_api_key=env("GOOGLE_API_KEY", ""),
            google_llm_api_key=env("GOOGLE_LLM_API_KEY", ""),
            google_embedding_api_key=env("GOOGLE_EMBEDDING_API_KEY", ""),
            llm_model=env("GEMINI_LLM_MODEL", ""),
            embedding_model=env("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001"),
            chunk_size=number("CHUNK_SIZE", 450),
            chunk_overlap=int(env("CHUNK_OVERLAP", "50")),
            vector_provider=env("VECTOR_STORE_PROVIDER", "qdrant"),
            qdrant_url=env("QDRANT_URL", "http://localhost:6333"),
            qdrant_api_key=env("QDRANT_API_KEY", ""),
            collection=env("QDRANT_COLLECTION", "realestate_gemini_dev_v1"),
            state_database_url=env("QDRANT_STATE_DATABASE_URL", "").strip(),
            source_provider=env("INDEX_SOURCE_PROVIDER", "backend"),
            property_api_url=env("PROPERTY_API_URL", "http://127.0.0.1:8080/api/internal/ai"),
            property_api_token=env("PROPERTY_API_TOKEN", ""),
            source_timeout=number("PROPERTY_API_TIMEOUT_SECONDS", 10, float),
            rerank_enabled=enabled == "true",
            rerank_base_url=env("RERANK_BASE_URL", "http://127.0.0.1:8001"),
            rerank_model=env("RERANK_MODEL", "Qwen/Qwen3-Reranker-0.6B"),
            rerank_api_key=env("RERANK_API_KEY", ""),
            candidate_limit=number("RERANK_CANDIDATE_LIMIT", 20),
            lexical_fusion=env("CHAT_LEXICAL_FUSION", "true").lower() == "true",
            postgres_lexical=env("CHAT_POSTGRES_LEXICAL", "false").lower() == "true",
            top_n=number("RERANK_TOP_N", 5),
            timeout=number("RERANK_TIMEOUT_SECONDS", 5, float),
            concurrency=number("RERANK_MAX_CONCURRENCY", 1),
            document_chars=number("RERANK_DOCUMENT_CHARS", 4000),
            context_chars=number("CONTEXT_MAX_CHARS", 16000),
            max_output_tokens=number("LLM_MAX_OUTPUT_TOKENS", 2048),
        )
        if not 0 <= settings.chunk_overlap < settings.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be >= 0 and less than CHUNK_SIZE")
        if settings.llm_provider not in {"gemini", "legacy"}:
            raise ValueError("LLM_PROVIDER must be gemini/legacy")
        if settings.vector_provider != "qdrant":
            raise ValueError("VECTOR_STORE_PROVIDER must be qdrant")
        if settings.top_n > settings.candidate_limit:
            raise ValueError("RERANK_TOP_N exceeds RERANK_CANDIDATE_LIMIT")
        if settings.source_provider != "backend":
            raise ValueError("INDEX_SOURCE_PROVIDER must be backend")
        if not settings.property_api_token:
            raise ValueError("Missing PROPERTY_API_TOKEN")
        if not settings.state_database_url:
            raise ValueError("Missing QDRANT_STATE_DATABASE_URL")
        for name in ("qdrant_url", "rerank_base_url", "property_api_url"):
            url = urlsplit(getattr(settings, name))
            if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password or url.query or url.fragment:
                raise ValueError(f"Invalid {name}")
        return settings

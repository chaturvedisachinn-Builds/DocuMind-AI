
from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes"}


@dataclass(frozen=True)
class Settings:
    data_dir: Path = Path(os.getenv("DOCUMIND_DATA_DIR", "data"))
    max_upload_bytes: int = int(os.getenv("DOCUMIND_MAX_UPLOAD_MB", "50")) * 1024 * 1024
    chunk_size: int = int(os.getenv("DOCUMIND_CHUNK_SIZE", "500"))
    chunk_overlap: int = int(os.getenv("DOCUMIND_CHUNK_OVERLAP", "75"))
    embedding_batch_size: int = int(os.getenv("DOCUMIND_EMBEDDING_BATCH_SIZE", "8"))
    enable_embeddings: bool = _bool("DOCUMIND_ENABLE_EMBEDDINGS")
    enable_chroma: bool = _bool("DOCUMIND_ENABLE_CHROMA")
    embedding_model: str = os.getenv("DOCUMIND_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    enable_reranker: bool = _bool("DOCUMIND_ENABLE_RERANKER")
    reranker_model: str = os.getenv("DOCUMIND_RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

    # Tesseract OCR executable path
    tesseract_cmd: str | None = os.getenv("TESSERACT_CMD")

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def sqlite_path(self) -> Path:
        return self.data_dir / "documind.sqlite3"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def image_dir(self) -> Path:
        return self.data_dir / "images"


settings = Settings()

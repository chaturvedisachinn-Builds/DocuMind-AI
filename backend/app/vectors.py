"""Lazy CPU-only MiniLM and ChromaDB adapter.

The optional imports keep the core API usable on low-memory systems until semantic
retrieval is explicitly enabled and its dependencies have been installed.
"""
from dataclasses import dataclass
from typing import Any
from .config import settings


@dataclass
class SemanticHit:
    chunk_id: str
    score: float


class VectorIndex:
    def __init__(self) -> None:
        self._model: Any = None
        self._collection: Any = None
        self.error: str | None = None

    @property
    def enabled(self) -> bool:
        return settings.enable_embeddings and settings.enable_chroma

    def _load(self) -> bool:
        if not self.enabled:
            return False
        if self._collection is not None:
            return True
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            settings.chroma_dir.mkdir(parents=True, exist_ok=True)
            self._model = SentenceTransformer(
                settings.embedding_model,
                device='cpu',
                local_files_only=True,
            )
            client = chromadb.PersistentClient(path=str(settings.chroma_dir))
            self._collection = client.get_or_create_collection('chunks', metadata={'hnsw:space': 'cosine'})
            self.error = None
            return True
        except Exception as error:
            self.error = str(error)
            self._model = None
            self._collection = None
            return False

    def add(self, chunks: list[tuple[str, str, int, str, int]]) -> None:
        if not chunks or not self._load():
            return
        texts = [row[3] for row in chunks]
        vectors = self._model.encode(texts, batch_size=settings.embedding_batch_size, show_progress_bar=False, normalize_embeddings=True).tolist()
        self._collection.upsert(ids=[row[0] for row in chunks], documents=texts, embeddings=vectors, metadatas=[{'document_id': row[1], 'page_number': row[2]} for row in chunks])

    def sync_document(self, document_id: str, chunks: list[tuple[str, str, int, str, int]]) -> bool:
        """Replace only this document's vectors after a successful chunk migration."""
        if not self._load():
            return False
        self._collection.delete(where={'document_id': document_id})
        self.add(chunks)
        return True

    def delete_document(self, document_id: str) -> None:
        if self._load():
            self._collection.delete(where={'document_id': document_id})

    def search(
        self,
        question: str,
        document_ids: list[str] | None,
        limit: int,
        page_number: int | None = None,
    ) -> list[SemanticHit]:
        if not self._load():
            return []
        filters = []
        if document_ids:
            filters.append({'document_id': {'$in': document_ids}})
        if page_number is not None:
            filters.append({'page_number': page_number})
        where = (
            None if not filters else filters[0]
            if len(filters) == 1 else {'$and': filters}
        )
        vector = self._model.encode([question], normalize_embeddings=True).tolist()
        count = self._collection.count()
        if not count:
            return []
        result = self._collection.query(query_embeddings=vector, n_results=min(limit, count), where=where, include=['distances'])
        return [SemanticHit(chunk_id=chunk_id, score=1 - float(distance)) for chunk_id, distance in zip(result['ids'][0], result['distances'][0])]


vector_index = VectorIndex()

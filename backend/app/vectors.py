"""Lazy CPU-only MiniLM and ChromaDB adapter.

Text chunks and visual descriptions use separate persistent Chroma collections.
The embedding model is loaded lazily and only from the local cache.
"""
from dataclasses import dataclass
from typing import Any

from .config import settings


@dataclass
class SemanticHit:
    chunk_id: str
    score: float


@dataclass
class VisualSemanticHit:
    image_id: str
    document_id: str
    page_number: int
    score: float


class VectorIndex:
    def __init__(self) -> None:
        self._model: Any = None
        self._collection: Any = None
        self._visual_collection: Any = None
        self._client: Any = None
        self.error: str | None = None

    @property
    def enabled(self) -> bool:
        return settings.enable_embeddings and settings.enable_chroma

    def _load(self) -> bool:
        if not self.enabled:
            return False
        if self._collection is not None and self._visual_collection is not None:
            return True
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer

            settings.chroma_dir.mkdir(parents=True, exist_ok=True)
            self._model = SentenceTransformer(
                settings.embedding_model,
                device="cpu",
                local_files_only=True,
            )
            self._client = chromadb.PersistentClient(path=str(settings.chroma_dir))
            # Preserve the existing text collection and its IDs/schema.
            self._collection = self._client.get_or_create_collection(
                "chunks",
                metadata={"hnsw:space": "cosine"},
            )
            # Visual descriptions live in their own collection. No text chunk
            # records are migrated, deleted, or overwritten by this feature.
            self._visual_collection = self._client.get_or_create_collection(
                "visual_assets",
                metadata={"hnsw:space": "cosine"},
            )
            self.error = None
            return True
        except Exception as error:
            self.error = str(error)
            self._model = None
            self._client = None
            self._collection = None
            self._visual_collection = None
            return False

    def add(self, chunks: list[tuple[str, str, int, str, int]]) -> None:
        if not chunks or not self._load():
            return
        texts = [row[3] for row in chunks]
        vectors = self._model.encode(
            texts,
            batch_size=settings.embedding_batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        ).tolist()
        self._collection.upsert(
            ids=[row[0] for row in chunks],
            documents=texts,
            embeddings=vectors,
            metadatas=[
                {"document_id": row[1], "page_number": row[2]}
                for row in chunks
            ],
        )

    def sync_document(
        self,
        document_id: str,
        chunks: list[tuple[str, str, int, str, int]],
    ) -> bool:
        """Replace only this document's text vectors after a chunk migration."""
        if not self._load():
            return False
        self._collection.delete(where={"document_id": document_id})
        self.add(chunks)
        return True

    @staticmethod
    def _visual_id(document_id: str, image_id: str) -> str:
        # Chroma IDs must be unique within the visual collection.
        return f"{document_id}::{image_id}"

    def add_visual_assets(self, assets: list[dict]) -> bool:
        """Upsert Gemini descriptions into the independent visual collection."""
        if not assets or not self._load():
            return False

        records: dict[str, dict] = {}
        for asset in assets:
            description = (asset.get("description") or "").strip()
            document_id = asset.get("document_id")
            image_id = asset.get("image_id")
            if not description or not document_id or not image_id:
                continue

            occurrences = asset.get("occurrences") or []
            page_number = (
                int(occurrences[0]["page_number"])
                if occurrences
                else int(asset.get("page_number") or 1)
            )
            record_id = self._visual_id(str(document_id), str(image_id))
            records[record_id] = {
                "id": record_id,
                "description": description,
                "metadata": {
                    "document_id": str(document_id),
                    "image_id": str(image_id),
                    "page_number": page_number,
                },
            }

        if not records:
            return False

        rows = list(records.values())
        embeddings = self._model.encode(
            [row["description"] for row in rows],
            batch_size=settings.embedding_batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        ).tolist()
        self._visual_collection.upsert(
            ids=[row["id"] for row in rows],
            documents=[row["description"] for row in rows],
            embeddings=embeddings,
            metadatas=[row["metadata"] for row in rows],
        )
        return True

    def ensure_visual_assets(self, assets: list[dict]) -> bool:
        """Backfill visual descriptions that predate the semantic index."""
        if not assets or not self._load():
            return False

        grouped: dict[str, dict] = {}
        for asset in assets:
            description = (asset.get("description") or "").strip()
            document_id = asset.get("document_id")
            image_id = asset.get("image_id")
            if not description or not document_id or not image_id:
                continue
            record_id = self._visual_id(str(document_id), str(image_id))
            existing = grouped.get(record_id)
            page_number = int(asset.get("page_number") or 1)
            if existing is None:
                grouped[record_id] = {
                    "id": record_id,
                    "description": description,
                    "metadata": {
                        "document_id": str(document_id),
                        "image_id": str(image_id),
                        "page_number": page_number,
                    },
                }

        if not grouped:
            return False

        records = list(grouped.values())
        existing = self._visual_collection.get(
            ids=[row["id"] for row in records],
            include=["metadatas"],
        )
        existing_ids = set(existing.get("ids") or [])
        missing = [row for row in records if row["id"] not in existing_ids]
        if not missing:
            return True

        embeddings = self._model.encode(
            [row["description"] for row in missing],
            batch_size=settings.embedding_batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        ).tolist()
        self._visual_collection.upsert(
            ids=[row["id"] for row in missing],
            documents=[row["description"] for row in missing],
            embeddings=embeddings,
            metadatas=[row["metadata"] for row in missing],
        )
        return True

    def search_visual_assets(
        self,
        question: str,
        document_ids: list[str] | None,
        limit: int,
    ) -> list[VisualSemanticHit]:
        if not self._load():
            return []
        count = self._visual_collection.count()
        if not count:
            return []

        where = {"document_id": {"$in": document_ids}} if document_ids else None
        vector = self._model.encode(
            [question],
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()
        result = self._visual_collection.query(
            query_embeddings=vector,
            n_results=min(limit, count),
            where=where,
            include=["metadatas", "distances"],
        )

        hits = []
        ids = (result.get("ids") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        for metadata, distance in zip(metadatas, distances):
            if not metadata:
                continue
            hits.append(
                VisualSemanticHit(
                    image_id=str(metadata["image_id"]),
                    document_id=str(metadata["document_id"]),
                    page_number=int(metadata.get("page_number") or 1),
                    score=max(0.0, min(1.0, 1.0 - float(distance))),
                )
            )
        return hits

    def delete_document(self, document_id: str) -> None:
        if not self._load():
            return
        self._collection.delete(where={"document_id": document_id})
        self._visual_collection.delete(where={"document_id": document_id})

    def search(
        self,
        question: str,
        document_ids: list[str] | None,
        limit: int,
    ) -> list[SemanticHit]:
        if not self._load():
            return []
        where = {"document_id": {"$in": document_ids}} if document_ids else None
        vector = self._model.encode(
            [question],
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()
        count = self._collection.count()
        if not count:
            return []
        result = self._collection.query(
            query_embeddings=vector,
            n_results=min(limit, count),
            where=where,
            include=["distances"],
        )
        return [
            SemanticHit(chunk_id=chunk_id, score=1 - float(distance))
            for chunk_id, distance in zip(
                result["ids"][0],
                result["distances"][0],
            )
        ]


vector_index = VectorIndex()

from pydantic import BaseModel, Field
from typing import Literal


class PageEvidence(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    snippet: str
    score: float
    retrieval: Literal["bm25", "hybrid", "visual"]
    evidence_id: str | None = None
    heading: str | None = None
    start_word_index: int | None = None
    end_word_index: int | None = None
    highlight_rectangles: list[dict] = []
    selection_score: float | None = None


class DocumentSummary(BaseModel):
    id: str
    filename: str
    size_bytes: int
    page_count: int | None
    status: str
    created_at: str
    error: str | None = None


class DocumentDetail(DocumentSummary):
    text_pages: int = 0
    ocr_pages: int = 0
    table_count: int = 0
    image_count: int = 0
    chunk_count: int = 0


class QueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    document_ids: list[str] | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    answer: str
    answer_mode: Literal["gemini", "extractive", "abstained"]
    abstained: bool
    evidence: list[PageEvidence]
    query_latency_ms: float
    note: str | None = None
    cited_evidence_ids: list[str] = []

"""Optional CPU-only Cross-Encoder reranking, loaded only when enabled."""
from .config import settings


class Reranker:
    def __init__(self) -> None:
        self.model = None
        self.error: str | None = None

    def rank(self, question: str, candidates: list[tuple[object, float, str]]) -> list[tuple[object, float, str]]:
        return [item for item, _ in self.rank_scored(question, candidates)]

    def rank_scored(self, question: str, candidates: list[tuple[object, float, str]]) -> list[tuple[tuple[object, float, str], float | None]]:
        if not settings.enable_reranker or not candidates:
            return [(item, None) for item in candidates]
        try:
            if self.model is None:
                from sentence_transformers import CrossEncoder
                self.model = CrossEncoder(settings.reranker_model, device='cpu')
            scores = self.model.predict([(question, item[0]['content']) for item in candidates])
            return sorted(zip(candidates, [float(score) for score in scores]), key=lambda pair: pair[1], reverse=True)
        except Exception as error:
            self.error = str(error)
            return [(item, None) for item in candidates]


reranker = Reranker()

from __future__ import annotations

from typing import Iterable, List

from sentence_transformers import SentenceTransformer


class EmbeddingService:
    """Wrapper around sentence-transformers embedding model."""

    def __init__(self, model_name: str = "sentence-transformers/all-mpnet-base-v2") -> None:
        self.model = SentenceTransformer(model_name)

    def generate_embeddings(self, texts: Iterable[str]) -> List[List[float]]:
        text_list = list(texts)
        if not text_list:
            return []

        vectors = self.model.encode(text_list, convert_to_numpy=True, show_progress_bar=False)
        return vectors.tolist()

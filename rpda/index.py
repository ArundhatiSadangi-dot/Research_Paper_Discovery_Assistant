"""L6: FAISS vector index over chunks (TF-IDF embeddings, swappable for neural embeddings)."""
from __future__ import annotations

import numpy as np
import faiss
from sklearn.feature_extraction.text import TfidfVectorizer

from .ingest import Chunk


class VectorIndex:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True,
                                          stop_words="english", norm="l2")
        matrix = self.vectorizer.fit_transform([c.embed_text for c in chunks])
        vectors = np.ascontiguousarray(matrix.toarray(), dtype="float32")
        self.index = faiss.IndexFlatIP(vectors.shape[1])  # cosine, since vectors are L2-normalised
        self.index.add(vectors)

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.ascontiguousarray(self.vectorizer.transform(texts).toarray(), dtype="float32")

    def search(self, query: str, k: int = 10) -> list[tuple[Chunk, float]]:
        k = min(k, len(self.chunks))
        scores, ids = self.index.search(self.embed([query]), k)
        return [(self.chunks[i], float(s)) for s, i in zip(scores[0], ids[0]) if i >= 0 and s > 0]

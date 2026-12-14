"""Semantic product search for the boutique catalog.

Embeds product titles/descriptions and ranks them against a free-text query by
cosine similarity. Prefers ``sentence-transformers`` (``all-MiniLM-L6-v2``)
when installed; otherwise falls back to a scikit-learn TF-IDF vectorizer plus
cosine similarity. The module always loads, even when
``sentence-transformers`` is missing.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from sentence_transformers import SentenceTransformer  # type: ignore

    _SENTENCE_TRANSFORMERS_AVAILABLE = True
except Exception:  # pragma: no cover - heavy optional dependency
    _SENTENCE_TRANSFORMERS_AVAILABLE = False

_DEFAULT_MODEL = "all-MiniLM-L6-v2"


class SemanticSearch:
    """Semantic search over a product catalog.

    Products are dicts with ``id``, ``title`` and ``description`` keys.
    :meth:`search` returns a list of ``{"id": ..., "score": ...}`` dicts
    sorted by descending relevance.
    """

    def __init__(self, model_name: str = _DEFAULT_MODEL) -> None:
        self._model_name = model_name
        self._products: list[dict] = []
        self._texts: list[str] = []
        self._model: Any = None
        self._embeddings: np.ndarray | None = None
        self._vectorizer: TfidfVectorizer | None = None
        self._tfidf_matrix: np.ndarray | None = None
        self._use_transformers = _SENTENCE_TRANSFORMERS_AVAILABLE

    # ------------------------------------------------------------------ #
    # Indexing
    # ------------------------------------------------------------------ #
    def index(self, products: list[dict]) -> None:
        """Index products for searching.

        Each product must expose ``id``, ``title`` and ``description``.
        """
        self._products = list(products)
        self._texts = [
            f"{p.get('title', '')} {p.get('description', '')}".strip()
            for p in self._products
        ]
        self._embeddings = None
        self._tfidf_matrix = None

        if self._use_transformers:
            try:
                self._model = SentenceTransformer(self._model_name)  # type: ignore[call-arg]
                if self._texts:
                    self._embeddings = self._model.encode(
                        self._texts, convert_to_numpy=True, normalize_embeddings=True
                    )
            except Exception:  # pragma: no cover - fallback path
                self._use_transformers = False
                self._model = None
                self._embeddings = None

        if not self._use_transformers:
            self._vectorizer = TfidfVectorizer()
            if self._texts:
                self._tfidf_matrix = self._vectorizer.fit_transform(self._texts)

    # ------------------------------------------------------------------ #
    # Search
    # ------------------------------------------------------------------ #
    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Return up to ``top_k`` products most relevant to ``query``.

        Each result is ``{"id": <product id>, "score": <float>}`` with score in
        ``0..1`` (higher = more relevant). Returns ``[]`` when nothing is
        indexed.
        """
        if not self._products:
            return []

        top_k = max(1, min(int(top_k), len(self._products)))

        if self._use_transformers and self._model is not None and self._embeddings is not None:
            query_vec = self._model.encode(
                [query], convert_to_numpy=True, normalize_embeddings=True
            )
            similarities = cosine_similarity(query_vec, self._embeddings)[0]
        else:
            if self._vectorizer is None or self._tfidf_matrix is None:
                return []
            query_vec = self._vectorizer.transform([query])
            similarities = cosine_similarity(query_vec, self._tfidf_matrix)[0]

        order = np.argsort(-similarities)[:top_k]
        results: list[dict] = []
        for idx in order:
            results.append(
                {
                    "id": self._products[int(idx)].get("id"),
                    "score": round(float(similarities[int(idx)]), 4),
                }
            )
        return results

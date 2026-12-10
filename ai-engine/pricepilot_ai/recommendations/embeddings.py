"""Product feature embeddings combining TF-IDF text vectors and normalized price signals."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from pricepilot_ai.recommendations.recommender import CandidateProduct


@dataclass(frozen=True, slots=True)
class EmbeddingIndex:
    """L2-normalized embedding matrix for a catalog snapshot."""

    product_ids: list[str]
    slugs: list[str]
    vectors: np.ndarray
    feature_dim: int


def _candidate_document(candidate: CandidateProduct) -> str:
    spec_text = " ".join(f"{k} {v}" for k, v in sorted(candidate.specs.items()))
    return f"{candidate.title} {candidate.brand} {candidate.category} {spec_text}".strip()


def cosine_similarity_vectors(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity between two 1D vectors."""
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a <= 1e-12 or norm_b <= 1e-12:
        return 0.0
    return round(float(np.dot(vec_a, vec_b) / (norm_a * norm_b)), 6)


def build_product_embedding_index(
    candidates: Sequence[CandidateProduct],
    *,
    max_text_features: int = 128,
) -> EmbeddingIndex:
    """Encode catalog products into L2-normalized hybrid text + numeric feature vectors."""
    if not candidates:
        return EmbeddingIndex(
            product_ids=[],
            slugs=[],
            vectors=np.empty((0, 0), dtype=float),
            feature_dim=0,
        )

    docs = [_candidate_document(c) for c in candidates]
    vectorizer = TfidfVectorizer(
        max_features=max_text_features,
        ngram_range=(1, 2),
        stop_words="english",
    )
    text_matrix = vectorizer.fit_transform(docs).toarray()

    log_prices = [math.log1p(max(0.0, float(c.price))) for c in candidates]
    max_log_price = max(log_prices) if log_prices else 1.0
    norm_factor = max(1.0, max_log_price)

    numeric_rows = [
        [
            log_prices[i] / norm_factor * 0.5,
            min(1.0, max(0.0, candidates[i].discount_percent / 100.0)) * 0.3,
            min(1.0, max(0.0, candidates[i].popularity_score)) * 0.3,
        ]
        for i in range(len(candidates))
    ]
    combined = np.hstack([text_matrix, np.array(numeric_rows, dtype=float)])
    norms = np.linalg.norm(combined, axis=1, keepdims=True)
    norms = np.where(norms > 1e-12, norms, 1.0)
    normalized = combined / norms

    return EmbeddingIndex(
        product_ids=[c.product_id for c in candidates],
        slugs=[c.slug for c in candidates],
        vectors=normalized,
        feature_dim=int(normalized.shape[1]),
    )


def find_similar_products(
    index: EmbeddingIndex,
    target_product_id: str,
    *,
    top_k: int = 5,
) -> list[tuple[str, float]]:
    """Return top_k (product_id, cosine_similarity) pairs excluding the target product."""
    if target_product_id not in index.product_ids or len(index.product_ids) <= 1:
        return []

    target_pos = index.product_ids.index(target_product_id)
    target_vec = index.vectors[target_pos]
    sims = index.vectors @ target_vec

    results: list[tuple[str, float]] = []
    for idx, pid in enumerate(index.product_ids):
        if idx == target_pos:
            continue
        results.append((pid, round(float(sims[idx]), 4)))

    results.sort(key=lambda pair: -pair[1])
    return results[:top_k]

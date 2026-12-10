"""Item-item collaborative filtering with implicit/explicit interaction weights."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pricepilot_ai.recommendations.user_profiles import UserInteractionEvent

_EVENT_STRENGTH: dict[str, float] = {
    "view": 1.0,
    "click": 1.5,
    "wishlist": 2.5,
    "alert": 2.8,
    "purchase": 4.0,
    "dismiss": 0.0,
}


@dataclass(frozen=True, slots=True)
class CollaborativeScore:
    """Collaborative filtering prediction for a candidate product."""

    product_id: str
    score: float
    supporting_neighbors: int
    reason: str


class ItemCollaborativeModel:
    """Item-item cosine collaborative filtering over user interaction histories."""

    def __init__(self) -> None:
        self._item_ids: list[str] = []
        self._item_to_idx: dict[str, int] = {}
        self._user_histories: dict[str, dict[str, float]] = {}
        self._user_dismissed: dict[str, set[str]] = {}
        self._item_sim: np.ndarray = np.empty((0, 0), dtype=float)
        self._item_popularity: dict[str, float] = {}

    def fit(self, events: Sequence[UserInteractionEvent]) -> ItemCollaborativeModel:
        """Build user-item interaction matrix and compute item-item cosine similarities."""
        user_items: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        dismissed: dict[str, set[str]] = defaultdict(set)
        all_items: set[str] = set()
        item_totals: dict[str, float] = defaultdict(float)

        for event in events:
            all_items.add(event.product_id)
            if event.event_type == "dismiss":
                dismissed[event.user_id].add(event.product_id)
                continue
            strength = _EVENT_STRENGTH.get(event.event_type, 1.0)
            if event.rating is not None:
                strength += max(0.0, (event.rating - 2.5) * 0.5)
            user_items[event.user_id][event.product_id] += strength
            item_totals[event.product_id] += strength

        self._item_ids = sorted(all_items)
        self._item_to_idx = {pid: i for i, pid in enumerate(self._item_ids)}
        self._user_histories = {u: dict(items) for u, items in user_items.items()}
        self._user_dismissed = dict(dismissed)

        max_pop = max(item_totals.values()) if item_totals else 1.0
        self._item_popularity = {
            pid: round(item_totals.get(pid, 0.0) / max(1.0, max_pop), 4)
            for pid in self._item_ids
        }

        users = sorted(user_items.keys())
        n_users = len(users)
        n_items = len(self._item_ids)
        if n_users == 0 or n_items == 0:
            self._item_sim = np.empty((0, 0), dtype=float)
            return self

        mat = np.zeros((n_users, n_items), dtype=float)
        for u_idx, uid in enumerate(users):
            for pid, val in user_items[uid].items():
                mat[u_idx, self._item_to_idx[pid]] = val

        item_vecs = mat.T
        norms = np.linalg.norm(item_vecs, axis=1, keepdims=True)
        norms = np.where(norms > 1e-12, norms, 1.0)
        normed = item_vecs / norms
        self._item_sim = normed @ normed.T
        return self

    def recommend_for_user(
        self,
        user_id: str,
        candidate_ids: Sequence[str],
        *,
        exclude_interacted: bool = True,
        limit: int = 5,
    ) -> list[CollaborativeScore]:
        """Score candidate_ids for user_id using item-item neighbor similarity."""
        history = self._user_histories.get(user_id, {})
        dismissed = self._user_dismissed.get(user_id, set())

        results: list[CollaborativeScore] = []
        for pid in candidate_ids:
            if pid in dismissed:
                continue
            if exclude_interacted and pid in history:
                continue

            if not history or pid not in self._item_to_idx:
                pop = self._item_popularity.get(pid, 0.0)
                results.append(
                    CollaborativeScore(
                        product_id=pid,
                        score=round(pop * 0.5, 4),
                        supporting_neighbors=0,
                        reason="Popular among PricePilot shoppers.",
                    )
                )
                continue

            target_idx = self._item_to_idx[pid]
            weighted_sum = 0.0
            sim_sum = 0.0
            neighbors = 0

            for seen_pid, weight in history.items():
                seen_idx = self._item_to_idx.get(seen_pid)
                if seen_idx is None:
                    continue
                sim = float(self._item_sim[target_idx, seen_idx])
                if sim > 0.0:
                    weighted_sum += sim * weight
                    sim_sum += sim
                    neighbors += 1

            raw_score = (weighted_sum / sim_sum) / 4.0 if sim_sum > 0 else 0.0
            clamped = round(min(1.0, max(0.0, raw_score)), 4)
            reason = (
                f"Co-shopped by users with similar taste ({neighbors} neighbor match(es))."
                if neighbors > 0
                else "Recommended from catalog activity."
            )
            results.append(
                CollaborativeScore(
                    product_id=pid,
                    score=clamped,
                    supporting_neighbors=neighbors,
                    reason=reason,
                )
            )

        results.sort(key=lambda r: (-r.score, -r.supporting_neighbors))
        return results[:limit]

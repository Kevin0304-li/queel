from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class VectorItem:
    id: str
    vector: List[float]
    metadata: Dict[str, str]


class InMemoryVectorStore:
    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.items: Dict[str, VectorItem] = {}

    def upsert(self, item_id: str, vector: List[float], metadata: Dict[str, str]) -> None:
        self.items[item_id] = VectorItem(id=item_id, vector=vector, metadata=metadata)

    def cosine_similarity(self, a: List[float], b: List[float]) -> float:
        if not a or not b:
            return 0.0
        # Safe dot product and norms
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(y * y for y in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Tuple[str, float]]:
        scored: List[Tuple[str, float]] = []
        for item_id, item in self.items.items():
            score = self.cosine_similarity(query_vector, item.vector)
            scored.append((item_id, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]



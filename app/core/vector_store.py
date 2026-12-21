"""Vector store mínimo: en memoria, persistido en un archivo JSON.

Sirve para aprender y para pocos miles de chunks. Para producción se
reemplaza por Chroma/pgvector/Qdrant manteniendo la misma interfaz.
"""

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Chunk:
    text: str
    source: str
    vector: list[float]


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float


def cosine_similarity(a: list[float], b: list[float]) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return math.sumprod(a, b) / norm if norm else 0.0


class VectorStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.chunks: list[Chunk] = []

    def add(self, chunks: list[Chunk]) -> None:
        self.chunks.extend(chunks)

    def clear(self) -> None:
        self.chunks = []

    def search(self, query_vector: list[float], k: int) -> list[ScoredChunk]:
        scored = [
            ScoredChunk(chunk=c, score=cosine_similarity(query_vector, c.vector))
            for c in self.chunks
        ]
        scored.sort(key=lambda s: s.score, reverse=True)
        return scored[:k]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(c) for c in self.chunks]
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def load(self) -> None:
        if not self.path.exists():
            self.chunks = []
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.chunks = [Chunk(**item) for item in data]

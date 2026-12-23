"""Búsqueda de chunks por similitud de embeddings (pgvector, distancia coseno).

Reemplaza al prototipo con índice JSON (retriever.py): busca en content.chunk.
La consulta se embebe con el MISMO modelo que los chunks (embeddings.py).
"""

from dataclasses import dataclass

from openai import AsyncOpenAI
from sqlalchemy import Connection, select

from app.core.schema import chunk
from app.indexing.chunking.embeddings import embed_texts


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    page_start: int
    page_end: int
    heading: str
    content: str
    score: float  # similitud coseno: 1 = idéntico, 0 = sin relación

    def covers(self, page: int) -> bool:
        return self.page_start <= page <= self.page_end


def search_by_vector(conn: Connection, vector: list[float], k: int = 5) -> list[Hit]:
    """Los k chunks más parecidos a `vector`, del más al menos parecido."""
    distance = chunk.c.embedding.cosine_distance(vector).label("distance")
    rows = conn.execute(
        select(chunk.c.id, chunk.c.page_start, chunk.c.page_end, chunk.c.heading, chunk.c.content, distance)
        .where(chunk.c.embedding.is_not(None))
        .order_by(distance)
        .limit(k)
    )
    return [Hit(r.id, r.page_start, r.page_end, r.heading, r.content, 1 - r.distance) for r in rows]


async def search(client: AsyncOpenAI, conn: Connection, query: str, k: int = 5) -> list[Hit]:
    [vector] = await embed_texts(client, [query])
    return search_by_vector(conn, vector, k)

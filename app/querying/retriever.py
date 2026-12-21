from app.core.embeddings import embed
from app.core.vector_store import ScoredChunk, VectorStore


async def retrieve(question: str, store: VectorStore, k: int) -> list[ScoredChunk]:
    [query_vector] = await embed([question])
    return store.search(query_vector, k)

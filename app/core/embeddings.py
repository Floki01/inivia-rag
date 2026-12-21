"""Embeddings compartidos por indexing y querying.

Ambas fases DEBEN usar esta misma función: vectores de modelos distintos
no son comparables entre sí.
"""

from app.config import settings
from app.core.openai_client import get_openai_client

BATCH_SIZE = 100


async def embed(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    client = get_openai_client()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        response = await client.embeddings.create(
            model=settings.openai_embedding_model, input=batch
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors

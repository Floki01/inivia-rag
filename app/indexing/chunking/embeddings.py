"""Embeddings de los chunks con la API de OpenAI. Único módulo de chunking que llama a OpenAI.

Se embebe `heading + contenido`, no solo el contenido: un chunk como "RECUERDA:
- Controlar la presión..." no dice de qué tema es, pero su heading sí
("Capítulo 2: ... > Los neumáticos"). Así la búsqueda lo encuentra también por
el tema de su sección.
"""

from openai import AsyncOpenAI

from app.config import settings
from app.indexing.chunking.chunker import Chunk

BATCH_SIZE = 100  # textos por llamada (la API acepta hasta 2048)


def embedding_text(chunk: Chunk) -> str:
    """El texto que se convierte en vector: ruta de títulos + contenido."""
    return f"{chunk.heading}\n\n{chunk.content}"


async def embed_texts(client: AsyncOpenAI, texts: list[str]) -> list[list[float]]:
    """Un vector por texto, en el mismo orden. Agrupa en lotes de BATCH_SIZE."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        response = await client.embeddings.create(
            model=settings.openai_embedding_model,
            input=texts[start : start + BATCH_SIZE],
            dimensions=settings.embedding_dimensions,
        )
        # La API devuelve `index` por cada vector: se ordena por él para no depender del orden.
        vectors.extend(d.embedding for d in sorted(response.data, key=lambda d: d.index))
    return vectors


async def embed_chunks(client: AsyncOpenAI, chunks: list[Chunk]) -> list[list[float]]:
    return await embed_texts(client, [embedding_text(c) for c in chunks])

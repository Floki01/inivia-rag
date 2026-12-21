from pathlib import Path

from app.config import settings
from app.core.embeddings import embed
from app.core.vector_store import Chunk, VectorStore
from app.indexing.chunking import split_text
from app.indexing.loaders import load_documents


async def run_indexing(docs_dir: Path, store: VectorStore) -> int:
    """load → chunk → embed → store. Reconstruye el índice completo."""
    documents = load_documents(docs_dir)

    texts: list[str] = []
    sources: list[str] = []
    for doc in documents:
        for piece in split_text(doc.text, settings.chunk_size, settings.chunk_overlap):
            texts.append(piece)
            sources.append(doc.source)

    vectors = await embed(texts)

    store.clear()
    store.add(
        [
            Chunk(text=t, source=s, vector=v)
            for t, s, v in zip(texts, sources, vectors, strict=True)
        ]
    )
    store.save()
    return len(texts)

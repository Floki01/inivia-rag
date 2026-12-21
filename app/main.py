from functools import lru_cache

from fastapi import Depends, FastAPI
from openai import AsyncOpenAI

from app.config import settings
from app.core.openai_client import get_openai_client
from app.core.vector_store import VectorStore
from app.indexing.pipeline import run_indexing
from app.querying.pipeline import answer_question
from app.schemas import ChatRequest, ChatResponse, IngestResponse

app = FastAPI(title="inivia-rag")


@lru_cache
def get_vector_store() -> VectorStore:
    store = VectorStore(settings.index_path)
    store.load()
    return store


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(store: VectorStore = Depends(get_vector_store)) -> IngestResponse:
    count = await run_indexing(settings.docs_dir, store)
    return IngestResponse(chunks_indexed=count)


@app.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    client: AsyncOpenAI = Depends(get_openai_client),
    store: VectorStore = Depends(get_vector_store),
) -> ChatResponse:
    result = await answer_question(req.question, store, client)
    return ChatResponse(answer=result.text, sources=result.sources)

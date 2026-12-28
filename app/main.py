from fastapi import Depends, FastAPI
from openai import AsyncOpenAI

from app.core.database import engine
from app.core.openai_client import get_openai_client
from app.querying.pipeline import answer_question
from app.querying.prompt import format_pages
from app.quiz.router import router as quiz_router
from app.schemas import ChatRequest, ChatResponse

app = FastAPI(title="inivia-rag")
app.include_router(quiz_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, client: AsyncOpenAI = Depends(get_openai_client)) -> ChatResponse:
    with engine.connect() as conn:
        result = await answer_question(client, conn, req.question)
    cited = [h for h in result.hits if any(h.covers(p) for p in result.cited_pages)]
    return ChatResponse(answer=result.text, sources=[f"{format_pages(h)} · {h.heading}" for h in cited])

from functools import lru_cache

from fastapi import Depends, FastAPI
from openai import AsyncOpenAI

from app.config import settings
from app.schemas import ChatRequest, ChatResponse

app = FastAPI(title="inivia-rag")


@lru_cache
def get_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(api_key=settings.openai_api_key or None)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest, client: AsyncOpenAI = Depends(get_openai_client)
) -> ChatResponse:
    completion = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": req.question}],
    )
    return ChatResponse(answer=completion.choices[0].message.content or "")

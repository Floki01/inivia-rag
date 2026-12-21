from dataclasses import dataclass

from openai import AsyncOpenAI

from app.config import settings
from app.core.vector_store import VectorStore
from app.querying.prompt import build_messages
from app.querying.retriever import retrieve


@dataclass
class Answer:
    text: str
    sources: list[str]


async def answer_question(
    question: str, store: VectorStore, client: AsyncOpenAI
) -> Answer:
    """retrieve → prompt → LLM."""
    chunks = await retrieve(question, store, settings.top_k)
    messages = build_messages(question, chunks)

    completion = await client.chat.completions.create(
        model=settings.openai_model, messages=messages
    )
    sources = list(dict.fromkeys(c.chunk.source for c in chunks))
    return Answer(text=completion.choices[0].message.content or "", sources=sources)

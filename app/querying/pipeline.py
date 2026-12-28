"""RAG: pregunta → top-k chunks (pgvector) → LLM → respuesta con páginas citadas."""

from dataclasses import dataclass

from openai import AsyncOpenAI
from pydantic import BaseModel, Field
from sqlalchemy import Connection

from app.config import settings
from app.querying.prompt import SYSTEM_PROMPT, build_input
from app.querying.vector_search import Hit, search


class RespuestaLLM(BaseModel):
    """Lo que el modelo debe devolver (salida estructurada)."""

    respuesta: str = Field(description="Respuesta en español, basada solo en el contexto.")
    paginas: list[int] = Field(description="Páginas de las fuentes usadas para responder; vacía si no se pudo.")


@dataclass(frozen=True)
class Answer:
    question: str
    text: str
    cited_pages: list[int]
    hits: list[Hit]  # el contexto que vio el modelo, para depurar y evaluar
    model: str


async def answer_question(
    client: AsyncOpenAI, conn: Connection, question: str, k: int = settings.top_k
) -> Answer:
    hits = await search(client, conn, question, k)
    response = await client.responses.parse(
        model=settings.openai_model,
        instructions=SYSTEM_PROMPT,
        input=build_input(question, hits),
        text_format=RespuestaLLM,
    )
    parsed = response.output_parsed
    return Answer(question, parsed.respuesta, sorted(set(parsed.paginas)), hits, response.model)

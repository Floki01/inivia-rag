from functools import lru_cache

from openai import AsyncOpenAI

from app.config import settings


@lru_cache
def get_openai_client() -> AsyncOpenAI:
    # 5 reintentos con espera creciente (el SDK trae 2): en corridas largas
    # (generar cientos de chunks) un corte de red puntual no debe tumbar todo.
    return AsyncOpenAI(api_key=settings.openai_api_key or None, max_retries=5)

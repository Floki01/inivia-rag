"""Interacción con el modelo multimodal. Único módulo de parsing que llama a OpenAI."""

from openai import AsyncOpenAI

from app.config import settings  # noqa: F401  (usado al completar extract_page)
from app.indexing.parsing.models import Block, PageExtraction  # noqa: F401
from app.indexing.parsing.prompts import (  # noqa: F401  (usados en build_vision_messages)
    SYSTEM_PROMPT,
    build_task,
)


def build_vision_messages(image_png: bytes, native_text: str) -> list[dict]:
    """Arma los mensajes para el modelo multimodal.

    - `system`: SYSTEM_PROMPT (task description + examples, fijo).
    - `user`:   la tarea concreta → texto de build_task() + imagen de la página.
    """
    # TODO(human): construir la lista de mensajes para chat.completions.
    raise NotImplementedError


async def extract_page(
    client: AsyncOpenAI, image_png: bytes, native_text: str
) -> list[Block]:
    """Envía UNA página (imagen + texto) al modelo y devuelve sus bloques.

    Usa structured outputs: `response_format=PageExtraction` obliga al modelo a
    responder con JSON válido según el esquema de models.py, y el SDK lo
    convierte directamente en objetos Pydantic.

    Recibe bytes y texto, no un `pymupdf.Page`: así este módulo no depende de
    PyMuPDF y se puede probar con cualquier imagen.
    """
    # TODO:
    #   messages = build_vision_messages(image_png, native_text)
    #   completion = await client.chat.completions.parse(
    #       model=settings.openai_vision_model,
    #       messages=messages,
    #       response_format=PageExtraction,
    #   )
    #   return completion.choices[0].message.parsed.bloques
    raise NotImplementedError

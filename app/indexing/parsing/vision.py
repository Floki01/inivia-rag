"""Interacción con el modelo multimodal. Único módulo de parsing que llama a OpenAI.

Usa la Responses API (`client.responses.parse`), igual que el notebook donde
se validó el prompt. Sus partes de contenido se llaman `input_text` e
`input_image` (en Chat Completions eran `text` e `image_url`).
"""

import base64
from dataclasses import dataclass

from openai import AsyncOpenAI

from app.config import settings
from app.indexing.parsing.models import TranscripcionLLM
from app.indexing.parsing.prompts import TASK_DESCRIPTION, build_task


@dataclass(frozen=True)
class Transcription:
    markdown: str
    model: str  # nombre exacto del modelo que respondió (incluye la versión)


def build_vision_input(
    image_png: bytes, page_number: int, draft_markdown: str, chapter_start: bool
) -> list[dict]:
    """Arma el input de UNA página: marca de página + borrador + imagen.

    Las instrucciones (TASK_DESCRIPTION) NO van aquí: se envían aparte como
    `instructions` en transcribe_page, igual que en el lab donde se validaron.

    Función pura: no llama a la API, solo arma el pedido (lo envía
    transcribe_page). Así se puede probar sin internet ni API key.
    """
    image_b64 = base64.b64encode(image_png).decode("ascii")
    return [
        {
            "role": "user",
            "content": [
                # El borrador va ANTES de la imagen: el modelo lee primero las
                # palabras exactas y luego mira la página para la estructura.
                {"type": "input_text", "text": build_task(page_number, draft_markdown, chapter_start)},
                {
                    "type": "input_image",
                    "image_url": f"data:image/png;base64,{image_b64}",
                    # "high": el modelo ve la página en alta resolución y lee la
                    # letra pequeña. Con "low" la reduce y no la leería.
                    "detail": "high",
                },
            ],
        }
    ]


async def transcribe_page(
    client: AsyncOpenAI,
    image_png: bytes,
    page_number: int,
    draft_markdown: str,
    chapter_start: bool,
) -> Transcription:
    """Envía UNA página (imagen + borrador) al modelo y devuelve su Markdown corregido.

    Structured outputs: `text_format=TranscripcionLLM` obliga al modelo a
    responder con ese esquema y el SDK lo entrega ya validado.
    """
    response = await client.responses.parse(
        model=settings.openai_vision_model,
        instructions=TASK_DESCRIPTION,
        input=build_vision_input(image_png, page_number, draft_markdown, chapter_start),
        text_format=TranscripcionLLM,
    )
    parsed = response.output_parsed
    if parsed is None:  # p. ej. el modelo se negó o la salida vino vacía/truncada
        raise ValueError("el modelo no devolvió una página parseable")
    return Transcription(markdown=parsed.contenido, model=response.model)

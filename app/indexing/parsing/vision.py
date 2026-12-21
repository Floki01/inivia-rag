"""Interacción con el modelo multimodal. Único módulo de parsing que llama a OpenAI."""

from dataclasses import dataclass

from openai import AsyncOpenAI

from app.config import settings
from app.indexing.parsing.models import PageExtraction
from app.indexing.parsing.prompts import SYSTEM_PROMPT  # noqa: F401  (usado en build_vision_messages)


@dataclass(frozen=True)
class VisionResult:
    """Respuesta del modelo + datos de uso para trazabilidad y costo."""

    extraction: PageExtraction
    model: str
    input_tokens: int
    output_tokens: int


def build_vision_messages(image_png: bytes, task_text: str) -> list[dict]:
    """Arma los mensajes para el modelo multimodal.

    - `system`: SYSTEM_PROMPT (task description + examples, fijo).
    - `user`:   la tarea concreta → `task_text` (de prompts.build_task) + imagen.
    """
    # TODO(human): construir la lista de mensajes para chat.completions.
    raise NotImplementedError


async def extract_page(client: AsyncOpenAI, image_png: bytes, task_text: str) -> VisionResult:
    """Envía UNA página (imagen + tarea) al modelo y devuelve su extracción.

    Usa structured outputs: `response_format=PageExtraction` obliga al modelo a
    responder con JSON válido según el esquema de models.py, y el SDK lo
    convierte directamente en un objeto Pydantic (`message.parsed`).

    Recibe bytes y texto, no un `pymupdf.Page`: así este módulo no depende de
    PyMuPDF y se puede probar con cualquier imagen.
    """
    completion = await client.chat.completions.parse(
        model=settings.openai_vision_model,
        messages=build_vision_messages(image_png, task_text),
        response_format=PageExtraction,
        temperature=0,  # extracción literal: sin creatividad
    )
    message = completion.choices[0].message
    if message.parsed is None:
        # El modelo puede negarse a responder (refusal) en vez de seguir el esquema.
        raise RuntimeError(f"El modelo no devolvió una extracción: {message.refusal!r}")

    usage = completion.usage
    return VisionResult(
        extraction=message.parsed,
        model=completion.model,
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
    )

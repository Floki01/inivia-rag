"""Trazas de las llamadas a OpenAI en Phoenix (tiempos, tokens y costo).

Apagado por defecto. Se activa con PHOENIX_TRACING=true en el .env y requiere
el servidor corriendo en otra terminal:

    uv run phoenix serve        → interfaz en http://localhost:6006

Phoenix y su instrumentación son dependencias de DESARROLLO (grupo `dev` de
pyproject.toml): por eso se importan dentro de la función y no arriba, así la
app funciona sin ellas cuando el tracing está apagado.
"""

import logging

from app.config import settings

log = logging.getLogger(__name__)


def setup_tracing(project_name: str):
    """Envía a Phoenix cada llamada al SDK de OpenAI. Devuelve el TracerProvider o None.

    Llama a esta función ANTES de hacer llamadas al modelo: solo se registran
    las que ocurren después. Al terminar, llama a `provider.force_flush()`
    para no perder las últimas trazas al cerrar el proceso.
    """
    if not settings.phoenix_tracing:
        return None

    try:
        from openinference.instrumentation.openai import OpenAIInstrumentor
        from phoenix.otel import register
    except ImportError as e:
        raise RuntimeError(
            "PHOENIX_TRACING=true pero Phoenix no está instalado: corre `uv sync --group dev`"
        ) from e

    provider = register(
        project_name=project_name,
        endpoint=f"{settings.phoenix_url.rstrip('/')}/v1/traces",
        verbose=False,
    )
    # Solo OpenAI: auto_instrument=True carga todos los instrumentadores
    # instalados y uno de ellos rompe al importar `mcp`.
    OpenAIInstrumentor().instrument(tracer_provider=provider)
    log.info("Phoenix: trazas en el proyecto '%s' (%s)", project_name, settings.phoenix_url)
    return provider

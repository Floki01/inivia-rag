"""Llamada al LLM que genera preguntas: un prompt por nivel de Bloom.

Los prompts viven en prompts/generador/<nivel>.md (versionados en git):
arriba del "---" van las instrucciones fijas; abajo, la tarea con variables
Mustache ({{n}}, {{heading}}, {{content}}), igual que en el Playground de Phoenix.
El nivel lo fija el CÓDIGO, no el modelo.
"""

import hashlib
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from app.config import settings

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts" / "generador"
Bloom = Literal["recordar", "comprender", "aplicar"]
NIVELES: tuple[Bloom, ...] = ("recordar", "comprender", "aplicar")


class PreguntaLLM(BaseModel):
    """Lo que devuelve el modelo (salida estructurada). Sin nivel: ese lo pone el código."""

    enunciado: str
    alternativas: list[str] = Field(description="Exactamente 4 alternativas.")
    correcta: int = Field(description="Índice (0-3) de la alternativa correcta.")
    explicacion: str = Field(description="Por qué la correcta es correcta, citando el texto.")


class PreguntasLLM(BaseModel):
    preguntas: list[PreguntaLLM]


@dataclass(frozen=True)
class Pregunta:
    """Pregunta generada, con su linaje (de qué chunk, con qué nivel, modelo y prompt)."""

    chunk_id: int
    bloom: Bloom
    enunciado: str
    alternativas: list[str]
    correcta: int
    explicacion: str
    model: str
    prompt_version: str

    @property
    def respuesta(self) -> str:
        return self.alternativas[self.correcta]


@dataclass(frozen=True)
class Prompt:
    instrucciones: str
    tarea: str
    version: str  # "<nivel>-<hash del archivo>": si editas el .md, cambia la versión


def cargar_prompt(nivel: Bloom) -> Prompt:
    texto = (PROMPTS_DIR / f"{nivel}.md").read_text(encoding="utf-8")
    instrucciones, tarea = texto.split("\n---\n", 1)
    version = f"{nivel}-{hashlib.sha256(texto.encode()).hexdigest()[:8]}"
    return Prompt(instrucciones.strip(), tarea.strip(), version)


def rellenar(plantilla: str, **variables) -> str:
    for nombre, valor in variables.items():
        plantilla = plantilla.replace("{{" + nombre + "}}", str(valor))
    return plantilla


def mezclar(p: PreguntaLLM, rng: random.Random) -> PreguntaLLM:
    """Baraja las alternativas: los LLM tienden a dejar la correcta siempre en la misma letra."""
    orden = list(range(len(p.alternativas)))
    rng.shuffle(orden)
    return p.model_copy(update={
        "alternativas": [p.alternativas[i] for i in orden],
        "correcta": orden.index(p.correcta),
    })


def es_valida(p: PreguntaLLM) -> bool:
    """Chequeo de forma (por código): 4 alternativas distintas y un índice correcto en rango."""
    alts = [a.strip().lower() for a in p.alternativas]
    return len(alts) == 4 and len(set(alts)) == 4 and 0 <= p.correcta < 4


async def generar(
    client: AsyncOpenAI,
    chunk_id: int,
    heading: str,
    content: str,
    nivel: Bloom,
    n: int = 2,
    model: str = settings.openai_vision_model,
    rng: random.Random | None = None,
) -> list[Pregunta]:
    """Entre 0 y n preguntas del nivel pedido. Descarta las que no pasan el chequeo de forma."""
    rng = rng or random.Random()
    prompt = cargar_prompt(nivel)
    response = await client.responses.parse(
        model=model,
        instructions=prompt.instrucciones,
        input=rellenar(prompt.tarea, n=n, heading=heading, content=content),
        text_format=PreguntasLLM,
    )
    return [
        Pregunta(chunk_id, nivel, q.enunciado, q.alternativas, q.correcta, q.explicacion,
                 response.model, prompt.version)
        for q in (mezclar(p, rng) for p in response.output_parsed.preguntas if es_valida(p))
    ]

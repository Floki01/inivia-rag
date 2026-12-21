"""Caché en disco del parsing: `data/processed/<pdf>/page_NNN.json`.

El JSON es la copia DURABLE del trabajo del modelo (lo caro). La base de
datos se puede borrar (`docker compose down -v`) y recargar desde aquí en
segundos, sin volver a pagar las llamadas.

Los campos del JSON son exactamente los de `ParsedPage` (= tabla `pages`):

    {
      "book": "Libro para la conducción en Chile – Clase B",
      "source_file": "Libro_para_la_conduccion....pdf",
      "page_number": 38,
      "chapter_number": 2,
      "chapter_title": "Los principios de la conducción",
      "is_empty": false,
      "markdown": "## La energía y las leyes físicas\\n\\n### ...",
      "highlights": [{"kind": "destacado", "title": null, "section": "...", "content": "..."}],
      "model": "gpt-4o-mini-2024-07-18",
      "prompt_version": "v1",
      "input_tokens": 2310,
      "output_tokens": 640
    }
"""

import json
from dataclasses import asdict
from pathlib import Path

from app.indexing.parsing.models import Highlight, ParsedPage


def page_output_path(out_dir: Path, page_number: int) -> Path:
    """page_001.json, page_002.json, ... (el relleno con ceros mantiene el orden)."""
    return out_dir / f"page_{page_number:03d}.json"


def write_parsed_page(path: Path, parsed: ParsedPage) -> None:
    """Guarda la página como JSON legible (tildes y ñ sin escapar)."""
    data = asdict(parsed)
    data["highlights"] = [h.model_dump(mode="json") for h in parsed.highlights]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_parsed_page(path: Path) -> ParsedPage:
    data = json.loads(path.read_text(encoding="utf-8"))
    data["highlights"] = [Highlight.model_validate(h) for h in data["highlights"]]
    return ParsedPage(**data)

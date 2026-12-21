"""Persistencia del resultado del parsing en `data/processed/<pdf>/page_NNN.json`.

Se guarda JSON (no Markdown) porque así no se pierde nada de lo que devolvió
el modelo: el tipo de cada bloque y su ruta de sección. El chunking decide
después cómo agrupar los bloques.

Ejemplo de archivo:

    {
      "source": "Libro_para_la_conduccion....pdf",
      "page_number": 55,
      "chapter": "la persona en el tránsito",
      "blocks": [
        {"tipo": "titulo", "seccion": "Tablas resumen", "texto": "Tablas resumen"},
        {"tipo": "tabla",  "seccion": "Tablas resumen", "texto": "| Efectos ... |"}
      ]
    }
"""

from pathlib import Path

from app.indexing.parsing.models import ParsedPage


def page_output_path(out_dir: Path, page_number: int) -> Path:
    """Ruta del JSON de una página: page_001.json, page_002.json, ...

    El relleno con ceros mantiene el orden correcto al listar los archivos.
    """
    # TODO: out_dir / f"page_{page_number:03d}.json"
    raise NotImplementedError


def write_parsed_page(path: Path, parsed: ParsedPage) -> None:
    """Guarda la página como JSON legible (crea carpetas si faltan).

    Usar `ensure_ascii=False` e `indent=2`: así las tildes y la ñ se leen bien
    al revisar o corregir los archivos a mano.
    """
    # TODO: serializar source, page_number, chapter y blocks (b.model_dump()).
    raise NotImplementedError


def read_parsed_page(path: Path) -> ParsedPage:
    """Lee un `page_NNN.json` y lo convierte en ParsedPage. Lo usará el chunking."""
    # TODO: json.loads + Block.model_validate(...) para cada bloque.
    raise NotImplementedError

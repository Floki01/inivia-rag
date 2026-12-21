"""Punto de entrada: `uv run python -m app.indexing.parsing`.

Procesa todos los PDF de `settings.docs_dir` y deja el Markdown en
`settings.processed_dir/<nombre_del_pdf>/`.
"""

import asyncio

from app.config import settings
from app.core.openai_client import get_openai_client
from app.indexing.parsing.pipeline import parse_pdf


async def main() -> None:
    client = get_openai_client()
    for pdf_path in sorted(settings.docs_dir.glob("*.pdf")):
        out_dir = settings.processed_dir / pdf_path.stem
        written = await parse_pdf(pdf_path, out_dir, client)
        print(f"{pdf_path.name}: {len(written)} páginas nuevas en {out_dir}")


if __name__ == "__main__":
    asyncio.run(main())

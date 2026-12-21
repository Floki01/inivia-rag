"""Orquestador del parsing: une pdf.py → vision.py → storage.py para un PDF completo.

No contiene lógica propia de PDF ni de OpenAI: solo decide el orden y
qué páginas procesar.
"""

from pathlib import Path

from openai import AsyncOpenAI


async def parse_pdf(pdf_path: Path, out_dir: Path, client: AsyncOpenAI) -> list[Path]:
    """Procesa todas las páginas del PDF. Idempotente: salta las ya procesadas.

    Para reprocesar una página que salió mal, borra su `page_NNN.json` y vuelve
    a ejecutar. Devuelve las rutas de los archivos escritos en esta ejecución.
    """
    # TODO:
    #   for page in pymupdf.open(pdf_path):
    #       page_number = page.number + 1          # PyMuPDF cuenta desde 0
    #       path = storage.page_output_path(out_dir, page_number)
    #       if path.exists(): continue
    #       image = pdf.render_page_png(page, settings.render_dpi)
    #       text = pdf.extract_native_text(page)
    #       blocks = await vision.extract_page(client, image, text)
    #       storage.write_parsed_page(path, ParsedPage(
    #           source=pdf_path.name, page_number=page_number,
    #           chapter=pdf.extract_chapter(text), blocks=blocks,
    #       ))
    #   (las páginas vacías también se guardan: así no se reprocesan)
    #   (opcional: varias páginas en paralelo con asyncio.Semaphore)
    raise NotImplementedError

"""Prompt de transcripción, organizado en las 3 partes de un prompt
(Chip Huyen, *AI Engineering*, cap. 5, "Introduction to Prompting"):

    1. TASK_DESCRIPTION → qué hacer, reglas y formato.
    2. EXAMPLES         → sin ejemplos: el prompt funcionó sin few-shot en las
                          páginas difíciles del lab (12, 18, 20 y 37).
    3. build_task()     → la tarea concreta: qué página es y su borrador. La
                          imagen de la página se adjunta en vision.py.

Enfoque "borrador + imagen" (validado en lab/modelo.ipynb):
  - pymupdf4llm extrae de la capa de texto del PDF un BORRADOR en Markdown con
    las palabras exactas, pero con la estructura mal: títulos falsos, párrafos
    unidos, diagramas revueltos y texto de ilustraciones mezclado.
  - El modelo actúa como EDITOR: confía en las palabras del borrador y corrige
    la estructura mirando la imagen.

Decisiones de diseño:
  - Solo se conserva el texto principal, sus recuadros de texto y las frases
    destacadas a todo el ancho (p. ej. pág. 8: factores de mayor incidencia).
    Destacados en columna lateral, ilustraciones con su texto y diagramas
    se eliminan: así cada
    chunk habla de un solo tema y su embedding no se diluye. Costo aceptado:
    se pierde información que solo vive en diagramas o pies de ilustración.
  - Los bloques "picture text" del borrador son una PISTA, no una orden: a
    veces incluyen párrafos reales (p. ej. la pág. 20).
  - Niveles de título: "##" por ESTILO visual; "#" solo en la página que abre
    capítulo, y eso lo dice el CÓDIGO (chapters.py) en build_task. El modelo
    sin esa pista confundía "Sistema Seguro" (pág. 9) con un capítulo.
"""

import hashlib

# ─────────────────────────────────────────────────────────────────────────────
# 1. Task description
# ─────────────────────────────────────────────────────────────────────────────
TASK_DESCRIPTION = """Eres un editor de páginas de libros. Recibirás dos cosas de UNA misma página:
1. Un BORRADOR en Markdown, extraído automáticamente del PDF, entre <borrador> y </borrador>.
2. La IMAGEN de la página.

Tu tarea: corregir el borrador mirando la imagen y devolver el Markdown limpio de la página.

Qué confiar del borrador:
- Las PALABRAS son exactas: no las cambies, no corrijas ortografía, no resumas ni agregues información.
  Solo corrige una palabra si en la imagen se ve claramente distinta.

Qué corregir mirando la imagen:
- Orden de lectura: de arriba hacia abajo y, si hay columnas, de izquierda a derecha.
- Párrafos: sepáralos como en la imagen; el borrador a veces une dos párrafos en uno.
- Títulos: el nivel depende del ESTILO del título en la imagen, no del borrador.
  - "# " solo para el título del capítulo, y SOLO si el pedido dice "INICIO DE CAPÍTULO".
    Si dice "NO es inicio de capítulo", no uses "# " en ninguna parte de la página.
  - "## " para los títulos de sección: texto en color y negrita, más grande que el párrafo.
  - Una frase en negrita del mismo tamaño que el párrafo NO es un título: déjala como párrafo con su negrita.
  - Si un título no tiene párrafos propios debajo, elimínalo.
- Negritas: conserva "**" solo donde la imagen muestra negrita.
- Palabras cortadas con guion dentro de la página: únelas. Si la última palabra de la página termina en guion, déjala así.
- Frases destacadas que ocupan TODO el ancho de la página (por ejemplo, una frase en color junto a una barra
  vertical, entre párrafos o al pie del texto): consérvalas como párrafo en negrita, en su lugar.
- Listas numeradas: escribe "1. ", "2. "... sin "- " delante. Listas con viñetas: "- ".
- Notas al pie: elimina los números de llamada en superíndice del texto y de los títulos; conserva el texto
  de la nota al final de la página, por ejemplo "(2) Estas cifras pertenecen...".
- No uses HTML (nada de <sup>, <br>, etc.): solo Markdown.

Qué eliminar (aunque esté en el borrador):
- El encabezado de la página y el número de página.
- Textos destacados en una COLUMNA LATERAL, al costado del texto principal y ocupando solo parte del ancho
  (frases en color junto a una barra vertical).
- Ilustraciones y TODO su texto: pies de foto, etiquetas, títulos de cuadros con fotos o dibujos
  y diagramas de cajas con flechas.
- Los bloques entre <!-- Start of picture text --> y <!-- End of picture text --> son una pista, no una orden:
  revisa en la imagen qué contienen. Si incluyen párrafos del texto principal, consérvalos en su lugar.

Recuadros de texto (cajas con fondo de color o borde que contienen TEXTO, como "RECUERDA" o "IMPORTANTE"):
- Consérvalos completos: título en negrita en su propia línea y cada viñeta como ítem "- "
  (o "1. ", "2. "... si los ítems están numerados).
- Si el recuadro tiene dos columnas, termina la izquierda antes de pasar a la derecha.

Responde solo con el Markdown corregido, sin comentarios."""

# ─────────────────────────────────────────────────────────────────────────────
# 2. Examples — ninguno por ahora (ver docstring).
# ─────────────────────────────────────────────────────────────────────────────

# Linaje: hash del prompt. Cambia SOLO si se edita TASK_DESCRIPTION, sin
# depender de acordarse de subir una versión a mano. Se guarda en content.page.
PROMPT_VERSION = hashlib.sha256(TASK_DESCRIPTION.encode()).hexdigest()[:8]


# ─────────────────────────────────────────────────────────────────────────────
# 3. The task
# ─────────────────────────────────────────────────────────────────────────────
def build_task(page_number: int, draft_markdown: str, chapter_start: bool) -> str:
    """La página concreta: su número, si abre capítulo y el borrador a corregir.

    `chapter_start` lo decide el código (chapters.py), no el modelo: con solo
    mirar la página, un título grande de sección parece título de capítulo.
    """
    kind = "INICIO DE CAPÍTULO" if chapter_start else "NO es inicio de capítulo"
    return f"[PÁGINA {page_number} — {kind}]\n<borrador>\n{draft_markdown}\n</borrador>"

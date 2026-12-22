"""Correcciones DETERMINISTAS sobre el Markdown que devuelve el modelo.

El prompt le dice al modelo qué hacer, pero el modelo no es determinista: a
veces se equivoca en casos límite (p. ej. puso "# Sistema Seguro" en la pág. 9,
que no abre capítulo). Lo que el código sabe con certeza se GARANTIZA aquí,
después de la respuesta, en vez de confiar solo en el prompt.

Funciones puras: sin modelo ni base de datos, fáciles de probar.
"""


def fix_heading_levels(markdown: str, chapter_start: bool) -> str:
    """Asegura que solo la página que abre un capítulo tenga títulos "# ".

    `chapter_start` viene de chapters.py (la página es `first_page` de su capítulo).
    """
    lines = markdown.splitlines()
    seen_h1 = False
    for i, line in enumerate(lines):
        if not line.startswith("# "):  # "## " o "### " no empiezan con "# "
            continue
        # Fuera del inicio de capítulo no hay "# "; dentro, solo el primero.
        if chapter_start and not seen_h1:
            seen_h1 = True
        else:
            lines[i] = "#" + line
    return "\n".join(lines)

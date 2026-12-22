"""Prompt de transcripción, organizado en las 3 partes de un prompt
(Chip Huyen, *AI Engineering*, cap. 5, "Introduction to Prompting"):

    1. TASK_DESCRIPTION → qué hacer, reglas y formato (con etiquetas en línea).
    2. EXAMPLES         → sin ejemplos: el prompt funcionó bien sin few-shot
                          en las primeras 67 páginas (ver notebook).
    3. build_task()     → la tarea concreta: qué página es. La imagen de la
                          página se adjunta en vision.py.

Decisiones de diseño:
  - Recuadros, destacados, tablas y gráficos van EN LÍNEA con etiquetas
    ([RECUADRO], [DESTACADO]...), no aparte: así quedan junto a su sección y el
    chunking puede usar las etiquetas para no cortarlos por la mitad.
  - Gráficos: solo si sus valores están ESCRITOS. Si hay que estimarlos por el
    largo de una barra, se omiten: preferimos perder información antes que
    inventarla.
"""

import hashlib

# ─────────────────────────────────────────────────────────────────────────────
# 1. Task description
# ─────────────────────────────────────────────────────────────────────────────
TASK_DESCRIPTION = """Transcribe fielmente la página del libro del conductor a markdown.
- No resumas, no corrijas ni agregues información.
- Respeta el orden de lectura humano: primero el texto principal, uniendo cada concepto con su descripción.
- Usa '#' para capítulos, '###' para secciones y '#####' para subsecciones.
- Omite números de página y encabezados o pies repetidos.
- Si algo es ilegible, escribe [ilegible]; no lo inventes.

Etiqueta los elementos que no son texto principal, cada uno en su propio bloque:
- Recuadros con título: "[RECUADRO] <título>" en la primera línea y debajo su contenido.
- Textos destacados al margen o en franjas de color: "[DESTACADO] <texto>".
- Gráficos e infografías: transcríbelos SOLO si sus valores están escritos como texto o números
  en la imagen. Formato: "[GRÁFICO] <título>" y debajo una línea por dato, "- <etiqueta>: <valor>",
  por ejemplo "- 110 km/h: 33 m". Si para leer un valor hay que estimarlo por el largo de una barra,
  el tamaño o el color, omite el gráfico completo: nunca estimes valores.
- Diagramas con flechas o cajas conectadas: "[DIAGRAMA] <título o tema>" y debajo una lista anidada
  que siga las flechas desde el origen hasta el final; cada nivel completa la idea del nivel anterior.
- Tablas: "[TABLA] <título>" y debajo la tabla en markdown.
- Omite fotos, ilustraciones e imágenes cuya información solo se entiende viéndolas.
- Notas al pie: "[NOTA] <texto>", al final de la página."""

# ─────────────────────────────────────────────────────────────────────────────
# 2. Examples — ninguno por ahora (ver docstring).
# ─────────────────────────────────────────────────────────────────────────────

# Linaje: hash del prompt. Cambia SOLO si se edita TASK_DESCRIPTION, sin
# depender de acordarse de subir una versión a mano. Se guarda en content.page.
PROMPT_VERSION = hashlib.sha256(TASK_DESCRIPTION.encode()).hexdigest()[:8]


# ─────────────────────────────────────────────────────────────────────────────
# 3. The task
# ─────────────────────────────────────────────────────────────────────────────
def build_task(page_number: int) -> str:
    """Marca de la página concreta que se envía junto a su imagen."""
    return f"[PÁGINA {page_number}]"

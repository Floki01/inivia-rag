"""Prompt del modelo multimodal, organizado en las 3 partes de un prompt
(Chip Huyen, *AI Engineering*, cap. 5, "Introduction to Prompting"):

    1. TASK_DESCRIPTION → qué debe hacer el modelo, su rol y el formato de salida.
    2. EXAMPLES         → ejemplos de entrada → salida esperada (few-shot).
    3. build_task()     → la tarea concreta: UNA página y su contexto. La imagen
                          de esa página se adjunta en vision.py.

Las partes 1 y 2 son fijas → mensaje `system` (`SYSTEM_PROMPT`).
La parte 3 cambia por página → mensaje `user`.

Decisiones de diseño (ver README):
  - Texto principal en Markdown; recuadros y destacados van aparte (highlights).
  - Jerarquía de títulos según el ESTILO VISUAL, para que sea igual en todo el libro.
    El `#` (capítulo) no lo escribe el modelo: lo asignas tú en chapters.py.
  - Figuras: se transcriben solo si sus números están ESCRITOS. Si hay que
    estimarlos desde un eje o una barra, se ignoran: preferimos perder
    información antes que inventarla.

El esquema de salida (JSON) está en models.py → `PageExtraction`.
"""

# Cambia la versión cada vez que modifiques el prompt: queda guardada en cada
# página procesada y permite comparar resultados entre versiones.
PROMPT_VERSION = "v1"

# ─────────────────────────────────────────────────────────────────────────────
# 1. Task description: rol, qué hacer y formato de salida
# ─────────────────────────────────────────────────────────────────────────────
TASK_DESCRIPTION = """\
Eres un extractor de contenido del "Libro para la Conducción en Chile".
Recibirás la imagen de UNA página, el texto extraído del PDF de esa página y
el contexto de dónde está. Devuelve solo el JSON del esquema indicado.

OBJETIVO
Convertir la página en Markdown limpio para un sistema RAG, separando el
contenido principal de los recuadros y destacados.

FUENTES
- La imagen define la estructura: orden de lectura, títulos, qué es recuadro
  y qué texto pertenece a una figura.
- El texto extraído es la referencia de ortografía y cifras exactas.

CAMPO "markdown" — CONTENIDO PRINCIPAL
- Orden de lectura: respeta las columnas; lee la columna izquierda completa
  antes que la derecha.
- Títulos según su estilo visual (igual en todas las páginas):
    · título grande con barra o subrayado de color → ##
    · título pequeño en negrita de color          → ###
    · subtítulo menor dentro de una sección        → ####
  Nunca uses # : el capítulo se asigna fuera del modelo.
- Párrafos: transcritos literalmente. Conserva las negritas con **...**.
- Une las palabras cortadas con guion al final de línea ("demasia-do" → "demasiado").
- Si una figura interrumpe una oración, une la oración sin la figura.
- Listas con "- ". Tablas impresas como tablas: en Markdown; si una celda
  tiene un punto, círculo o marca, escribe ✓; si está vacía, déjala vacía.
- NO incluyas aquí recuadros, destacados ni texto de figuras: van en "highlights".

CAMPO "highlights" — EXTRAS REVISABLES (en orden de aparición)
- destacado: frase resaltada fuera del texto corrido (barra lateral, color de
  fondo o texto de color en negrita aparte). title = null.
- recuadro: caja con encabezado o fondo de color. title = su encabezado;
  content = su contenido en Markdown (listas con "- "). Si la caja tiene dos
  columnas, lee la izquierda completa antes que la derecha.
- tabla_datos: figura o gráfico cuyos números ESTÁN ESCRITOS y forman filas y
  columnas. Transcríbela como tabla Markdown. title = el título de la figura.
- figura_texto: oración completa (con sujeto y verbo) escrita dentro de una
  figura, que se entiende sin mirar el dibujo. title = null.
- section: ruta de títulos donde aparece, con " > ", p. ej.
  "La energía y las leyes físicas > La distancia de detención".

REGLA PARA FIGURAS (aplícala a cada figura)
1. ¿Sus números están escritos? Sí, y forman una tabla → highlight tabla_datos.
2. ¿Hay que estimar valores desde un eje, una escala o el largo de una barra?
   → IGNORA la figura completa. No transcribas ninguno de sus valores.
3. Ilustraciones, fotos y diagramas sin datos → ignóralos. Rótulos sueltos
   ("Metros recorridos.", "Detención total del vehículo.") también se ignoran.
4. Una oración completa dentro de la figura → highlight figura_texto.

IGNORA SIEMPRE
El encabezado superior repetido, el número de página, el ícono del auto,
los códigos QR y los enlaces ("pinchando aquí").

PROHIBIDO
- Describir cómo se ve una ilustración.
- Estimar o inventar valores que no estén escritos.
- Agregar información que no esté en la página.
- Resumir o parafrasear: el texto se copia tal como aparece.

PÁGINA SIN CONTENIDO
Si es una portada, un separador o solo tiene imágenes: is_empty = true,
markdown = "" y highlights = [].
"""

# ─────────────────────────────────────────────────────────────────────────────
# 2. Examples: entrada → salida esperada (few-shot)
#
# Ficticios a propósito: con páginas reales del libro el modelo podría copiar
# ese contenido donde no corresponde. Enseñan el FORMATO, no datos.
# La entrada visual se describe entre [ ] porque aquí no hay imagen.
# ─────────────────────────────────────────────────────────────────────────────
EXAMPLES = """\
EJEMPLOS

Ejemplo 1 — título, destacado, recuadro y gráfico sin números escritos
Entrada:
  [Imagen: título grande subrayado "La conducción nocturna"; título azul
  pequeño "La visibilidad"; un párrafo con "luces bajas" en negrita; a la
  derecha, una frase azul con barra lateral: "De noche, aumenta la distancia
  con el vehículo de adelante."; abajo, una caja con encabezado azul
  "ANTES DE SALIR DE NOCHE" y dos viñetas; al final, un gráfico de barras
  sin valores escritos, con un eje de 0 a 100 m.]
Salida:
{"is_empty": false,
 "markdown": "## La conducción nocturna\\n\\n### La visibilidad\\n\\nDe noche, usa **luces bajas** en zonas urbanas.",
 "highlights": [
  {"kind": "destacado", "title": null,
   "section": "La conducción nocturna > La visibilidad",
   "content": "**De noche, aumenta la distancia con el vehículo de adelante.**"},
  {"kind": "recuadro", "title": "Antes de salir de noche",
   "section": "La conducción nocturna > La visibilidad",
   "content": "- Limpia los focos.\\n- Revisa que todas las luces funcionen."}
 ]}
(El gráfico de barras se ignora: sus valores habría que estimarlos desde el eje.)

Ejemplo 2 — figura con números escritos y oración dentro de una figura
Entrada:
  [Imagen: título azul pequeño "El consumo"; figura con flechas: "60 km/h →
  5 L", "90 km/h → 7 L", "120 km/h → 9 L", titulada "CONSUMO CADA 100 KM";
  dentro de otra figura, la frase "El consumo aumenta con la velocidad." y los
  rótulos "Motor" y "Estanque".]
Salida:
{"is_empty": false,
 "markdown": "### El consumo",
 "highlights": [
  {"kind": "tabla_datos", "title": "Consumo cada 100 km",
   "section": "El consumo",
   "content": "| Velocidad | Consumo |\\n|---|---|\\n| 60 km/h | 5 L |\\n| 90 km/h | 7 L |\\n| 120 km/h | 9 L |"},
  {"kind": "figura_texto", "title": null, "section": "El consumo",
   "content": "El consumo aumenta con la velocidad."}
 ]}
(Los rótulos "Motor" y "Estanque" se ignoran: son etiquetas sueltas.)

Ejemplo 3 — página sin contenido
Entrada:
  [Imagen: portada de capítulo con una fotografía y el nombre del capítulo.]
Salida:
{"is_empty": true, "markdown": "", "highlights": []}
"""

# Partes fijas (1 + 2) → mensaje `system`
SYSTEM_PROMPT = f"{TASK_DESCRIPTION}\n{EXAMPLES}"


# ─────────────────────────────────────────────────────────────────────────────
# 3. The task: la página concreta y su contexto
# ─────────────────────────────────────────────────────────────────────────────
def build_task(
    native_text: str,
    *,
    page_number: int,
    chapter_title: str,
    previous_section: str | None,
) -> str:
    """Texto de la tarea concreta para UNA página (parte `text` del mensaje user).

    `previous_section` es la última sección de la página anterior: le dice al
    modelo dónde continúa el texto si la página empieza sin título, y qué
    nivel de título viene usando.
    """
    context = (
        f"Capítulo: {chapter_title}\n"
        f"Página: {page_number}\n"
        f"La página anterior terminó en la sección: {previous_section or '(ninguna)'}"
    )
    return (
        "Extrae el contenido de la página de la imagen adjunta.\n\n"
        f"CONTEXTO\n{context}\n\n"
        f'TEXTO EXTRAÍDO DEL PDF (referencia de ortografía)\n"""\n{native_text.strip()}\n"""'
    )

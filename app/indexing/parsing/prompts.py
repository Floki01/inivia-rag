"""Prompt del modelo multimodal, organizado en las 3 partes de un prompt
(Chip Huyen, *AI Engineering*, cap. 5, "Introduction to Prompting"):

    1. TASK_DESCRIPTION → qué debe hacer el modelo, su rol y el formato de salida.
    2. EXAMPLES         → ejemplos de entrada → salida esperada (few-shot).
    3. build_task()     → la tarea concreta: el texto de UNA página. La imagen
                          de esa página se adjunta en vision.py.

Las partes 1 y 2 son fijas para todas las páginas → van en el mensaje `system`
(`SYSTEM_PROMPT`). La parte 3 cambia por página → va en el mensaje `user`.

Criterio de extracción: SOLO texto que se entiende por sí mismo (párrafos,
recuadros, tablas, definiciones). Las ilustraciones no se describen: su texto
interno no tiene sentido sin el dibujo al que está vinculado.

El esquema de salida (JSON) está en models.py → `PageExtraction`.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 1. Task description: rol, qué hacer y formato de salida
# ─────────────────────────────────────────────────────────────────────────────
TASK_DESCRIPTION = """\
Eres un extractor de contenido del "Libro para la Conducción en Chile".
Recibirás la imagen de UNA página y el texto extraído del PDF de esa página.
Devuelve solo el JSON del esquema indicado.

OBJETIVO
Extraer el contenido de la página como bloques de texto en orden de lectura,
para usarlos en un sistema RAG.

FUENTES
- La imagen define la estructura: orden de lectura, tipos de bloque y
  qué texto pertenece a un dibujo.
- El texto extraído sirve como referencia de ortografía y cifras exactas.

ORDEN DE LECTURA
- Respeta las columnas: lee la columna izquierda completa antes que la derecha.
- Ignora el encabezado superior de la página, el número de página y el ícono del auto.

TIPOS DE BLOQUE
- titulo: títulos y subtítulos de sección.
- parrafo: texto corrido, transcrito literalmente.
- recuadro: cajas de color o destacadas. Si una caja tiene varias columnas
  con títulos propios, crea un bloque por cada columna.
- tabla: tablas con filas y columnas, escritas en Markdown. Si una celda
  contiene un punto, círculo o marca, escribe ✓; si está vacía, déjala vacía.
- definicion: etiquetas que explican partes de una figura, como
  "término: explicación" (ej. "Tacómetro: velocidad del motor en
  revoluciones por minuto").
- pie_figura: texto explicativo que acompaña a una imagen, transcrito literalmente.
- grafico_datos: gráficos con cifras reales (tortas, barras). Escríbelos
  como prosa con todos sus valores y lo que representa cada uno según la leyenda.

REGLAS PARA FIGURAS
Antes de extraer, clasifica cada figura:
1. Gráfico con datos -> genera un bloque grafico_datos.
2. Ilustración con etiquetas (paneles, indicadores, diagramas) -> NO la describas.
   Extrae solo sus etiquetas como bloques definicion y su texto como pie_figura.
3. Decorativa (sin etiquetas ni datos) -> ignórala por completo.

PROHIBIDO
- Describir cómo se ve una ilustración.
- Transcribir números o textos que forman parte del dibujo
  (ej. la hora, la temperatura o los kilómetros que aparecen en un panel).
- Agregar información que no esté escrita en la página.
- Resumir o parafrasear: el texto se copia tal como aparece.

CAMPO "seccion"
Indica para cada bloque la ruta de la sección a la que pertenece, usando los
títulos visibles. Ej: "Los principios de la conducción > Funcionamiento del
automóvil > El sistema de combustible".

PÁGINA SIN CONTENIDO
Si la página es una portada, un separador o solo tiene figuras decorativas,
devuelve "bloques" como lista vacía.
"""

# ─────────────────────────────────────────────────────────────────────────────
# 2. Examples: entrada → salida esperada (few-shot)
#
# Ficticios a propósito: con páginas reales del libro, el modelo podría copiar
# ese contenido en páginas donde no corresponde. Enseñan el FORMATO, no datos.
# Como aquí no hay imagen, la entrada visual se describe entre [ ].
# ─────────────────────────────────────────────────────────────────────────────
EXAMPLES = """\
EJEMPLOS

Ejemplo 1 — tabla con marcas visuales
Entrada:
  [Imagen: bajo el título "Conducción con mal tiempo", una tabla con columnas
  "Lluvia" y "Niebla". La fila "Reducir velocidad" tiene un punto azul en ambas
  columnas; la fila "Usar luces altas" no tiene ningún punto.]
Salida:
{"bloques": [
  {"tipo": "titulo", "seccion": "Conducción con mal tiempo",
   "texto": "Conducción con mal tiempo"},
  {"tipo": "tabla", "seccion": "Conducción con mal tiempo",
   "texto": "| Condición | Lluvia | Niebla |\\n|---|---|---|\\n| Reducir velocidad. | ✓ | ✓ |\\n| Usar luces altas. | | |"}
]}

Ejemplo 2 — ilustración con etiquetas (no se describe)
Entrada:
  [Imagen: dibujo de un panel de instrumentos que marca 10:45 y 18 °C, con dos
  etiquetas: "Velocímetro: indica la velocidad en km/h" y "Odómetro: indica
  los kilómetros recorridos". Debajo dice "Figura 3. Panel de instrumentos".]
Salida:
{"bloques": [
  {"tipo": "definicion", "seccion": "El automóvil > Panel de instrumentos",
   "texto": "Velocímetro: indica la velocidad en km/h"},
  {"tipo": "definicion", "seccion": "El automóvil > Panel de instrumentos",
   "texto": "Odómetro: indica los kilómetros recorridos"},
  {"tipo": "pie_figura", "seccion": "El automóvil > Panel de instrumentos",
   "texto": "Figura 3. Panel de instrumentos"}
]}
(La hora 10:45 y la temperatura 18 °C forman parte del dibujo: no se transcriben.)

Ejemplo 3 — página sin contenido
Entrada:
  [Imagen: fotografía de una carretera a página completa, sin texto.]
Salida:
{"bloques": []}
"""

# Partes fijas (1 + 2) → mensaje `system`
SYSTEM_PROMPT = f"{TASK_DESCRIPTION}\n{EXAMPLES}"


# ─────────────────────────────────────────────────────────────────────────────
# 3. The task: la página concreta a extraer
# ─────────────────────────────────────────────────────────────────────────────
def build_task(native_text: str) -> str:
    """Texto de la tarea concreta para UNA página (parte `text` del mensaje user).

    La imagen de la página se adjunta junto a este texto en vision.py.
    """
    return (
        "Extrae los bloques de la página de la imagen adjunta.\n\n"
        f'Texto extraído del PDF (referencia de ortografía):\n"""\n{native_text.strip()}\n"""'
    )

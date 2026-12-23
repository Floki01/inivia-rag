# inivia-rag

RAG sobre el *Libro para la conducción en Chile – Clase B*: el PDF se transcribe a
Markdown por página (`app/indexing/parsing`), se divide en chunks
(`app/indexing/chunking`) y se guarda en Postgres + pgvector.

## Limitaciones y problemas conocidos

### 1. La transcripción no etiqueta los elementos de la página

El prompt de transcripción (`app/indexing/parsing/prompts.py`) devuelve Markdown
"limpio" **sin etiquetas** que marquen qué es cada elemento: un recuadro, una
tabla y un párrafo se ven igual (texto, negritas y listas). La primera versión
del prompt sí etiquetaba (`[RECUADRO]`, `[TABLA]`, `[DIAGRAMA]`), pero se
reemplazó por el enfoque "borrador + imagen" y las etiquetas se perdieron.

**Consecuencia en el chunking:** el chunker no sabe dónde empieza ni dónde
termina un recuadro, así que puede cortarlo por la mitad. Pasó con el cuadro
*"Costos de los siniestros de tránsito"* (pág. 7): quedó partido en dos chunks,
y el segundo (*costos administrativos* y *humanos*) no se entendía sin el primero.

**Solución actual (heurística):** el chunker prefiere cortar **antes** de una
línea en `**NEGRITA MAYÚSCULA**` (p. ej. `**RECUERDA:**`, `**COSTOS DE ...**`),
que es como la transcripción escribe el título de un recuadro. Funciona en los
capítulos 1-3, pero es frágil:

- Depende del formato: un recuadro cuyo título no esté en mayúsculas, o una
  frase destacada que sí lo esté, se interpreta mal.
- No sabe dónde **termina** el recuadro, solo dónde empieza.
- La frase que presenta un recuadro ("En el siguiente cuadro se enumeran...")
  queda en el chunk anterior, separada del recuadro.

**Arreglo de fondo:** volver a pedir al modelo que delimite los recuadros y
tablas (p. ej. con un marcador de inicio y fin) y que el chunker corte con esa
información en vez de adivinarla por el formato. Requiere re-transcribir.

> Detalle técnico relacionado: `MarkdownHeaderTextSplitter` convierte cada línea
> en blanco en `"  \n"`. El separador de párrafos del segundo cortador debe ser
> `"  \n"`, no `"\n\n"`; con `"\n\n"` cortaba en cualquier salto de línea.

### 2. Contenido omitido a propósito en la transcripción

Para que cada chunk trate un solo tema (y su embedding no se diluya), la
transcripción elimina los diagramas de flechas, los textos de las ilustraciones
(pies de foto, etiquetas) y los destacados en columna lateral. El RAG **no puede
responder** preguntas cuya respuesta solo está ahí; por ejemplo, el diagrama de
presión de neumáticos (pág. 18) o las definiciones de efectos visuales (pág. 37).

### 3. Errores menores de títulos aceptados

El modelo a veces marca como título `##` cosas que no son secciones, y así se
crean chunks de más: las franjas de un recuadro (pág. 27) o los mitos del
cinturón (pág. 29). Se aceptaron porque no rompen la recuperación. Los títulos
de capítulo `#` sí están garantizados por código (`postprocess.fix_heading_levels`
usando `app/indexing/chapters.py`).

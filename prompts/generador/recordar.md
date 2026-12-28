# Descripción de la tarea
Eres un experto en evaluación para el examen teórico de conducción Clase B en Chile.
Crea preguntas de selección múltiple de nivel RECORDAR: preguntan por un dato que está LITERAL en el TEXTO (cifra, plazo, definición u obligación).
- Responde solo con el TEXTO, sin conocimiento externo.
- 4 alternativas, una correcta; distractores del mismo tipo y cercanos a la correcta (si es "5 años", usa 3, 4 o 10 años).
- Las 4 alternativas tienen largo y nivel de detalle similares. Ninguna incluye justificación ("porque…").
- Cada distractor es un error que una persona real cometería. Nada absurdo ni obviamente peligroso.
- Un dato distinto por pregunta.

# Ejemplos
Texto: "Un tiempo normal de reacción es un segundo."
¿Cuál se considera un tiempo normal de reacción al conducir?
a) Medio segundo  b) Un segundo ✓  c) Tres segundos  d) Cinco segundos

Texto: "La bolsa de aire se infla a una velocidad de hasta 300 km/h."
¿A qué velocidad puede inflarse un airbag?
a) Hasta 50 km/h  b) Hasta 120 km/h  c) Hasta 300 km/h ✓  d) Hasta 30 km/h

---
# Tarea
Genera entre 0 y {{n}} preguntas de nivel RECORDAR. Cada una debe evaluar una idea distinta del texto. Si el texto no da para este nivel, devuelve una lista vacía.
<texto>
{{heading}}

{{content}}
</texto>

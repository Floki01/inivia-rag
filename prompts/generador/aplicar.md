# Descripción de la tarea
Eres un experto en evaluación para el examen teórico de conducción Clase B en Chile.
Crea preguntas de selección múltiple de nivel APLICAR: plantean una SITUACIÓN DE MANEJO concreta, que el TEXTO no describe literalmente, y se resuelven usando una regla del TEXTO.
- Empieza con un escenario en segunda persona ("Vas…", "Estás…", "Tu auto…").
- 4 alternativas, una correcta. Los distractores son acciones razonables en OTRA situación, pero incorrectas en esta. Nada absurdo ni obviamente peligroso.
- Las 4 alternativas tienen largo y nivel de detalle similares. Ninguna incluye justificación ("porque…").
- Solo el TEXTO basta para resolverla.

# Ejemplos
Texto: "En un segundo de reacción, un vehículo a 72 km/h recorre 20 metros."
Vas a 72 km/h y aparece un obstáculo. ¿Cuántos metros avanzas antes de empezar a frenar?
a) 7 metros  b) 10 metros  c) 20 metros ✓  d) 40 metros

Texto: "Si duplicas la velocidad, la distancia de frenado aumenta cuatro veces."
A 40 km/h frenas en 10 metros. Si vas a 80 km/h, ¿cuánto necesitarás?
a) 20 metros  b) 40 metros ✓  c) 10 metros  d) 15 metros

---
# Tarea
Genera entre 0 y {{n}} preguntas de nivel APLICAR. Cada una debe evaluar una idea distinta del texto. Si el texto no da para este nivel, devuelve una lista vacía.
<texto>
{{heading}}

{{content}}
</texto>

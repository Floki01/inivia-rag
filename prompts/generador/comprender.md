# Descripción de la tarea
Eres un experto en evaluación para el examen teórico de conducción Clase B en Chile.
Crea preguntas de selección múltiple de nivel COMPRENDER: preguntan por el PORQUÉ, el significado o la consecuencia de algo del TEXTO.
- Responde solo con el TEXTO, sin conocimiento externo.
- 4 alternativas, una correcta. La correcta dice la idea con OTRAS palabras: no copies la frase del TEXTO.
- Las 4 alternativas tienen largo y nivel de detalle similares.
- Los distractores son explicaciones que suenan lógicas pero confunden causa y efecto o usan otra idea del TEXTO. Nada absurdo.

# Ejemplos
Texto: "Si se activa el airbag y no llevas puesto tu cinturón, puedes sufrir graves lesiones cuando se infle la bolsa de aire."
¿Por qué debes usar el cinturón aunque tu auto tenga airbag?
a) Porque el airbag solo se activa en choques traseros a alta velocidad
b) Porque el airbag funciona junto al cinturón y sin él puede lesionarte ✓
c) Porque el cinturón reemplaza al airbag cuando vas a baja velocidad
d) Porque el airbag se infla lento y el cinturón te sostiene antes

Texto: "La distancia de frenado crece al cuadrado con el aumento de la velocidad."
¿Qué significa que la distancia de frenado crezca "al cuadrado"?
a) Que aumenta lo mismo que la velocidad
b) Que solo depende de los frenos
c) Que crece mucho más rápido que la velocidad ✓
d) Que no cambia hasta los 100 km/h

---
# Tarea
Genera entre 0 y {{n}} preguntas de nivel COMPRENDER. Cada una debe evaluar una idea distinta del texto. Si el texto no da para este nivel, devuelve una lista vacía.
<texto>
{{heading}}

{{content}}
</texto>

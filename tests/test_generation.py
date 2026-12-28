"""Tests de la lógica pura del generador (sin base de datos ni OpenAI).

    uv run python -m pytest
"""

import random

from app.generation.dedup import Vecina, es_duplicada, texto_para_embedding
from app.generation.generator import Pregunta, PreguntaLLM, cargar_prompt, es_valida, mezclar, rellenar


def llm(alts=("A", "B", "C", "D"), correcta=2) -> PreguntaLLM:
    return PreguntaLLM(enunciado="¿?", alternativas=list(alts), correcta=correcta, explicacion="")


def pregunta(correcta=1) -> Pregunta:
    return Pregunta(1, "aplicar", "¿Qué haces?", ["a", "b", "c", "d"], correcta, "", "m", "v")


def vecina(score: float) -> Vecina:
    return Vecina(question_id=7, chunk_id=1, bloom="aplicar", enunciado="x", score=score)


def test_mezclar_conserva_la_correcta():
    for seed in range(20):
        m = mezclar(llm(), random.Random(seed))
        assert m.alternativas[m.correcta] == "C"
        assert sorted(m.alternativas) == ["A", "B", "C", "D"]


def test_mezclar_mueve_la_correcta_de_posicion():
    posiciones = {mezclar(llm(), random.Random(s)).correcta for s in range(40)}
    assert posiciones == {0, 1, 2, 3}


def test_es_valida():
    assert es_valida(llm())
    assert not es_valida(llm(alts=("A", "a ", "B", "C")))  # repetidas (sin importar mayúsculas)
    assert not es_valida(llm(alts=("A", "B", "C")))        # faltan alternativas
    assert not es_valida(llm(correcta=4))                  # índice fuera de rango


def test_es_duplicada():
    assert es_duplicada(pregunta(), [], 0.9) is None                       # base vacía
    assert es_duplicada(pregunta(), [vecina(0.95), vecina(0.5)], 0.9).score == 0.95
    assert es_duplicada(pregunta(), [vecina(0.89)], 0.9) is None
    assert es_duplicada(pregunta(), [vecina(0.9)], 0.9) is not None        # el umbral cuenta como repetida


def test_texto_para_embedding_usa_enunciado_y_correcta():
    assert texto_para_embedding(pregunta(correcta=2)) == "¿Qué haces?\nc"


def test_prompts_tienen_las_variables():
    for nivel in ("recordar", "comprender", "aplicar"):
        p = cargar_prompt(nivel)
        assert p.version.startswith(nivel + "-")
        assert "{{" not in rellenar(p.tarea, n=2, heading="h", content="c")

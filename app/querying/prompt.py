"""Prompt de generación: instrucciones + contexto (chunks recuperados) + pregunta.

Cada chunk va etiquetado con sus páginas para que el modelo pueda citarlas;
las páginas citadas se pueden evaluar contra el golden set igual que el retrieval.
"""

from app.querying.vector_search import Hit

# TODO: reglas del asistente (pendiente: fuente de verdad, qué decir si no está, citas, estilo).
SYSTEM_PROMPT = ""


def format_pages(hit: Hit) -> str:
    if hit.page_start == hit.page_end:
        return f"pág. {hit.page_start}"
    return f"págs. {hit.page_start}-{hit.page_end}"


def build_context(hits: list[Hit]) -> str:
    """Un bloque por chunk, en el orden del retriever (el más parecido primero)."""
    return "\n\n".join(
        f"<fuente {format_pages(h)} | {h.heading}>\n{h.content}\n</fuente>" for h in hits
    )


def build_input(question: str, hits: list[Hit]) -> str:
    return f"<contexto>\n{build_context(hits)}\n</contexto>\n\nPregunta: {question}"

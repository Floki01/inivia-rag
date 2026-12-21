from app.core.vector_store import ScoredChunk

SYSTEM_PROMPT = (
    "Eres un asistente que responde usando SOLO el contexto proporcionado. "
    "Si la respuesta no está en el contexto, dilo claramente en lugar de inventar. "
    "Cita la fuente entre corchetes, por ejemplo [archivo.md]."
)


def build_messages(question: str, chunks: list[ScoredChunk]) -> list[dict[str, str]]:
    context = "\n\n".join(f"[{c.chunk.source}]\n{c.chunk.text}" for c in chunks)
    user_content = f"Contexto:\n{context}\n\nPregunta: {question}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

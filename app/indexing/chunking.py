def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Divide un texto en chunks de como máximo `chunk_size` caracteres.

    Chunks consecutivos comparten ~`overlap` caracteres para no perder
    ideas que caen justo en el corte.
    """
    # TODO: rediseñar según el diagrama: recursivo por sección `#`,
    # chunks de máximo 300 tokens, y adjuntar metadatos (fuente, página, sección).
    raise NotImplementedError("split_text todavía no está implementado")

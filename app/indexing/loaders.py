from dataclasses import dataclass
from pathlib import Path

SUPPORTED_EXTENSIONS = {".txt", ".md"}


@dataclass
class Document:
    text: str
    source: str


def load_documents(directory: Path) -> list[Document]:
    if not directory.exists():
        return []

    documents: list[Document] = []
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            text = path.read_text(encoding="utf-8")
            if text.strip():
                documents.append(
                    Document(text=text, source=path.relative_to(directory).as_posix())
                )
    return documents

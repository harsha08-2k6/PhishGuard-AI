"""Document loaders for plain text, Markdown, and PDF files (via PyMuPDF)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict


@dataclass
class Document:
    """Represents a loaded document with source metadata."""

    text: str
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def load_text_file(file_path: str | Path) -> Document:
    """Load a UTF-8 text or markdown file."""
    path = Path(file_path)
    content = path.read_text(encoding="utf-8")
    return Document(text=content, source=path.name, metadata={"path": str(path), "type": path.suffix})


def load_pdf_file(file_path: str | Path) -> Document:
    """Extract text from a PDF file using PyMuPDF (fitz)."""
    path = Path(file_path)
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError(
            "PyMuPDF (pymupdf) is required to load PDF files. Install via requirements-ai.txt."
        ) from exc

    pages_text = []
    with fitz.open(str(path)) as pdf:
        for page_num, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                pages_text.append(f"[Page {page_num}]\n{text}")

    return Document(
        text="\n\n".join(pages_text),
        source=path.name,
        metadata={"path": str(path), "type": ".pdf", "pages": len(pages_text)},
    )


def load_document(file_path: str | Path) -> Document:
    """Load a document based on its file extension."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    if path.suffix.lower() == ".pdf":
        return load_pdf_file(path)
    return load_text_file(path)

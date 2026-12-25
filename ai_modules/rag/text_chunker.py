"""Text chunking utilities with overlap and metadata preservation."""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class TextChunk:
    """A single chunk of text with source and positional metadata."""

    chunk_id: str
    text: str
    source: str
    index: int
    metadata: Dict[str, Any] = field(default_factory=dict)


def chunk_text(
    text: str,
    source: str = "unknown",
    chunk_size: int = 500,
    overlap: int = 50,
) -> List[TextChunk]:
    """Split text into overlapping character-bounded chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size.")

    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks: List[TextChunk] = []
    start = 0
    idx = 0
    length = len(cleaned)

    while start < length:
        end = min(start + chunk_size, length)
        # Try to break cleanly at a sentence or word boundary
        if end < length:
            last_period = cleaned.rfind(". ", start, end)
            last_space = cleaned.rfind(" ", start, end)
            if last_period > start + chunk_size // 2:
                end = last_period + 1
            elif last_space > start + chunk_size // 2:
                end = last_space

        slice_text = cleaned[start:end].strip()
        if slice_text:
            chunks.append(
                TextChunk(
                    chunk_id=f"{source}::chunk_{idx}",
                    text=slice_text,
                    source=source,
                    index=idx,
                    metadata={"char_start": start, "char_end": end},
                )
            )
            idx += 1

        if end >= length:
            break
        start = max(end - overlap, start + 1)

    return chunks

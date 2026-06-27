"""Text chunking strategies for document ingestion."""

import logging

import tiktoken

logger = logging.getLogger(__name__)


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    """Count tokens in text using tiktoken."""
    encoding = tiktoken.encoding_for_model(model)
    return len(encoding.encode(text))


def recursive_chunk(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separators: list[str] | None = None,
) -> list[str]:
    """Split text recursively by separators, respecting token limits.

    Tries each separator in order, splitting on the first one that produces
    chunks within the size limit. Falls back to character-level splitting.
    """
    if separators is None:
        separators = ["\n\n", "\n", ". ", " ", ""]

    if count_tokens(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    # Find the best separator
    separator = separators[-1]
    for sep in separators:
        if sep in text:
            separator = sep
            break

    splits = text.split(separator) if separator else list(text)

    chunks = []
    current_chunk = []
    current_tokens = 0

    for split in splits:
        split_tokens = count_tokens(split)

        if current_tokens + split_tokens > chunk_size and current_chunk:
            chunk_text = separator.join(current_chunk).strip()
            if chunk_text:
                chunks.append(chunk_text)

            # Calculate overlap
            overlap_chunks = []
            overlap_tokens = 0
            for piece in reversed(current_chunk):
                piece_tokens = count_tokens(piece)
                if overlap_tokens + piece_tokens > chunk_overlap:
                    break
                overlap_chunks.insert(0, piece)
                overlap_tokens += piece_tokens

            current_chunk = overlap_chunks
            current_tokens = overlap_tokens

        current_chunk.append(split)
        current_tokens += split_tokens

    # Don't forget the last chunk
    if current_chunk:
        chunk_text = separator.join(current_chunk).strip()
        if chunk_text:
            chunks.append(chunk_text)

    return chunks

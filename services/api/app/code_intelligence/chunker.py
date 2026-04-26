from __future__ import annotations

import hashlib


def chunk_text(
    text: str,
    max_chars: int = 2200,
    overlap: int = 200,
) -> list[str]:
    normalized = text.replace("\r\n", "\n")
    if len(normalized) <= max_chars:
        return [normalized] if normalized.strip() else []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + max_chars, len(normalized))
        boundary = normalized.rfind("\n", start, end)
        if boundary > start + max_chars // 2:
            end = boundary
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def content_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


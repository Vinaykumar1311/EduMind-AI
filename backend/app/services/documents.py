from __future__ import annotations

import io
import json
import re
from collections import Counter

from pypdf import PdfReader

from app.ai import study_assistant
from app.models import Document


def extract_pdf_pages(file_bytes: bytes) -> list[dict]:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages: list[dict] = []
    for index, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        pages.append({"page": index + 1, "text": text})
    return pages


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-zA-Z0-9]+", text.lower()) if len(word) > 3}


def select_relevant_pages(page_texts: list[dict], question: str, max_chars: int = 12000) -> tuple[str, list[int]]:
    if not page_texts:
        return "", []
    query_tokens = _tokens(question)
    ranked: list[tuple[int, int, dict]] = []
    for item in page_texts:
        page_tokens = _tokens(item.get("text", ""))
        score = len(query_tokens & page_tokens) if query_tokens else 0
        ranked.append((score, int(item.get("page", 0)), item))
    ranked.sort(key=lambda row: (-row[0], row[1]))

    parts: list[str] = []
    pages: list[int] = []
    used = 0
    for score, page_number, item in ranked:
        text = item.get("text", "").strip()
        if not text:
            continue
        block = f"[Page {page_number}]\n{text}\n"
        if parts and used + len(block) > max_chars:
            continue
        if not parts and len(block) > max_chars:
            block = block[:max_chars]
        parts.append(block)
        pages.append(page_number)
        used += len(block)
        if used >= max_chars:
            break
    return "\n".join(parts), sorted(pages)


def page_texts_for_document(document: Document) -> list[dict]:
    try:
        data = json.loads(document.page_texts or "[]")
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def summarize_document(document: Document) -> str:
    pages = page_texts_for_document(document)
    combined = "\n".join(f"[Page {item.get('page')}]\n{item.get('text', '')}" for item in pages)
    return study_assistant.summarize_document(combined[:16000], document.filename)


def search_documents(documents: list[Document], question: str) -> tuple[str, list[int]]:
    blocks: list[dict] = []
    for document in documents:
        for item in page_texts_for_document(document):
            blocks.append({"page": item.get("page", 0), "text": item.get("text", ""), "filename": document.filename})
    if not blocks:
        return "", []
    context, pages = select_relevant_pages(blocks, question)
    # Page numbers alone can collide across files, so include file names in the context.
    named_blocks = []
    for document in documents:
        for item in page_texts_for_document(document):
            if int(item.get("page", 0)) in pages:
                named_blocks.append(f"[{document.filename} Page {item.get('page')}]\n{item.get('text', '')}")
    return "\n".join(named_blocks)[:12000], pages


def keyword_counts(page_texts: list[dict], limit: int = 8) -> list[tuple[str, int]]:
    words: Counter[str] = Counter()
    stop = {"this", "that", "with", "from", "have", "will", "your", "they", "what", "when", "where", "which", "there", "their", "about", "into", "also", "used", "using"}
    for item in page_texts:
        for word in re.findall(r"[a-zA-Z]{5,}", item.get("text", "").lower()):
            if word not in stop:
                words[word] += 1
    return words.most_common(limit)

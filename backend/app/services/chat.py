from __future__ import annotations

import json
import logging
from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.ai import study_assistant
from app.database import SessionLocal
from app.models import Conversation, Document, Message
from app.schemas import ChatRequest
from app.services.documents import page_texts_for_document, select_relevant_pages

logger = logging.getLogger(__name__)


def _history_text(messages: list[Message], limit: int = 12) -> str:
    rows = messages[-limit:]
    lines = []
    for message in rows:
        role = "Student" if message.role == "user" else "Assistant"
        lines.append(f"{role}: {message.content}")
    return "\n".join(lines)


def prepare_chat(db: Session, payload: ChatRequest) -> tuple[Conversation, str, str, list[int]]:
    conversation: Conversation | None = None
    if payload.conversation_id is not None:
        conversation = db.get(Conversation, payload.conversation_id)
        if conversation is None:
            raise LookupError("Conversation not found.")
        conversation.personality = payload.personality
        conversation.mode = payload.mode
        conversation.subject = payload.subject
    else:
        title = payload.message.strip().replace("\n", " ")[:70] or "New study session"
        conversation = Conversation(
            title=title,
            personality=payload.personality,
            mode=payload.mode,
            subject=payload.subject,
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    if payload.regenerate:
        # Replace the last assistant answer and keep the previous user question.
        if conversation.messages and conversation.messages[-1].role == "assistant":
            db.delete(conversation.messages[-1])
            db.commit()
            db.refresh(conversation)
        if not any(message.role == "user" for message in conversation.messages):
            db.add(Message(conversation_id=conversation.id, role="user", content=payload.message))
            db.commit()
            db.refresh(conversation)
    else:
        user_message = Message(conversation_id=conversation.id, role="user", content=payload.message)
        db.add(user_message)
        db.commit()
        db.refresh(conversation)

    history = _history_text(conversation.messages[:-1])
    question_for_ai = payload.message
    if history.strip():
        question_for_ai = (
            "Conversation history for context:\n"
            + history
            + "\n\nCurrent student question: "
            + payload.message
        )

    document_context = ""
    pages: list[int] = []
    if payload.document_id is not None:
        document = db.get(Document, payload.document_id)
        if document is None:
            raise LookupError("Document not found.")
        page_texts = page_texts_for_document(document)
        context, pages = select_relevant_pages(page_texts, payload.message)
        if context:
            document_context = f"Document: {document.filename}\n{context}"

    return conversation, question_for_ai, document_context, pages


def generate_answer(db: Session, payload: ChatRequest) -> tuple[Conversation, str, list[int]]:
    conversation, question_for_ai, document_context, pages = prepare_chat(db, payload)
    answer = study_assistant.generate(
        question_for_ai,
        personality=payload.personality,
        mode=payload.mode,
        subject=payload.subject,
        document_context=document_context,
    )
    db.add(Message(conversation_id=conversation.id, role="assistant", content=answer))
    db.commit()
    return conversation, answer, pages


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def stream_chat_events(
    conversation_id: int,
    question_for_ai: str,
    personality: str,
    mode: str,
    subject: str,
    document_context: str,
    pages: list[int],
) -> Iterator[str]:
    yield _sse("meta", {"conversation_id": conversation_id, "document_pages": pages})
    chunks: list[str] = []
    try:
        for chunk in study_assistant.generate_stream(
            question_for_ai,
            personality=personality,
            mode=mode,
            subject=subject,
            document_context=document_context,
        ):
            chunks.append(chunk)
            yield _sse("token", {"token": chunk})
    except study_assistant.AIConfigurationError as exc:
        yield _sse("error", {"message": str(exc)})
        return
    except Exception:
        logger.exception("Study assistant streaming failed")
        yield _sse("error", {"message": "The study assistant is temporarily unavailable. Please try again."})
        return

    answer = "".join(chunks).strip()
    if not answer:
        yield _sse("error", {"message": "The model returned an empty response. Please try again."})
        return

    db = SessionLocal()
    try:
        db.add(Message(conversation_id=conversation_id, role="assistant", content=answer))
        db.commit()
    except Exception:
        logger.exception("Failed to save assistant message")
    finally:
        db.close()

    yield _sse("done", {"conversation_id": conversation_id, "answer": answer, "document_pages": pages})

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.ai import study_assistant
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.services.chat import generate_answer, prepare_chat, stream_chat_events

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    try:
        conversation, answer, pages = generate_answer(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except study_assistant.AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Study assistant request failed")
        raise HTTPException(status_code=502, detail="The study assistant could not complete the request.") from exc
    return ChatResponse(
        conversation_id=conversation.id,
        answer=answer,
        personality=conversation.personality,
        mode=conversation.mode,
        document_pages=pages,
    )


@router.post("/chat/stream")
def chat_stream(payload: ChatRequest, db: Session = Depends(get_db)):
    try:
        conversation, question_for_ai, document_context, pages = prepare_chat(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    generator = stream_chat_events(
        conversation_id=conversation.id,
        question_for_ai=question_for_ai,
        personality=payload.personality,
        mode=payload.mode,
        subject=payload.subject,
        document_context=document_context,
        pages=pages,
    )
    return StreamingResponse(generator, media_type="text/event-stream")

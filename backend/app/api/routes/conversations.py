from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation, Message, Note
from app.schemas import ConversationCreate, ConversationOut, MessageOut, NoteCreate, NoteOut
from app.services.chat import prepare_chat

router = APIRouter(tags=["conversations"])


def conversation_out(conversation: Conversation) -> ConversationOut:
    return ConversationOut(
        id=conversation.id,
        title=conversation.title,
        personality=conversation.personality,
        mode=conversation.mode,
        subject=conversation.subject,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=len(conversation.messages),
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db)):
    rows = db.query(Conversation).order_by(Conversation.updated_at.desc()).all()
    return [conversation_out(row) for row in rows]


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, db: Session = Depends(get_db)):
    conversation = Conversation(
        title=payload.title or "New study session",
        personality=payload.personality,
        mode=payload.mode,
        subject=payload.subject,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation_out(conversation)


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "conversation": conversation_out(conversation),
        "messages": [MessageOut.model_validate(message).model_dump() for message in conversation.messages],
    }


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conversation)
    db.commit()


@router.post("/conversations/{conversation_id}/bookmark", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def bookmark_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    last_assistant = next((message for message in reversed(conversation.messages) if message.role == "assistant"), None)
    if last_assistant is None:
        raise HTTPException(status_code=400, detail="This conversation has no assistant response to save.")
    note = Note(
        title=conversation.title[:220],
        content=last_assistant.content,
        subject=conversation.subject,
        kind="bookmark",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note

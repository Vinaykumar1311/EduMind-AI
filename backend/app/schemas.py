from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    title: str | None = None
    personality: str = "Friendly"
    mode: str = "Explain a Concept"
    subject: str = ""


class ConversationOut(BaseModel):
    id: int
    title: str
    personality: str
    mode: str
    subject: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class MessageOut(OrmModel):
    id: int
    role: str
    content: str
    created_at: datetime


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    message: str = Field(min_length=1, max_length=12000)
    personality: str = "Friendly"
    mode: str = "Explain a Concept"
    subject: str = ""
    document_id: int | None = None
    regenerate: bool = False


class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    personality: str
    mode: str
    document_pages: list[int] = []


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class SubjectOut(OrmModel):
    id: int
    name: str
    created_at: datetime


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    content: str = Field(min_length=1, max_length=50000)
    subject: str = ""
    kind: str = "note"


class NoteOut(OrmModel):
    id: int
    title: str
    content: str
    subject: str
    kind: str
    created_at: datetime


class DocumentOut(OrmModel):
    id: int
    filename: str
    pages: int
    summary: str
    uploaded_at: datetime


class DocumentDetail(DocumentOut):
    pages_text: list[dict]


class DashboardOut(BaseModel):
    total_questions: int
    subjects_studied: int
    saved_notes: int
    documents: int
    recent_conversations: list[ConversationOut]
    recent_notes: list[NoteOut]
    subjects: list[SubjectOut]

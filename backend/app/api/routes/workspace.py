from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation, Document, Message, Note, Subject
from app.schemas import DashboardOut, NoteCreate, NoteOut, SubjectCreate, SubjectOut

router = APIRouter(tags=["workspace"])


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(db: Session = Depends(get_db)):
    return db.query(Subject).order_by(Subject.name).all()


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db)):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Subject name cannot be empty.")
    existing = db.query(Subject).filter(func.lower(Subject.name) == name.lower()).first()
    if existing is not None:
        return existing
    subject = Subject(name=name)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: int, db: Session = Depends(get_db)):
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    db.delete(subject)
    db.commit()


@router.get("/notes", response_model=list[NoteOut])
def list_notes(db: Session = Depends(get_db)):
    return db.query(Note).order_by(Note.created_at.desc()).all()


@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)):
    note = Note(
        title=payload.title.strip(),
        content=payload.content.strip(),
        subject=payload.subject.strip(),
        kind=payload.kind if payload.kind in {"note", "bookmark"} else "note",
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)):
    note = db.get(Note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    db.delete(note)
    db.commit()


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db)):
    total_questions = db.query(func.count(Message.id)).filter(Message.role == "user").scalar() or 0
    subjects = db.query(Subject).order_by(Subject.name).all()
    saved_notes = db.query(func.count(Note.id)).scalar() or 0
    documents = db.query(func.count(Document.id)).scalar() or 0
    recent_conversations = db.query(Conversation).order_by(Conversation.updated_at.desc()).limit(6).all()
    recent_notes = db.query(Note).order_by(Note.created_at.desc()).limit(5).all()
    from app.api.routes.conversations import conversation_out

    return DashboardOut(
        total_questions=total_questions,
        subjects_studied=len(subjects),
        saved_notes=saved_notes,
        documents=documents,
        recent_conversations=[conversation_out(item) for item in recent_conversations],
        recent_notes=[NoteOut.model_validate(item) for item in recent_notes],
        subjects=[SubjectOut.model_validate(item) for item in subjects],
    )

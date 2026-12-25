from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai import study_assistant
from app.config import get_settings
from app.database import get_db
from app.models import Document
from app.schemas import DocumentDetail, DocumentOut
from app.services.documents import extract_pdf_pages, page_texts_for_document, summarize_document

logger = logging.getLogger(__name__)

router = APIRouter(tags=["documents"])


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    rows = db.query(Document).order_by(Document.uploaded_at.desc()).all()
    return rows


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    settings = get_settings()
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf") or (file.content_type or "") not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    limit = settings.max_upload_mb * 1024 * 1024
    if file.size is not None and file.size > limit:
        raise HTTPException(status_code=413, detail=f"PDF is larger than the {settings.max_upload_mb} MB limit.")
    # Read at most one byte past the limit so a large upload cannot exhaust memory.
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status_code=413, detail=f"PDF is larger than the {settings.max_upload_mb} MB limit.")
    try:
        pages = extract_pdf_pages(data)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read this PDF file.") from exc
    if not pages:
        raise HTTPException(status_code=400, detail="The PDF has no pages.")
    document = Document(
        filename=filename[:255],
        pages=len(pages),
        page_texts=json.dumps(pages),
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentDetail(
        id=document.id,
        filename=document.filename,
        pages=document.pages,
        summary=document.summary,
        uploaded_at=document.uploaded_at,
        pages_text=page_texts_for_document(document),
    )


@router.post("/documents/{document_id}/summarize", response_model=DocumentOut)
def summarize(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        document.summary = summarize_document(document)
    except study_assistant.AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Document summarization failed for document %s", document_id)
        raise HTTPException(status_code=502, detail="The document could not be summarized.") from exc
    db.commit()
    db.refresh(document)
    return document


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    db.delete(document)
    db.commit()

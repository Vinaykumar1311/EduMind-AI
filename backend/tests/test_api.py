from __future__ import annotations

import io
import json

from pypdf import PdfWriter

from app.ai.study_assistant import AIConfigurationError
from app.database import SessionLocal
from app.models import Document


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ai_configured"] is False


def test_chat_persists_conversation_and_messages(client, fake_ai):
    response = client.post(
        "/api/chat",
        json={
            "message": "Explain photosynthesis",
            "personality": "Friendly",
            "mode": "Explain a Concept",
            "subject": "Biology",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "Photosynthesis" in body["answer"]
    conversation_id = body["conversation_id"]

    detail = client.get(f"/api/conversations/{conversation_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["conversation"]["subject"] == "Biology"
    assert [message["role"] for message in payload["messages"]] == ["user", "assistant"]


def test_streaming_chat_sends_tokens_and_saves_answer(client, fake_ai):
    response = client.post(
        "/api/chat/stream",
        json={"message": "What is ATP?", "personality": "Academic", "mode": "Step-by-Step Learning"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    text = response.text
    assert "event: token" in text
    assert "event: done" in text
    assert "chemical energy" in text

    conversations = client.get("/api/conversations").json()
    assert len(conversations) == 1
    detail = client.get(f"/api/conversations/{conversations[0]['id']}").json()
    assert detail["messages"][-1]["role"] == "assistant"
    assert "chemical energy" in detail["messages"][-1]["content"]


def test_chat_without_api_key_returns_503(client, monkeypatch):
    def missing_key(*args, **kwargs):
        raise AIConfigurationError("GEMINI_API_KEY is not configured on the server.")

    monkeypatch.setattr("app.services.chat.study_assistant.generate", missing_key)
    response = client.post("/api/chat", json={"message": "Hello"})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_bookmark_conversation(client, fake_ai):
    created = client.post("/api/chat", json={"message": "Teach me fractions"}).json()
    response = client.post(f"/api/conversations/{created['conversation_id']}/bookmark")
    assert response.status_code == 201
    note = response.json()
    assert note["kind"] == "bookmark"
    assert "Photosynthesis" in note["content"]


def test_notes_and_subjects(client):
    subject = client.post("/api/subjects", json={"name": "Physics"})
    assert subject.status_code == 201
    assert subject.json()["name"] == "Physics"
    duplicate = client.post("/api/subjects", json={"name": "physics"})
    assert duplicate.status_code == 201
    assert duplicate.json()["id"] == subject.json()["id"]

    note = client.post(
        "/api/notes",
        json={"title": "Newton laws", "content": "F = ma", "subject": "Physics"},
    )
    assert note.status_code == 201
    listed = client.get("/api/notes").json()
    assert len(listed) == 1
    assert client.delete(f"/api/notes/{listed[0]['id']}").status_code == 204


def test_document_upload_summary_and_question_context(client, fake_ai):
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    upload = client.post(
        "/api/documents",
        files={"file": ("notes.pdf", buffer.read(), "application/pdf")},
    )
    assert upload.status_code == 201
    document = upload.json()
    assert document["pages"] == 1

    summary = client.post(f"/api/documents/{document['id']}/summarize")
    assert summary.status_code == 200
    assert "summary" in summary.json()["summary"].lower()

    # The blank test page has no text. Add page text so the page-reference path is covered.
    db = SessionLocal()
    try:
        stored = db.get(Document, document["id"])
        stored.page_texts = json.dumps([{"page": 1, "text": "Photosynthesis converts light energy into chemical energy."}])
        db.commit()
    finally:
        db.close()

    chat = client.post(
        "/api/chat",
        json={"message": "What does the document say about photosynthesis?", "document_id": document["id"]},
    )
    assert chat.status_code == 200
    assert chat.json()["document_pages"] == [1]


def test_document_upload_rejects_non_pdf(client):
    response = client.post(
        "/api/documents",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert response.status_code == 400


def test_dashboard_counts(client, fake_ai):
    client.post("/api/chat", json={"message": "One question", "subject": "Math"})
    client.post("/api/notes", json={"title": "Formula", "content": "a^2 + b^2 = c^2"})
    client.post("/api/subjects", json={"name": "Math"})
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["total_questions"] == 1
    assert body["saved_notes"] == 1
    assert body["subjects_studied"] == 1
    assert len(body["recent_conversations"]) == 1

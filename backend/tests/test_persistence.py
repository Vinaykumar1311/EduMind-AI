from __future__ import annotations

from sqlalchemy import create_engine, text

from app import database


def test_sqlite_file_persists_notes_and_subjects(client):
    created = client.post("/api/notes", json={"title": "Persisted note", "content": "Survives reconnect", "subject": "Math"})
    assert created.status_code == 201
    assert client.post("/api/subjects", json={"name": "Math"}).status_code == 201

    database.engine.dispose()
    fresh_engine = create_engine(database.engine.url, future=True)
    try:
        with fresh_engine.connect() as connection:
            notes = connection.execute(text("SELECT COUNT(*) FROM notes WHERE title = 'Persisted note'")).scalar_one()
            subjects = connection.execute(text("SELECT COUNT(*) FROM subjects WHERE name = 'Math'")).scalar_one()
    finally:
        fresh_engine.dispose()
    assert notes == 1
    assert subjects == 1


def test_cors_allows_local_origin_and_rejects_unknown(client):
    allowed = client.get("/api/health", headers={"Origin": "http://127.0.0.1:5173"})
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    blocked = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert blocked.headers.get("access-control-allow-origin") is None

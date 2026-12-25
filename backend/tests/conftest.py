from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="edumind-test-"))
os.environ["EDUMIND_DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["GEMINI_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_ai(monkeypatch):
    def fake_stream(*args, **kwargs):
        yield "Photosynthesis "
        yield "turn light into chemical energy."

    def fake_generate(*args, **kwargs):
        return "Photosynthesis turns light into chemical energy."

    def fake_summary(*args, **kwargs):
        return "Overview: A concise document summary."

    monkeypatch.setattr("app.services.chat.study_assistant.generate_stream", fake_stream)
    monkeypatch.setattr("app.services.chat.study_assistant.generate", fake_generate)
    monkeypatch.setattr("app.api.routes.documents.summarize_document", fake_summary)
    return True

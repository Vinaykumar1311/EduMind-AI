from __future__ import annotations

import pytest

from app.ai import study_assistant
from app.services.retry import backoff_delay, call_with_retry, is_transient_error


class TransientError(RuntimeError):
    status_code = 503


class AuthError(RuntimeError):
    status_code = 401


class FakeChunk:
    def __init__(self, text: str) -> None:
        self.text = text


def test_is_transient_error_classification():
    assert is_transient_error(TransientError("503 UNAVAILABLE"))
    assert not is_transient_error(AuthError("API_KEY_INVALID"))
    assert not is_transient_error(ValueError("bad request"))


def test_call_with_retry_retries_transient_error_then_succeeds():
    attempts = {"count": 0}
    delays: list[float] = []

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise TransientError("503 UNAVAILABLE")
        return "ok"

    result = call_with_retry(flaky, max_attempts=3, sleep=delays.append)
    assert result == "ok"
    assert attempts["count"] == 3
    assert len(delays) == 2
    assert all(0 <= delay <= 4.0 for delay in delays)


def test_call_with_retry_does_not_retry_permanent_error():
    attempts = {"count": 0}
    delays: list[float] = []

    def invalid_key():
        attempts["count"] += 1
        raise AuthError("401 API_KEY_INVALID")

    with pytest.raises(AuthError):
        call_with_retry(invalid_key, max_attempts=3, sleep=delays.append)
    assert attempts["count"] == 1
    assert delays == []


def test_call_with_retry_is_bounded_and_has_jitter():
    delays = [backoff_delay(attempt) for attempt in range(10)]
    assert all(0.0 <= delay <= 4.0 for delay in delays)
    # The last attempts hit the cap; jitter still varies inside [cap/2, cap].
    assert max(delays) <= 4.0
    assert len(set(delays)) > 1


def test_generate_stream_retries_before_first_token(monkeypatch):
    calls = {"count": 0}

    class FakeModels:
        def generate_content_stream(self, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise TransientError("503 UNAVAILABLE")
            return iter([FakeChunk("Hello "), FakeChunk("world")])

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(study_assistant, "_client", lambda: FakeClient())
    monkeypatch.setattr(study_assistant, "backoff_delay", lambda attempt: 0.0)

    chunks = list(study_assistant.generate_stream("Hi"))
    assert chunks == ["Hello ", "world"]
    assert calls["count"] == 2


def test_generate_stream_does_not_retry_after_tokens_sent(monkeypatch):
    calls = {"count": 0}

    class FakeModels:
        def generate_content_stream(self, **kwargs):
            calls["count"] += 1

            def broken():
                yield FakeChunk("Partial ")
                raise TransientError("503 UNAVAILABLE")

            return broken()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(study_assistant, "_client", lambda: FakeClient())
    monkeypatch.setattr(study_assistant, "backoff_delay", lambda attempt: 0.0)

    received: list[str] = []
    with pytest.raises(TransientError):
        for chunk in study_assistant.generate_stream("Hi"):
            received.append(chunk)
    assert received == ["Partial "]
    assert calls["count"] == 1

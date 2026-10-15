import pytest

from backend.utils import retry


class _ApiError(Exception):
    def __init__(self, code):
        self.code = code


def _flaky(failures, code):
    calls = []

    def fn():
        calls.append(1)
        if len(calls) <= failures:
            raise _ApiError(code)
        return "ok"

    return fn, calls


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(retry.time, "sleep", lambda s: None)


def test_retries_transient_then_succeeds():
    fn, calls = _flaky(2, 503)
    assert retry.call_with_retry(fn) == "ok" and len(calls) == 3


def test_gives_up_after_attempts():
    fn, calls = _flaky(5, 503)
    with pytest.raises(_ApiError):
        retry.call_with_retry(fn)
    assert len(calls) == 3


def test_fallback_moves_to_next_model():
    tried = []

    def fn(model):
        tried.append(model)
        if model != "good":
            raise _ApiError(503 if model == "busy" else 404)
        return model

    assert retry.call_with_fallback(fn, ["busy", "gone", "good"]) == "good"
    assert tried == ["busy", "busy", "gone", "good"]  # busy retried once, retired not retried


def test_fallback_raises_last_error_when_all_fail():
    def fn(model):
        raise _ApiError(503)

    with pytest.raises(_ApiError):
        retry.call_with_fallback(fn, ["a", "b"])


def test_fallback_does_not_mask_real_errors():
    tried = []

    def fn(model):
        tried.append(model)
        raise _ApiError(400)

    with pytest.raises(_ApiError):
        retry.call_with_fallback(fn, ["a", "b"])
    assert tried == ["a"]


def test_model_chain_dedupes_primary(monkeypatch):
    from backend.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "gemini_model", "m1")
    monkeypatch.setattr(s, "gemini_fallback_models", "m2, m1 ,m3")
    assert s.gemini_models == ["m1", "m2", "m3"]


def test_non_transient_not_retried():
    fn, calls = _flaky(1, 404)
    with pytest.raises(_ApiError):
        retry.call_with_retry(fn)
    assert len(calls) == 1

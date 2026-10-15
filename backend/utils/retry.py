import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")
_TRANSIENT = {429, 500, 502, 503, 504}
_MODEL_GONE = {404}  # retired / unavailable model: worth trying the next one


def call_with_retry(fn: Callable[[], T], attempts: int = 3, base_delay: float = 2.0) -> T:
    """Retry transient API failures (rate limit / overload) with exponential backoff."""
    for attempt in range(attempts):
        try:
            return fn()
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code not in _TRANSIENT or attempt == attempts - 1:
                raise
            time.sleep(base_delay * 2**attempt)
    raise AssertionError("unreachable")  # pragma: no cover


def call_with_fallback(fn: Callable[[str], T], models: list[str]) -> T:
    """Try each model in order; move on when one stays overloaded or has been retired."""
    last: Exception | None = None
    for model in models:
        try:
            return call_with_retry(lambda m=model: fn(m), attempts=2, base_delay=1.5)
        except Exception as exc:
            if getattr(exc, "code", None) not in _TRANSIENT | _MODEL_GONE:
                raise
            last = exc
    assert last is not None
    raise last

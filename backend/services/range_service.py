"""Non-diagnostic comparison of an observed value with the report's own reference range."""

WITHIN = "Within Reference Range"
ABOVE = "Above Reference Range"
BELOW = "Below Reference Range"
UNKNOWN = "Unable to Determine"

ALL_STATUSES = (WITHIN, ABOVE, BELOW, UNKNOWN)


def analyze_range(observed: float, ref_min: float | None, ref_max: float | None) -> str:
    """Tag a value against the bounds printed in the report. Never invents a range."""
    if ref_min is None and ref_max is None:
        return UNKNOWN
    if ref_min is not None and observed < ref_min:
        return BELOW
    if ref_max is not None and observed > ref_max:
        return ABOVE
    return WITHIN


def _fmt(n: float) -> str:
    return f"{n:g}"


def range_text(ref_min: float | None, ref_max: float | None) -> str:
    if ref_min is not None and ref_max is not None:
        return f"{_fmt(ref_min)}-{_fmt(ref_max)}"
    if ref_max is not None:
        return f"< {_fmt(ref_max)}"
    if ref_min is not None:
        return f"> {_fmt(ref_min)}"
    return ""

"""Deterministic, non-diagnostic summaries: one report, and a client's whole history.

No LLM is involved, so these can never hallucinate. They only count statuses the range analyzer
already assigned and compare stored values across dates.
"""

from collections import defaultdict
from collections.abc import Iterable

from backend.database.models import Report, TestResult
from backend.database.schemas import OverviewOut, TestChange
from backend.services import range_service as rs
from backend.utils import i18n_summary as T

_STATUS_KEY = {rs.WITHIN: "within", rs.ABOVE: "above", rs.BELOW: "below", rs.UNKNOWN: "unknown"}
_MAX_FLAGGED = 8


def report_summary(results: Iterable[TestResult], lang: str) -> str:
    rows = list(results)
    if not rows:
        return ""
    counts = {"within": 0, "above": 0, "below": 0, "unknown": 0}
    for r in rows:
        counts[_STATUS_KEY.get(r.status, "unknown")] += 1

    phrases = T.COUNT_PHRASE[lang]
    parts = [phrases[k].format(n=n) for k, n in counts.items() if n]
    head = T.REPORT_HEAD[lang].format(total=len(rows)) + " " + ", ".join(parts) + "."

    flagged = [r for r in rows if r.status in (rs.ABOVE, rs.BELOW)]
    if flagged:
        words = T.DIRECTION[lang]
        items = ", ".join(
            f"{r.test_name} ({words[_STATUS_KEY[r.status]]})" for r in flagged[:_MAX_FLAGGED]
        )
        if len(flagged) > _MAX_FLAGGED:
            items += ", …"
        return head + " " + T.FLAGGED[lang].format(items=items)
    if counts["within"]:
        return head + " " + T.ALL_WITHIN[lang]
    return head


def _direction(latest: float, previous: float | None) -> str:
    if previous is None:
        return "new"
    if latest > previous:
        return "up"
    if latest < previous:
        return "down"
    return "same"


def history_overview(reports: list[Report], lang: str) -> OverviewOut:
    """Summarise a client's saved reports. Only confirmed reports feed the comparison."""
    ordered = sorted(reports, key=lambda r: (r.report_date, r.report_id))
    confirmed = [r for r in ordered if r.verified and r.results]
    if not confirmed:
        return OverviewOut(
            report_count=len(reports), confirmed_count=0, first_date=None, last_date=None,
            summary=T.NO_REPORTS[lang], tests=[],
        )  # fmt: skip

    series: dict[str, list[tuple[Report, TestResult]]] = defaultdict(list)
    for rep in confirmed:
        for res in rep.results:
            series[res.test_name.strip().casefold()].append((rep, res))

    tests: list[TestChange] = []
    for points in series.values():
        (_, latest), prev = points[-1], (points[-2][1] if len(points) > 1 else None)
        latest_report = points[-1][0]
        tests.append(
            TestChange(
                test_name=latest.test_name, unit=latest.unit, readings=len(points),
                latest_date=latest_report.report_date, latest_value=latest.observed_value,
                latest_status=latest.status,
                previous_value=prev.observed_value if prev else None,
                change=_direction(latest.observed_value, prev.observed_value if prev else None),
            )
        )  # fmt: skip
    tests.sort(key=lambda c: (-c.readings, c.test_name.casefold()))

    last = confirmed[-1]
    out = sum(1 for r in last.results if r.status in (rs.ABOVE, rs.BELOW))
    compared = [c for c in tests if c.change != "new"]
    lines = [
        T.OVERVIEW_HEAD[lang].format(
            n=len(reports), v=len(confirmed), first=confirmed[0].report_date,
            last=last.report_date,
        ),
        T.OVERVIEW_LATEST[lang].format(date=last.report_date, out=out, total=len(last.results)),
    ]  # fmt: skip
    if compared:
        lines.append(
            T.OVERVIEW_CHANGE[lang].format(
                up=sum(c.change == "up" for c in compared),
                down=sum(c.change == "down" for c in compared),
                same=sum(c.change == "same" for c in compared),
            )
        )
    return OverviewOut(
        report_count=len(reports), confirmed_count=len(confirmed),
        first_date=confirmed[0].report_date, last_date=last.report_date,
        summary=" ".join(lines), tests=tests,
    )  # fmt: skip

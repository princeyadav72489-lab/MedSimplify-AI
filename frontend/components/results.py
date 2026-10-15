import html

import pandas as pd
import streamlit as st
from i18n import STATUS_KEY, t

STATUS_ORDER = ("within", "above", "below", "unknown")


def _range_text(r: dict) -> str:
    lo, hi = r.get("ref_min"), r.get("ref_max")
    if lo is not None and hi is not None:
        return f"{lo:g} – {hi:g}"
    if hi is not None:
        return f"< {hi:g}"
    if lo is not None:
        return f"> {lo:g}"
    return "—"


def summary_cards(results: list[dict], lang: str) -> None:
    counts = dict.fromkeys(STATUS_ORDER, 0)
    for r in results:
        counts[STATUS_KEY[r["status"]]] += 1
    cards = "".join(
        f'<div class="stat {k}" style="animation-delay:{i * 60}ms">'
        f'<div class="n">{counts[k]}</div><div class="l">{html.escape(t(lang, k))}</div></div>'
        for i, k in enumerate(STATUS_ORDER)
    )
    st.markdown(f'<div class="stats">{cards}</div>', unsafe_allow_html=True)


def results_table(results: list[dict], lang: str) -> None:
    head = "".join(
        f"<th>{html.escape(t(lang, k))}</th>"
        for k in ("col_test", "col_value", "col_unit", "col_range", "col_status")
    )
    rows = []
    for r in results:
        key = STATUS_KEY[r["status"]]
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['test_name'])}</td>"
            f"<td class='val'>{r['observed_value']:g}</td>"
            f"<td class='unit'>{html.escape(r.get('unit') or '—')}</td>"
            f"<td class='rng'>{html.escape(_range_text(r))}</td>"
            f"<td><span class='badge {key}'>{html.escape(t(lang, key))}</span></td>"
            "</tr>"
        )
    st.markdown(
        f'<div class="card tablewrap"><table class="lab"><thead><tr>{head}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def editor(report_id: int, results: list[dict], lang: str) -> list[dict] | None:
    """Editable grid; returns the corrected rows when the user presses save, else None."""
    df = pd.DataFrame(
        [
            {
                "test_name": r["test_name"],
                "observed_value": r["observed_value"],
                "unit": r.get("unit") or "",
                "ref_min": r.get("ref_min"),
                "ref_max": r.get("ref_max"),
            }
            for r in results
        ],
        columns=["test_name", "observed_value", "unit", "ref_min", "ref_max"],
    )
    edited = st.data_editor(
        df,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        key=f"editor_{report_id}",
        column_config={
            "test_name": st.column_config.TextColumn(t(lang, "col_test"), required=True),
            "observed_value": st.column_config.NumberColumn(t(lang, "col_value"), required=True),
            "unit": st.column_config.TextColumn(t(lang, "col_unit")),
            "ref_min": st.column_config.NumberColumn("min"),
            "ref_max": st.column_config.NumberColumn("max"),
        },
    )
    if not st.button(t(lang, "save"), key=f"save_{report_id}"):
        return None

    out = []
    for row in edited.to_dict("records"):
        name = str(row["test_name"] or "").strip()
        if not name or pd.isna(row["observed_value"]):
            continue
        out.append(
            {
                "test_name": name,
                "observed_value": float(row["observed_value"]),
                "unit": (row["unit"] or "").strip() or None,
                "ref_min": None if pd.isna(row["ref_min"]) else float(row["ref_min"]),
                "ref_max": None if pd.isna(row["ref_max"]) else float(row["ref_max"]),
            }
        )
    return out


def export_text(analysis: dict, lang: str) -> str:
    lines = [f"MedSimplify AI — {analysis['report_date']}", ""]
    for r in analysis["results"]:
        lines.append(
            f"{r['test_name']}: {r['observed_value']:g} {r.get('unit') or ''} "
            f"[{_range_text(r)}] — {t(lang, STATUS_KEY[r['status']])}"
        )
    lines += ["", analysis["summary_explanation"], "", t(lang, "disclaimer")]
    return "\n".join(lines)

"""MedSimplify AI — Streamlit UI.  Run: uv run streamlit run frontend/app.py"""

import html
from datetime import date

import api
import streamlit as st
from components import results as view
from components import styles
from components.trends import build_trend_chart
from i18n import LANGUAGES, t

st.set_page_config(page_title="MedSimplify AI", page_icon="🩺", layout="wide")
styles.inject()

S = st.session_state
S.setdefault("lang", "en")
S.setdefault("user", None)
S.setdefault("analysis", None)  # last AnalyzeOut dict
S.setdefault("chat", {})  # report_id -> [(role, text)]
S.setdefault("flash", None)


def lang() -> str:
    return S.lang


def run_analysis(report_id: int) -> None:
    S.analysis = api.analyze(report_id, lang())


def hero() -> None:
    steps = "".join(
        f'<div class="step"><b>{i}</b>{html.escape(t(lang(), k))}</div>'
        for i, k in enumerate(("step1", "step2", "step3"), 1)
    )
    st.markdown(
        f"""<div class="hero">
          <div class="brand"><span class="mark">M</span>MedSimplify AI</div>
          <h1>{html.escape(t(lang(), "tagline"))}</h1>
          <p>{html.escape(t(lang(), "sub"))}</p>
          <div class="steps">{steps}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def sidebar() -> None:
    with st.sidebar:
        S.lang = st.radio(
            t(lang(), "language"), list(LANGUAGES), format_func=LANGUAGES.get,
            index=list(LANGUAGES).index(lang()), horizontal=True,
        )  # fmt: skip
        if S.user is None:
            return
        st.markdown(f"**{t(lang(), 'hello')}** {html.escape(S.user['full_name'])}")
        if st.button(t(lang(), "switch_user")):
            S.user, S.analysis = None, None
            st.rerun()

        hist = api.history(S.user["user_id"])
        if hist:
            st.divider()
            labels = {h["report_id"]: f"{h['date']} · {h['file_name']}" for h in hist}
            current = S.analysis["report_id"] if S.analysis else None
            pick = st.selectbox(
                t(lang(), "history_pick"), [None, *labels], format_func=lambda i: labels.get(i, t(lang(), "none")),
                index=([None, *labels].index(current) if current in labels else 0),
            )  # fmt: skip
            if pick is not None and pick != current:
                run_analysis(pick)
                st.rerun()


def login() -> None:
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid, st.form("profile"):
        st.markdown(f"### {t(lang(), 'profile')}")
        name = st.text_input(t(lang(), "name"))
        email = st.text_input(t(lang(), "email"))
        if st.form_submit_button(t(lang(), "start"), type="primary"):
            try:
                S.user = api.create_user(name, email)
                st.rerun()
            except api.ApiError as exc:
                st.error(str(exc))


def report_tab() -> None:
    a = S.analysis
    if a is None:
        st.markdown(
            f"<div class='card'><h3>{html.escape(t(lang(), 'upload_title'))}</h3></div>",
            unsafe_allow_html=True,
        )
        mode = st.radio(
            t(lang(), "mode_label"),
            ["printed", "handwritten"],
            format_func=lambda m: t(lang(), f"mode_{m}"),
            horizontal=True,
        )
        handwritten = mode == "handwritten"
        consent = True
        if handwritten:
            st.markdown(
                f"<div class='note'>{html.escape(t(lang(), 'handwritten_warn'))}</div>",
                unsafe_allow_html=True,
            )
            consent = st.checkbox(t(lang(), "consent"))
        file = st.file_uploader(
            t(lang(), "upload_hint"),
            type=["pdf", "jpg", "jpeg", "png", "webp"],
            label_visibility="visible",
        )
        known_date = st.date_input(t(lang(), "report_date"), value=None, max_value=date.today())
        if file and st.button(t(lang(), "analyze"), type="primary", disabled=not consent):
            with st.spinner(t(lang(), "analyzing")):
                up = api.upload_report(
                    S.user["user_id"],
                    file.name,
                    file.getvalue(),
                    file.type or "application/octet-stream",
                    known_date,
                    handwritten=handwritten,
                    consent=consent,
                )
                run_analysis(up["report_id"])
            st.rerun()
        return

    if S.flash:
        st.success(S.flash)
        S.flash = None

    results = a["results"]
    needs_verify = a.get("notice") == "needs_verification"
    if a.get("notice") == "no_values_detected":
        st.warning(
            t(lang(), "no_values_handwritten" if a["source"] == "handwritten" else "no_values")
        )
    elif needs_verify:
        hw = a["source"] == "handwritten"
        st.warning(t(lang(), "unverified_banner" if hw else "unverified_ocr_banner"))
        view.results_table(results, lang())
        if st.button(
            t(lang(), "confirm" if hw else "confirm_report"),
            type="primary",
            key=f"confirm_{a['report_id']}",
        ):
            try:
                api.update_results(
                    a["report_id"],
                    [
                        {
                            k: r[k]
                            for k in ("test_name", "observed_value", "unit", "ref_min", "ref_max")
                        }
                        for r in results
                    ],
                    date.fromisoformat(a["report_date"]),
                )
                run_analysis(a["report_id"])
                S.flash = t(lang(), "saved")
                st.rerun()
            except api.ApiError as exc:
                st.error(str(exc))
    else:
        left, right = st.columns([5, 2], vertical_alignment="bottom")
        left.markdown(f"#### {len(results)} {t(lang(), 'tests_found')} · {a['report_date']}")
        right.download_button(
            t(lang(), "export"),
            view.export_text(a, lang()),
            f"medsimplify-{a['report_date']}.txt",
            width="stretch",
        )
        if a.get("short_summary"):
            st.markdown(
                f"<div class='card glance'><h3>{html.escape(t(lang(), 'short_summary_title'))}</h3>"
                f"<p>{html.escape(a['short_summary'])}</p></div>",
                unsafe_allow_html=True,
            )
        view.summary_cards(results, lang())
        view.results_table(results, lang())

        note = ""
        if a["explanation_source"] == "fallback":
            note = f"<div class='note'>{html.escape(t(lang(), 'fallback_note'))}</div>"
        st.markdown(
            f"<div class='card' style='margin-top:1.1rem'><h3>{html.escape(t(lang(), 'explanation'))}</h3>"
            f"{note}<div class='explain'>{html.escape(a['summary_explanation'])}</div></div>",
            unsafe_allow_html=True,
        )

    with st.expander(
        t(lang(), "verify"), expanded=needs_verify or a.get("notice") == "no_values_detected"
    ):
        st.caption(t(lang(), "verify_hint"))
        new_date = st.date_input(
            t(lang(), "report_date"), value=date.fromisoformat(a["report_date"]),
            max_value=date.today(), key=f"date_{a['report_id']}",
        )  # fmt: skip
        corrected = view.editor(a["report_id"], results, lang())
        if corrected is not None:
            try:
                api.update_results(a["report_id"], corrected, new_date)
                run_analysis(a["report_id"])
                S.flash = t(lang(), "saved")
                st.rerun()
            except api.ApiError as exc:
                st.error(str(exc))

    if st.button("＋", help="New report", key="new"):
        S.analysis = None
        st.rerun()


def history_chat() -> None:
    """Chatbot over all of the user's confirmed reports; turns are stored in the backend."""
    uid = S.user["user_id"]
    st.caption(t(lang(), "chat_all_hint"))
    if st.button(t(lang(), "chat_clear"), key="chat_clear"):
        api.clear_chat(uid)
        st.rerun()
    for m in api.chat_history(uid):
        with st.chat_message(m["role"]):
            st.write(m["text"])
    if question := st.chat_input(t(lang(), "chat_all_placeholder"), key="chat_all_input"):
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"), st.spinner(t(lang(), "thinking")):
            try:
                st.write(api.chat(uid, question, lang())["answer"])
            except api.ApiError as exc:
                st.write(f"⚠️ {exc}")


def ask_tab() -> None:
    a = S.analysis
    st.markdown(f"#### {t(lang(), 'ask_title')}")
    scope = st.radio(
        "scope",
        ["all", "one"],
        format_func=lambda s: t(lang(), f"chat_scope_{s}"),
        horizontal=True,
        label_visibility="collapsed",
    )
    if scope == "all":
        history_chat()
        return
    st.caption(t(lang(), "ask_hint"))
    if a is None or not a["results"]:
        st.info(t(lang(), "ask_first"))
        return
    if not a.get("verified", True):
        st.info(t(lang(), "ask_verify_first"))
        return
    history = S.chat.setdefault(a["report_id"], [])
    for role, text in history:
        with st.chat_message(role):
            st.write(text)
    if question := st.chat_input(t(lang(), "ask_placeholder")):
        history.append(("user", question))
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"), st.spinner(t(lang(), "thinking")):
            try:
                answer = api.ask(a["report_id"], question, lang())["answer"]
            except api.ApiError as exc:
                answer = f"⚠️ {exc}"
            st.write(answer)
        history.append(("assistant", answer))


def history_tab() -> None:
    st.markdown(f"#### {t(lang(), 'history_title')}")
    ov = api.overview(S.user["user_id"], lang())
    if not ov["tests"]:
        st.info(t(lang(), "history_empty"))
        return
    st.markdown(
        f"<div class='card glance'><h3>{html.escape(t(lang(), 'short_summary_title'))}</h3>"
        f"<p>{html.escape(ov['summary'])}</p></div>",
        unsafe_allow_html=True,
    )
    st.markdown(f"##### {t(lang(), 'history_tests_title')}")
    st.dataframe(
        [
            {
                t(lang(), "col_test"): c["test_name"],
                t(lang(), "col_latest"): f"{c['latest_value']:g} {c['unit'] or ''}".strip(),
                t(lang(), "col_previous"): "—" if c["previous_value"] is None
                else f"{c['previous_value']:g}",
                t(lang(), "col_change"): t(lang(), f"chg_{c['change']}"),
                t(lang(), "col_date"): c["latest_date"],
            }
            for c in ov["tests"]
        ],
        hide_index=True, width="stretch",
    )  # fmt: skip


def trends_tab() -> None:
    st.markdown(f"#### {t(lang(), 'trend_title')}")
    tests = api.tracked_tests(S.user["user_id"])
    if not tests:
        st.info(t(lang(), "trend_empty"))
        return
    pick = st.selectbox(t(lang(), "trend_pick"), tests)
    series = api.comparison(S.user["user_id"], pick)["series"]
    st.plotly_chart(build_trend_chart(series, pick, lang()), width="stretch")
    st.dataframe(
        [{t(lang(), "col_date"): p["date"], t(lang(), "col_value"): p["value"],
          t(lang(), "col_unit"): p["unit"] or "—"} for p in series],
        hide_index=True, width="stretch",
    )  # fmt: skip


def main() -> None:
    try:
        sidebar()
        hero()
        if S.user is None:
            login()
        else:
            if S.analysis and S.analysis["language"] != lang():
                run_analysis(S.analysis["report_id"])  # explanation is cached per language
            tab_r, tab_a, tab_h, tab_t = st.tabs(
                [
                    t(lang(), "tab_report"),
                    t(lang(), "tab_chat"),
                    t(lang(), "tab_history"),
                    t(lang(), "tab_trends"),
                ]
            )
            with tab_r:
                report_tab()
            with tab_a:
                ask_tab()
            with tab_h:
                history_tab()
            with tab_t:
                trends_tab()
    except api.BackendDown:
        st.error(t(lang(), "backend_down"))
    except api.ApiError as exc:
        st.error(str(exc))
    st.markdown(
        f"<div class='disclaimer'>{html.escape(t(lang(), 'disclaimer'))}</div>",
        unsafe_allow_html=True,
    )


main()

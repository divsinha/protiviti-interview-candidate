"""
shared/report_renderer.py — Renders the editorial assessment report.
Used by both the recruiter app (to view reports) and potentially PDF export.
"""

import html as html_mod
import streamlit as st
from shared.config import (
    NAVY, ORANGE, GRAY_200, GRAY_400, GRAY_600, GRAY_800, WHITE,
    GREEN, GREEN_LIGHT, YELLOW, YELLOW_LIGHT, RED, RED_LIGHT, BLUE, BLUE_LIGHT
)


def render_report(scorecard: dict, interview_id: str, duration_str: str,
                  interview_date: str = None):
    """Render the full editorial assessment report in Streamlit."""
    sc = scorecard
    rec = sc.get("recommendation", "N/A")
    is_selected = rec == "Selected"
    level_short = sc.get("role_level", "").split(" - ")[0] if " - " in sc.get("role_level", "") else sc.get("role_level", "")

    # ── Top Bar ──
    from datetime import datetime
    date_str = interview_date or datetime.now().strftime("%b %d, %Y")
    st.markdown(f"""
    <div class="top-bar">
        <div class="top-bar-left">
            <div class="top-bar-logo">P</div>
            <div><div class="top-bar-brand">Protiviti</div>
                <div class="top-bar-sub">Interview Screening Agent</div></div>
        </div>
        <div class="top-bar-right">
            <div>INTERVIEW ID<strong>{interview_id}</strong></div>
            <div>DATE<strong>{date_str}</strong></div>
            <div>DURATION<strong>{duration_str}</strong></div>
        </div>
    </div>""", unsafe_allow_html=True)

    # ── Hero ──
    verdict_word = f'<em>{"Selected" if is_selected else "Not Selected"}</em>'
    st.markdown(f"""
    <div class="hero">
        <div class="hero-label">INTERVIEW COMPLETE · ASSESSMENT REPORT</div>
        <div class="hero-title">A {verdict_word} verdict<br/>for an {level_short} {sc.get('technology', '')} candidate.</div>
        <div class="hero-meta">
            <div class="hero-meta-item"><div class="meta-label">CANDIDATE</div><div class="meta-value">{sc.get('candidate', 'N/A')}</div></div>
            <div class="hero-meta-item"><div class="meta-label">TECHNOLOGY</div><div class="meta-value">{sc.get('technology', 'N/A')}</div></div>
            <div class="hero-meta-item"><div class="meta-label">LEVEL</div><div class="meta-value">{sc.get('role_level', 'N/A')}</div></div>
        </div>
    </div>""", unsafe_allow_html=True)

    # ── Verdict Card ──
    dot_cls = "verdict-dot-selected" if is_selected else "verdict-dot-notselected"
    st.markdown(f"""
    <div class="verdict-card">
        <div class="verdict-label"><span class="verdict-dot {dot_cls}"></span> VERDICT · {"GO" if is_selected else "NO-GO"}</div>
        <div class="verdict-title">{rec}</div>
        <div class="verdict-reason">{sc.get('verdict_summary', '')}</div>
    </div>""", unsafe_allow_html=True)

    # ── Metrics ──
    score = sc.get("overall_score", 0)
    q_asked = sc.get("questions_asked", 0)
    s_score = sc.get("scenario_score")
    s_band = sc.get("scenario_band", "")
    st.markdown(f"""
    <div class="metric-strip">
        <div class="metric-box"><div class="m-label">OVERALL SCORE</div>
            <div class="m-value">{score}<span style="font-size:0.9rem; color:{GRAY_400};"> / 4.0</span></div></div>
        <div class="metric-box"><div class="m-label">QUESTIONS ASKED</div>
            <div class="m-value">{q_asked}<span style="font-size:0.9rem; color:{GRAY_400};"> / 10</span></div></div>
        <div class="metric-box"><div class="m-label">SCENARIO SCORE</div>
            <div class="m-value">{s_score if s_score is not None else 'N/A'}<span style="font-size:0.9rem; color:{GRAY_400};">{"/ 14" if s_score is not None else ""}</span></div>
            <div class="m-sub">{s_band}</div></div>
    </div>""", unsafe_allow_html=True)

    # ── 01: Assessment Dimensions ──
    dims = sc.get("dimension_scores", {})
    if dims:
        st.markdown(f"""
        <div class="sec-header">
            <div><span class="sec-num">01 / 04</span><span class="sec-title">Assessment dimensions</span></div>
            <div class="sec-desc">Scored against the {level_short} rubric; weighted into overall.</div>
        </div>""", unsafe_allow_html=True)

        for idx, (area, data) in enumerate(dims.items(), 1):
            label = area.replace("_", " ").title()
            s = data.get("score", 0)
            notes = html_mod.escape(str(data.get("notes", "")))
            prompted = data.get("prompted", None)
            pct = int((s / 2) * 100)
            bar_color = GREEN if s >= 1.5 else (ORANGE if s >= 1 else "#DC2626")
            badge_cls = "badge-prompted" if prompted else "badge-unprompted"
            badge_txt = "PROMPTED" if prompted else "UNPROMPTED"
            st.markdown(f"""
            <div class="dim-row">
                <div class="dim-num">D{idx:02d}</div>
                <div class="dim-name">{label}</div>
                <div class="dim-notes">{notes}</div>
                <div class="dim-bar-wrap">
                    <div class="dim-bar-bg"><div class="dim-bar-fill" style="width:{pct}%; background:{bar_color};"></div></div>
                    <div class="dim-score">{s}<span style="font-size:0.7rem; color:{GRAY_400};"> /2</span></div>
                </div>
                <div class="dim-badge {badge_cls}">{badge_txt}</div>
            </div>""", unsafe_allow_html=True)

    # ── 02: Signal & Gap ──
    strengths = sc.get("strengths", [])
    gaps = sc.get("gaps", [])
    st.markdown(f"""
    <div class="sec-header">
        <div><span class="sec-num">02 / 04</span><span class="sec-title">Signal & gap</span></div>
        <div class="sec-desc">What the agent observed across the interview.</div>
    </div>""", unsafe_allow_html=True)

    col_s, col_g = st.columns(2)
    with col_s:
        _render_signal_card("Strengths", strengths, "S", GREEN_LIGHT, GREEN, "signals")
    with col_g:
        _render_signal_card("Gaps", gaps, "G", YELLOW_LIGHT, YELLOW, "to probe")

    # ── Next Steps ──
    next_topics = sc.get("next_round_topics", [])
    if next_topics:
        ns_items = "".join([
            f'<div class="ns-item"><div class="ns-num">{i:02d}</div><div class="ns-text">{html_mod.escape(t)}</div></div>'
            for i, t in enumerate(next_topics, 1)
        ])
        st.markdown(f"""
        <div class="next-steps-card">
            <h4>Next Steps · Topics for L2 Round</h4>
            {ns_items}
        </div>""", unsafe_allow_html=True)

    # ── 03: Question Log ──
    st.markdown(f"""
    <div class="sec-header">
        <div><span class="sec-num">03 / 04</span><span class="sec-title">Question log</span></div>
        <div class="sec-desc">Question-by-question scoring with specificity flags.</div>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class="qlog-header">
        <div class="qlog-q">Q</div><div class="qlog-question">QUESTION</div>
        <div class="qlog-level">LEVEL</div><div class="qlog-score">SCORE</div>
        <div class="qlog-signal">SIGNAL</div>
    </div>""", unsafe_allow_html=True)

    spec_map = {
        "unprompted_specific": ("STRONG", "tag-strong"),
        "prompted_specific": ("ADEQUATE", "tag-adequate"),
        "vague_after_probing": ("VAGUE AFTER PROBING", "tag-vague"),
        "incorrect": ("INCORRECT", "tag-vague")
    }
    for i, q in enumerate(sc.get("question_log", []), 1):
        spec = q.get("specificity", "")
        spec_label, spec_cls = spec_map.get(spec, ("—", ""))
        answer_summary = html_mod.escape(str(q.get("answer_summary", "")))
        spec_display = spec.replace("_", " ").title() if spec else ""
        st.markdown(f"""
        <div class="qlog-row">
            <div class="qlog-q">Q{i:02d}</div>
            <div class="qlog-question">
                <div class="qlog-question-text">{html_mod.escape(q.get('q', ''))}</div>
                <div style="font-size:0.8rem; color:{GRAY_600}; margin-top:0.3rem; line-height:1.45;
                    padding-left:0.5rem; border-left:2px solid {GRAY_200};">{answer_summary}</div>
                <div class="qlog-question-spec">Specificity · {spec_display}</div>
            </div>
            <div class="qlog-level">{q.get('level', '')}</div>
            <div class="qlog-score">{q.get('score', '?')}<span style="font-size:0.7rem; color:{GRAY_400};"> /4</span></div>
            <div class="qlog-signal"><span class="signal-tag {spec_cls}">{spec_label}</span></div>
        </div>""", unsafe_allow_html=True)

    # ── 04: Raw Data ──
    st.markdown(f"""
    <div class="sec-header">
        <div><span class="sec-num">04 / 04</span><span class="sec-title">Raw data</span></div>
    </div>""", unsafe_allow_html=True)
    with st.expander("Scorecard JSON"):
        st.json(sc)


def _render_signal_card(title: str, items: list, prefix: str,
                        badge_bg: str, badge_color: str, badge_suffix: str):
    """Render a strengths or gaps card."""
    count = len(items)
    items_html = ""
    for i, item in enumerate(items, 1):
        if isinstance(item, dict):
            t = html_mod.escape(str(item.get("title", "")))
            d = html_mod.escape(str(item.get("detail", "")))
        else:
            t = html_mod.escape(str(item))
            d = ""
        items_html += f'<div class="signal-item"><div class="signal-item-num">{prefix}{i:02d}</div><div class="signal-item-title">{t}</div><div class="signal-item-desc">{d}</div></div>'

    st.markdown(f"""
    <div class="signal-card">
        <div class="signal-header"><h4>{title}</h4>
            <span class="signal-count" style="background:{badge_bg}; color:{badge_color};">{count} {badge_suffix}</span></div>
        {items_html}
    </div>""", unsafe_allow_html=True)

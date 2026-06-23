"""
Candidate Interview App — Protiviti Interview Screening Agent
=============================================================
This app is used by CANDIDATES to take voice interviews.
Candidates never see the assessment report — only the recruiter does.

Run:
    $env:OPENAI_API_KEY="sk-..."
    streamlit run candidate_app/app.py
"""

import sys, os
# Add repo root to path so 'shared' package is importable
# Works both locally (streamlit run candidate_app/app.py) and on cloud (app.py at root)
_this_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.dirname(_this_dir) if os.path.basename(_this_dir) != "" else _this_dir
# If shared/ is a sibling of this file (cloud layout), use this_dir as root
if os.path.isdir(os.path.join(_this_dir, "shared")):
    sys.path.insert(0, _this_dir)
else:
    sys.path.insert(0, _repo_root)

import streamlit as st
from streamlit_mic_recorder import mic_recorder, speech_to_text
from datetime import datetime
import json

from shared.config import *
from shared.styles import get_base_css
from shared.interview_engine import (
    build_system_prompt, get_interviewer_response, transcribe_audio,
    text_to_speech, parse_scorecard, is_wrapup_response,
    force_scorecard_generation, load_question_bank
)
from shared import db
from shared.email_service import send_thank_you

# ── Init DB ──
db.init_db()

# ── Page Config ──
st.set_page_config(
    page_title="Protiviti Interview",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Inject CSS ──
st.markdown(get_base_css(), unsafe_allow_html=True)
st.markdown(f"""
<style>
/* Candidate-specific styles */
.live-header {{
    background: {NAVY}; color: white; padding: 1.25rem 1.5rem;
    border-radius: 12px; margin-bottom: 1rem;
    display: flex; justify-content: space-between; align-items: center;
}}
.live-header-left h2 {{
    font-family: 'Playfair Display', serif; font-size: 1.3rem;
    font-weight: 400; margin: 0;
}}
.live-header-left .live-sub {{ font-size: 0.8rem; opacity: 0.6; margin-top: 0.15rem; }}
.live-header-right {{
    display: flex; align-items: center; gap: 0.5rem;
    font-family: 'JetBrains Mono', monospace; font-size: 0.75rem;
    background: rgba(255,255,255,0.1); padding: 0.35rem 0.75rem; border-radius: 8px;
}}
.live-blink {{
    width: 8px; height: 8px; border-radius: 50%; background: {RED};
    animation: blink 1s infinite;
}}
@keyframes blink {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
.current-question {{
    background: {WHITE}; border: 1px solid {GRAY_200}; border-radius: 12px;
    padding: 1.25rem 1.5rem; margin: 1rem 0;
}}
.current-question .cq-label {{
    font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.1em;
    color: {GRAY_400}; font-weight: 700; margin-bottom: 0.5rem;
}}
.current-question .cq-text {{
    font-size: 1rem; color: {NAVY}; font-weight: 500; line-height: 1.55;
}}
.last-answer {{
    background: {GREEN_LIGHT}; border-radius: 10px;
    padding: 0.75rem 1rem; margin: 0.5rem 0; font-size: 0.85rem; color: {GREEN};
}}
.last-answer strong {{ color: {NAVY}; }}
.voice-prompt {{
    text-align: center; padding: 1.5rem; background: {WHITE};
    border: 2px dashed {ORANGE}; border-radius: 14px; margin: 1rem 0;
}}
.voice-prompt .v-icon {{ font-size: 2rem; margin-bottom: 0.5rem; }}
.voice-prompt p {{ color: {GRAY_600}; font-size: 0.88rem; margin: 0; }}
.voice-prompt strong {{ color: {NAVY}; }}
.transcript-preview {{
    background: {BLUE_LIGHT}; border-left: 4px solid {BLUE};
    border-radius: 0 10px 10px 0; padding: 0.75rem 1rem;
    margin: 0.5rem 0; color: {NAVY}; font-size: 0.9rem;
}}
.landing-header {{
    padding: 3rem 0 2rem 0; text-align: center;
}}
.landing-header h1 {{
    font-family: 'Playfair Display', serif; font-size: 2.5rem;
    font-weight: 400; color: {NAVY}; margin-bottom: 0.5rem;
}}
.landing-header h1 em {{ color: {ORANGE}; }}
.landing-header p {{ color: {GRAY_400}; font-size: 0.95rem; }}
.progress-container {{ display: flex; gap: 0.4rem; padding: 0.5rem 0; }}
.progress-dot {{ width: 24px; height: 5px; border-radius: 3px; background: rgba(255,255,255,0.15); }}
.progress-dot.filled {{ background: {ORANGE}; }}
.progress-dot.current {{ background: {ORANGE}; box-shadow: 0 0 6px rgba(243,112,33,0.5); }}
.live-badge {{
    display: inline-flex; align-items: center; gap: 0.3rem;
    background: rgba(5,150,105,0.15); color: {GREEN};
    padding: 0.2rem 0.6rem; border-radius: 20px;
    font-size: 0.7rem; font-weight: 700;
}}
</style>
""", unsafe_allow_html=True)


# ── Read session param from URL ──
def get_session_id_from_url():
    params = st.query_params
    return params.get("session", None)


# ── Session State ──
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.transcript = []
    st.session_state.started = False
    st.session_state.turn_count = 0
    st.session_state.latest_audio = None
    st.session_state.processing = False
    st.session_state.last_stt_id = None
    st.session_state.interview_id = None
    st.session_state.interview_start_time = None
    st.session_state.interview_complete = False
    st.session_state.interview_ended = False  # candidate clicked End Interview


# ── Try to load session from URL ──
session_id = get_session_id_from_url()
session_data = None
if session_id:
    session_data = db.get_interview(session_id)


# ═══════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════
with st.sidebar:
    st.markdown(f"""
    <div style="padding:0.75rem 0 0.25rem 0;">
        <div style="font-size:1.15rem; font-weight:800;">🏢 Protiviti</div>
        <div style="font-size:0.7rem; opacity:0.5;">Interview Screening Agent</div>
    </div>""", unsafe_allow_html=True)
    st.divider()

    if st.session_state.interview_ended:
        pass  # Nothing in sidebar after ending
    elif session_data and not st.session_state.started:
        # Pre-filled from recruiter's scheduled session
        st.markdown(f"**Candidate:** {session_data['candidate_name']}")
        st.markdown(f"**Technology:** {session_data['technology']}")
        st.markdown(f"**Level:** {session_data['role_level']}")
        st.markdown(f"<div style='font-size:0.7rem; opacity:0.5; font-family:JetBrains Mono;'>{session_id}</div>", unsafe_allow_html=True)
        st.divider()

        if st.button("▶  Start Interview", use_container_width=True):
            candidate = session_data["candidate_name"]
            technology = session_data["technology"]
            role_level = session_data["role_level"]

            db.start_interview(session_id)
            st.session_state.interview_id = session_id
            st.session_state.interview_start_time = datetime.now()

            prompt = build_system_prompt(technology, candidate, role_level)
            st.session_state.messages = [{"role": "system", "content": prompt}]
            opening = get_interviewer_response(st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": opening})
            st.session_state.transcript.append({"role": "interviewer", "text": opening})
            st.session_state.latest_audio = text_to_speech(opening)
            st.session_state.started = True
            st.session_state.turn_count = 1
            # Store for later use
            st.session_state.candidate = candidate
            st.session_state.technology = technology
            st.session_state.role_level = role_level
            st.rerun()

    elif not session_data and not st.session_state.started:
        # Manual mode (no session link) — for demo purposes
        candidate = st.text_input("Candidate Name", placeholder="e.g. Anika Rao")
        candidate_email = st.text_input("Email", placeholder="e.g. anika@email.com")
        technology = st.selectbox("Technology",
            ["UiPath", "Python", "SQL", "Azure", "Power Platform",
             "JavaScript", "Java", ".NET", "AWS", "Kubernetes"])
        role_level = st.selectbox("Role Level",
            ["L1 - Junior (0-2 yrs)", "L2 - Mid (2-5 yrs)", "L3 - Senior (5+ yrs)"])

        bank = load_question_bank(technology)
        if bank:
            st.markdown(f'<div style="font-size:0.72rem; color:{GREEN};">✓ Question bank loaded</div>', unsafe_allow_html=True)
        st.divider()

        if st.button("▶  Start Interview", use_container_width=True, disabled=(not candidate)):
            import random
            iid = f"PRO-{datetime.now().year}-{random.randint(10000,99999)}"
            db.create_interview(iid, candidate, candidate_email or "", technology, role_level, "self")
            db.start_interview(iid)

            st.session_state.interview_id = iid
            st.session_state.interview_start_time = datetime.now()
            st.session_state.candidate = candidate
            st.session_state.technology = technology
            st.session_state.role_level = role_level

            prompt = build_system_prompt(technology, candidate, role_level)
            st.session_state.messages = [{"role": "system", "content": prompt}]
            opening = get_interviewer_response(st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": opening})
            st.session_state.transcript.append({"role": "interviewer", "text": opening})
            st.session_state.latest_audio = text_to_speech(opening)
            st.session_state.started = True
            st.session_state.turn_count = 1
            st.rerun()

    elif st.session_state.started:
        st.markdown(f'<div class="live-badge"><span class="live-blink" style="width:7px;height:7px;border-radius:50%;background:{RED};animation:blink 1s infinite;"></span> LIVE</div>', unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:0.82rem; margin:0.5rem 0;'><strong>{st.session_state.candidate}</strong><br/>{st.session_state.technology} · {st.session_state.role_level}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:0.7rem; opacity:0.5; font-family:JetBrains Mono;'>{st.session_state.interview_id}</div>", unsafe_allow_html=True)
        st.divider()

        dots = '<div class="progress-container">'
        for i in range(1, 11):
            cls = "filled" if i < st.session_state.turn_count else ("current" if i == st.session_state.turn_count else "")
            dots += f'<div class="progress-dot {cls}"></div>'
        dots += '</div>'
        st.markdown(dots, unsafe_allow_html=True)
        st.caption(f"Exchange {st.session_state.turn_count} of 10")

        if st.session_state.interview_start_time:
            mins = int((datetime.now() - st.session_state.interview_start_time).total_seconds() // 60)
            st.caption(f"⏱ {mins}m elapsed")

        st.divider()

        if st.session_state.interview_complete:
            st.markdown(f'<div style="background:rgba(243,112,33,0.15); padding:0.75rem; border-radius:8px; font-size:0.82rem; text-align:center;">✅ Interview complete!</div>', unsafe_allow_html=True)

        if st.button("■  End Interview", use_container_width=True):
            st.session_state.interview_ended = True
            st.session_state.started = False
            st.rerun()


# ═══════════════════════════════════════
#  MAIN AREA
# ═══════════════════════════════════════

# ── Thank You Screen (after ending) ──
if st.session_state.interview_ended:
    st.markdown(f"""
    <div style="text-align:center; padding:4rem 2rem;">
        <div style="font-size:3rem; margin-bottom:1rem;">✅</div>
        <h1 style="font-family:'Playfair Display', serif; font-size:2rem; color:{NAVY}; font-weight:400;">
            Thank you for completing your interview
        </h1>
        <p style="color:{GRAY_400}; font-size:1rem; margin:1rem 0;">
            Your Interview ID: <strong style="font-family:'JetBrains Mono'; color:{NAVY};">{st.session_state.get('interview_id', 'N/A')}</strong>
        </p>
        <p style="color:{GRAY_600}; font-size:0.9rem; max-width:500px; margin:0 auto; line-height:1.6;">
            Our recruitment team will review your assessment and get back to you shortly.
            You may now close this window.
        </p>
    </div>
    """, unsafe_allow_html=True)

# ── Landing Screen ──
elif not st.session_state.started:
    if session_data:
        st.markdown(f"""
        <div style="text-align:center; padding:3rem 2rem;">
            <h1 style="font-family:'Playfair Display', serif; font-size:2rem; color:{NAVY}; font-weight:400;">
                Welcome, {session_data['candidate_name']}
            </h1>
            <p style="color:{GRAY_400}; font-size:1rem;">
                You have a <strong>{session_data['technology']}</strong> technical interview scheduled.<br/>
                Click <strong>Start Interview</strong> in the sidebar when you're ready.
            </p>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="landing-header">
            <h1>Protiviti Interview<br/><em>Screening Agent</em></h1>
            <p>Configure your interview in the sidebar and click Start.</p>
        </div>""", unsafe_allow_html=True)

# ── Interview In Progress ──
elif st.session_state.started:
    iid = st.session_state.get("interview_id", "")
    candidate = st.session_state.get("candidate", "")
    technology = st.session_state.get("technology", "")
    role_level = st.session_state.get("role_level", "")

    # Header
    st.markdown(f"""
    <div class="live-header">
        <div class="live-header-left">
            <h2>{technology} Interview</h2>
            <div class="live-sub">{candidate} · {role_level} · {iid}</div>
        </div>
        <div class="live-header-right"><div class="live-blink"></div> RECORDING</div>
    </div>""", unsafe_allow_html=True)

    # Current question
    interviewer_msgs = [m for m in st.session_state.transcript if m["role"] == "interviewer"]
    if interviewer_msgs:
        st.markdown(f"""
        <div class="current-question">
            <div class="cq-label">CURRENT QUESTION · Q{st.session_state.turn_count}</div>
            <div class="cq-text">{interviewer_msgs[-1]["text"]}</div>
        </div>""", unsafe_allow_html=True)

    # Last answer preview
    candidate_msgs = [m for m in st.session_state.transcript if m["role"] == "candidate"]
    if candidate_msgs:
        last = candidate_msgs[-1]["text"]
        if len(last) > 150: last = last[:150] + "..."
        st.markdown(f'<div class="last-answer"><strong>Your last answer:</strong> {last}</div>', unsafe_allow_html=True)

    # Audio
    if st.session_state.latest_audio:
        st.audio(st.session_state.latest_audio, format="audio/mp3", autoplay=True)

    # Voice input (only if interview not complete)
    candidate_text = None
    if not st.session_state.interview_complete:
        input_mode = st.radio("mode", ["🗣️ Speech-to-Text", "🎙️ Record + Whisper"],
                              horizontal=True, label_visibility="collapsed",
                              key=f"mode_{st.session_state.turn_count}")

        if "🗣️" in input_mode:
            st.markdown("""
            <div class="voice-prompt"><div class="v-icon">🗣️</div>
                <p>Click <strong>Start</strong> → speak → click <strong>Stop</strong></p></div>""",
                unsafe_allow_html=True)
            text = speech_to_text(language='en', start_prompt="⏺️  Start Speaking",
                                  stop_prompt="⏹️  Stop & Submit", just_once=True,
                                  use_container_width=True, key=f"stt_{st.session_state.turn_count}")
            if text and text != st.session_state.get("last_stt_id"):
                candidate_text = text
        else:
            st.markdown("""
            <div class="voice-prompt"><div class="v-icon">🎙️</div>
                <p>Click <strong>⏺️</strong> to record → speak → click <strong>⏹️</strong></p></div>""",
                unsafe_allow_html=True)
            audio = mic_recorder(start_prompt="⏺️  Start Recording", stop_prompt="⏹️  Stop Recording",
                                just_once=True, use_container_width=True, format="wav",
                                key=f"mic_{st.session_state.turn_count}")
            if audio and audio.get("bytes") and len(audio["bytes"]) > 5000:
                with st.spinner("Transcribing..."):
                    candidate_text = transcribe_audio(audio["bytes"])
                if not candidate_text or len(candidate_text.strip()) < 3:
                    st.warning("⚠️ Could not transcribe. Try again or switch to Speech-to-Text.")
                    candidate_text = None

    # ── Process response ──
    if candidate_text and not st.session_state.processing and not st.session_state.interview_complete:
        st.markdown(f'<div class="transcript-preview"><strong>Heard:</strong> {candidate_text}</div>',
                    unsafe_allow_html=True)
        st.session_state.last_stt_id = candidate_text
        st.session_state.processing = True

        st.session_state.transcript.append({"role": "candidate", "text": candidate_text})
        st.session_state.messages.append({"role": "user", "content": candidate_text})

        with st.spinner("Interviewer is thinking..."):
            response_text = get_interviewer_response(st.session_state.messages)

        spoken_text, scorecard = parse_scorecard(response_text)

        # Detect wrap-up without scorecard
        if not scorecard and is_wrapup_response(response_text):
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            st.session_state.transcript.append({"role": "interviewer", "text": response_text})
            try: st.session_state.latest_audio = text_to_speech(response_text)
            except: pass

            with st.spinner("Generating assessment..."):
                scorecard = force_scorecard_generation(st.session_state.messages)

        if scorecard:
            if spoken_text:
                st.session_state.transcript.append({"role": "interviewer", "text": spoken_text})
                try: st.session_state.latest_audio = text_to_speech(spoken_text)
                except: pass
            st.session_state.messages.append({"role": "assistant", "content": response_text})

            # ── Save to database ──
            duration = int((datetime.now() - st.session_state.interview_start_time).total_seconds()) if st.session_state.interview_start_time else 0
            db.complete_interview(
                interview_id=st.session_state.interview_id,
                scorecard=scorecard,
                transcript=st.session_state.transcript,
                duration_seconds=duration
            )

            # ── Send thank-you email ──
            try:
                iv_data = db.get_interview(st.session_state.interview_id)
                if iv_data and iv_data.get("candidate_email") and not iv_data.get("email_sent"):
                    dur_str = f"{duration // 60}m {duration % 60}s"
                    date_str = datetime.now().strftime("%B %d, %Y")
                    email_sent = send_thank_you(
                        candidate_name=iv_data["candidate_name"],
                        candidate_email=iv_data["candidate_email"],
                        technology=iv_data["technology"],
                        interview_id=st.session_state.interview_id,
                        duration_str=dur_str,
                        interview_date=date_str
                    )
                    if email_sent:
                        db.mark_email_sent(st.session_state.interview_id)
            except Exception:
                pass  # Email failure should never block the interview flow

            st.session_state.interview_complete = True
        else:
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            st.session_state.transcript.append({"role": "interviewer", "text": response_text})
            st.session_state.latest_audio = text_to_speech(response_text)
            st.session_state.turn_count += 1

        st.session_state.processing = False
        st.rerun()

    # ── Interview Complete screen ──
    if st.session_state.interview_complete:
        st.markdown(f"""
        <div style="background:{NAVY}; color:white; padding:2rem; border-radius:12px; text-align:center; margin:2rem 0;">
            <div style="font-size:2rem; margin-bottom:0.5rem;">✅</div>
            <div style="font-family:'Playfair Display', serif; font-size:1.5rem; margin-bottom:0.5rem;">
                Interview Complete</div>
            <div style="opacity:0.7; font-size:0.9rem;">
                Thank you for completing the interview.<br/>
                Click <strong>"End Interview"</strong> in the sidebar to finish.
            </div>
        </div>""", unsafe_allow_html=True)
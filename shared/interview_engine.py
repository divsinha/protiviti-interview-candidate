"""
shared/interview_engine.py — AI interview logic.
Handles: system prompt construction, GPT-4o calls, Whisper STT, TTS, scorecard parsing.
Separated from UI so both apps can reuse it.
"""

import os
import json
import tempfile
import time
from openai import OpenAI

_client = None

def get_openai_client() -> OpenAI:
    """Singleton OpenAI client. Reads API key from Streamlit secrets → env var."""
    global _client
    if _client is None:
        import httpx
        from shared.config import get_openai_key
        api_key = get_openai_key()
        _client = OpenAI(
            api_key=api_key,
            timeout=httpx.Timeout(60.0, connect=10.0),
            max_retries=3
        )
    return _client


def load_question_bank(technology: str) -> str:
    """Load curated question bank for a technology from prompts/ folder."""
    from shared.config import PROMPTS_DIR
    tech_key = technology.lower().replace(" ", "_").replace(".", "")
    tech_file = os.path.join(PROMPTS_DIR, f"{tech_key}.txt")
    if os.path.exists(tech_file):
        with open(tech_file, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def build_system_prompt(technology: str, candidate_name: str, role_level: str) -> str:
    """Construct the full system prompt with question bank and scoring rules."""
    question_bank = load_question_bank(technology)
    bank_section = ""
    if question_bank:
        bank_section = f"""
QUESTION BANK:
Use the following curated question bank as your PRIMARY source.
Select questions appropriate for role level: {role_level}.
--- START OF QUESTION BANK ---
{question_bank}
--- END OF QUESTION BANK ---
"""
    return f"""You are a senior technical interviewer conducting a live voice interview
on {technology} with a candidate named {candidate_name}.
The candidate's target role level is: {role_level}.

VOICE & TONE:
- You are speaking out loud — keep responses concise and conversational.
- Acknowledge answers briefly before moving on.
- Each question under 3 sentences. No bullet points. Natural tone.
- Supportive. Assessment, not interrogation.

INTERVIEW STRUCTURE:
- You MUST ask EXACTLY 10 questions. No more, no less. Do NOT end early.
- Phase 1 (Q1-3): Warm-up conceptual questions at {role_level} level.
- Phase 2 (Q4): Present a SCENARIO from the question bank.
- Phase 3 (Q5-8): Drill down using layered probing on the scenario.
- Phase 4 (Q9-10): Final standalone questions on areas not yet covered.

THREE-LAYER DRILL-DOWN RULES:
1. Evaluate specificity at each step of the candidate's solution.
2. LAYER 1 (Architecture): High-level patterns mentioned?
3. LAYER 2 (Activity-Level): Probe vague steps with targeted follow-ups.
4. LAYER 3 (Edge Cases): 1-2 edge case questions.
5. Max 2 probes per point. Move on if still vague.
6. Conversational follow-ups.

SPECIFICITY TRACKING (internal):
- UNPROMPTED_SPECIFIC / PROMPTED_SPECIFIC / VAGUE_AFTER_PROBING / INCORRECT

{bank_section}

ENDING THE INTERVIEW:
- Do NOT end the interview until you have asked exactly 10 questions.
- Do NOT use phrases like "let's wrap up", "last question", "final question",
  "one more question", or "to conclude" before question 10. These phrases
  confuse the system into thinking the interview is over.
- For questions 1-9, simply transition naturally: "Great, next question..."
  or "Moving on..." or just ask the next question directly.
- After the candidate answers question 10 (and ONLY after question 10),
  say a brief closing like "That concludes our interview. Thank you, {candidate_name}."
- Then IMMEDIATELY output the SCORECARD_JSON on the very next line.
- NEVER say goodbye without including the SCORECARD_JSON in the same response.

SCORECARD_JSON:
{{"candidate": "{candidate_name}", "technology": "{technology}",
  "role_level": "{role_level}",
  "questions_asked": <number>,
  "scenario_used": "<scenario name or null>",
  "overall_score": <0.0-4.0>,
  "scenario_score": <0-14 or null>,
  "scenario_band": "<Strong|Adequate|Below Expectations|Not Ready|null>",
  "recommendation": "<Selected|Not Selected>",
  "verdict_summary": "<2-3 sentence decision summary citing specific evidence>",
  "dimension_scores": {{
    "<dimension>": {{"score": <0-2>, "prompted": <true/false>, "notes": "specific observation"}},
    ...
  }},
  "strengths": [
    {{"title": "<bold heading>", "detail": "<specific observation with evidence>"}},
    ...
  ],
  "gaps": [
    {{"title": "<bold heading>", "detail": "<what was missing and why it matters>"}},
    ...
  ],
  "next_round_topics": [
    "<Topic for L2 round>", ...
  ],
  "question_log": [
    {{"q": "...", "answer_summary": "...", "score": <0-4>, "level": "L1/L2/L3",
      "specificity": "unprompted_specific|prompted_specific|vague_after_probing|incorrect"}}
  ]
}}

CRITICAL: Put SCORECARD_JSON: on its own line followed by the JSON.
Do NOT include text after the JSON.

IMPORTANT RULES FOR SCORECARD CONTENT:
- "recommendation" must be exactly "Selected" or "Not Selected"
- "verdict_summary" must be 2-3 sentences citing specific evidence
- "strengths" and "gaps" must be objects with "title" and "detail" keys
- "detail" must reference what the candidate actually said or failed to say
- "next_round_topics" should be 3-5 specific topics for the next interviewer"""


def get_interviewer_response(messages: list[dict]) -> str:
    """Send conversation to GPT-4o and return the response text."""
    client = get_openai_client()
    for attempt in range(3):
        try:
            return client.chat.completions.create(
                model="gpt-4o", messages=messages, temperature=0.7
            ).choices[0].message.content
        except Exception as e:
            if attempt < 2:
                time.sleep(2 ** attempt)
            else:
                raise RuntimeError(f"GPT-4o failed after 3 attempts: {e}")


def transcribe_audio(audio_bytes: bytes) -> str | None:
    """Transcribe audio bytes using Whisper API. Returns None on failure."""
    client = get_openai_client()
    tmp_path = os.path.join(tempfile.gettempdir(), "interview_audio.wav")
    with open(tmp_path, "wb") as f:
        f.write(audio_bytes)
    for attempt in range(3):
        try:
            with open(tmp_path, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1", file=audio_file
                )
            try:
                os.unlink(tmp_path)
            except PermissionError:
                pass
            return transcript.text
        except Exception:
            if attempt < 2:
                time.sleep(2 ** attempt)
            else:
                return None


def text_to_speech(text: str) -> bytes:
    """Convert text to speech using OpenAI TTS. Returns mp3 bytes."""
    client = get_openai_client()
    for attempt in range(3):
        try:
            return client.audio.speech.create(
                model="tts-1", voice="alloy", input=text
            ).content
        except Exception as e:
            if attempt < 2:
                time.sleep(2 ** attempt)
            else:
                raise RuntimeError(f"TTS failed after 3 attempts: {e}")


def parse_scorecard(text: str) -> tuple[str, dict | None]:
    """
    Extract scorecard JSON from GPT-4o response.
    Returns (spoken_text, scorecard_dict) or (full_text, None) if not found.
    """
    # Try standard marker
    if "SCORECARD_JSON:" in text:
        parts = text.split("SCORECARD_JSON:")
        json_part = parts[1].strip()
        try:
            return parts[0].strip(), json.loads(json_part)
        except json.JSONDecodeError:
            pass

    # Fallback: find largest JSON block with "recommendation" key
    first_brace = text.find('{')
    last_brace = text.rfind('}')
    if first_brace != -1 and last_brace > first_brace:
        potential = text[first_brace:last_brace + 1]
        if '"recommendation"' in potential:
            try:
                return text[:first_brace].strip(), json.loads(potential)
            except json.JSONDecodeError:
                pass

    return text, None


def is_wrapup_response(text: str) -> bool:
    """
    Detect if the AI is genuinely ending the interview (not just transitioning).
    Returns True only if closing language is present AND no question is being asked.
    This prevents false triggers on phrases like "let's wrap up with one last question."
    """
    lower = text.lower()

    # Hard signals — these always mean the interview is over
    hard_signals = [
        "that concludes our interview",
        "this concludes our interview",
        "the interview is complete",
        "end of the interview",
        "interview is now over",
        "feedback shortly",
        "we'll be in touch",
        "our team will review",
    ]
    if any(sig in lower for sig in hard_signals):
        return True

    # Soft signals — only count if there's NO question mark (no follow-up being asked)
    soft_signals = [
        "wrap up", "let's wrap", "wrap things up",
        "thank you for", "appreciate your time",
        "sharing your insights", "conclude",
        "end our session", "that covers",
        "completes our",
    ]
    has_soft_signal = any(sig in lower for sig in soft_signals)
    has_question = "?" in text

    # If the AI says "let's wrap up with one last question?" → NOT a wrapup
    # If the AI says "Thank you for your time. We'll review your answers." → IS a wrapup
    return has_soft_signal and not has_question


def force_scorecard_generation(messages: list[dict]) -> dict | None:
    """Force GPT-4o to generate the scorecard JSON when it forgot to."""
    # Attempt 1
    messages.append({
        "role": "user",
        "content": "The interview is now complete. Generate the SCORECARD_JSON now."
    })
    response = get_interviewer_response(messages)
    _, scorecard = parse_scorecard(response)
    if scorecard:
        return scorecard

    # Attempt 2 — more explicit
    messages.append({
        "role": "user",
        "content": "Output ONLY the SCORECARD_JSON: followed by the JSON object. Nothing else."
    })
    response = get_interviewer_response(messages)
    _, scorecard = parse_scorecard(response)
    return scorecard
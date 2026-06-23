"""
shared/styles.py — Protiviti-branded CSS for both candidate and recruiter apps.
Import and call inject_css() at the top of each Streamlit app.
"""

from shared.config import (
    NAVY, NAVY_LIGHT, ORANGE, ORANGE_LIGHT, WHITE, CREAM,
    GRAY_50, GRAY_100, GRAY_200, GRAY_400, GRAY_600, GRAY_800,
    GREEN, GREEN_LIGHT, YELLOW, YELLOW_LIGHT, RED, RED_LIGHT, BLUE, BLUE_LIGHT
)


def get_base_css() -> str:
    """Return the base CSS shared by both apps."""
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Playfair+Display:ital,wght@0,400;0,700;1,400;1,700&display=swap');

.stApp {{ font-family: 'Plus Jakarta Sans', sans-serif; background: {CREAM}; }}
header[data-testid="stHeader"] {{ display: none; }}
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {NAVY} 0%, {NAVY_LIGHT} 100%);
    border-right: none;
}}
section[data-testid="stSidebar"] * {{ color: {WHITE} !important; }}
section[data-testid="stSidebar"] .stTextInput label,
section[data-testid="stSidebar"] .stSelectbox label {{
    color: rgba(255,255,255,0.6) !important;
    font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; font-weight: 600;
}}
section[data-testid="stSidebar"] .stTextInput input {{
    background: rgba(255,255,255,0.08) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    color: white !important; border-radius: 8px !important;
}}
section[data-testid="stSidebar"] .stSelectbox > div > div {{
    background: rgba(255,255,255,0.08) !important;
    border: 1px solid rgba(255,255,255,0.15) !important; border-radius: 8px !important;
}}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,0.1) !important; }}
section[data-testid="stSidebar"] .stButton > button {{
    background: {ORANGE} !important; color: white !important;
    border: none !important; border-radius: 10px !important;
    font-weight: 700 !important; padding: 0.7rem 1.5rem !important;
    font-size: 0.95rem !important;
    box-shadow: 0 4px 12px rgba(243,112,33,0.3) !important;
}}
section[data-testid="stSidebar"] .stButton > button:hover {{
    background: {ORANGE_LIGHT} !important; transform: translateY(-1px) !important;
}}
</style>
"""


def get_report_css() -> str:
    """Return CSS specific to the assessment report (used by both apps)."""
    return f"""
<style>
/* Top Bar */
.top-bar {{ display: flex; justify-content: space-between; align-items: center;
    padding: 0.75rem 0; border-bottom: 1px solid {GRAY_200}; margin-bottom: 1.5rem; }}
.top-bar-left {{ display: flex; align-items: center; gap: 0.75rem; }}
.top-bar-logo {{ width: 32px; height: 32px; border-radius: 50%; background: {NAVY};
    color: white; display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 0.85rem; }}
.top-bar-brand {{ font-weight: 700; color: {NAVY}; font-size: 0.9rem; }}
.top-bar-sub {{ font-size: 0.72rem; color: {GRAY_400}; }}
.top-bar-right {{ display: flex; gap: 2rem; font-size: 0.7rem; color: {GRAY_400};
    text-transform: uppercase; letter-spacing: 0.08em; }}
.top-bar-right strong {{ color: {GRAY_800}; font-weight: 600; display: block;
    margin-top: 2px; font-size: 0.75rem; }}

/* Hero */
.hero {{ padding: 2.5rem 0 2rem 0; border-bottom: 1px solid {GRAY_200}; margin-bottom: 2rem; }}
.hero-label {{ font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.12em;
    color: {GRAY_400}; font-weight: 600; margin-bottom: 0.75rem; }}
.hero-title {{ font-family: 'Playfair Display', serif; font-size: 2.2rem;
    font-weight: 400; color: {GRAY_800}; line-height: 1.25; }}
.hero-title em {{ font-family: 'Playfair Display', serif; font-style: italic; color: {ORANGE}; }}
.hero-meta {{ display: flex; gap: 2.5rem; margin-top: 1rem; }}
.hero-meta-item {{ font-size: 0.72rem; }}
.hero-meta-item .meta-label {{ text-transform: uppercase; letter-spacing: 0.1em;
    color: {GRAY_400}; font-weight: 600; font-size: 0.65rem; }}
.hero-meta-item .meta-value {{ color: {GRAY_800}; font-weight: 600; margin-top: 2px; }}

/* Verdict */
.verdict-card {{ background: {NAVY}; color: white; padding: 1.5rem 2rem; border-radius: 12px; margin: 1.5rem 0; }}
.verdict-label {{ font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.12em;
    opacity: 0.6; display: flex; align-items: center; gap: 0.5rem; }}
.verdict-dot {{ width: 8px; height: 8px; border-radius: 50%; }}
.verdict-dot-selected {{ background: {GREEN}; }}
.verdict-dot-notselected {{ background: {RED}; }}
.verdict-title {{ font-family: 'Playfair Display', serif; font-size: 2rem; font-weight: 400; margin: 0.25rem 0; }}
.verdict-reason {{ font-size: 0.85rem; opacity: 0.75; line-height: 1.55; margin-top: 0.5rem; max-width: 600px; }}

/* Metrics */
.metric-strip {{ display: flex; gap: 1rem; margin: 1.5rem 0; }}
.metric-box {{ flex: 1; background: {WHITE}; border: 1px solid {GRAY_200};
    border-radius: 10px; padding: 1.25rem; }}
.metric-box .m-label {{ font-size: 0.65rem; text-transform: uppercase;
    letter-spacing: 0.1em; color: {GRAY_400}; font-weight: 600; }}
.metric-box .m-value {{ font-family: 'JetBrains Mono', monospace;
    font-size: 1.8rem; font-weight: 700; color: {NAVY}; margin-top: 0.25rem; }}
.metric-box .m-sub {{ font-size: 0.72rem; color: {GRAY_400}; margin-top: 0.15rem; }}

/* Section Headers */
.sec-header {{ display: flex; justify-content: space-between; align-items: baseline;
    padding: 1.5rem 0 0.75rem 0; border-bottom: 1px solid {GRAY_200}; margin-bottom: 1rem; }}
.sec-num {{ font-family: 'JetBrains Mono', monospace; font-size: 0.75rem;
    color: {ORANGE}; font-weight: 600; }}
.sec-title {{ font-family: 'Playfair Display', serif; font-size: 1.5rem;
    color: {GRAY_800}; font-weight: 400; margin-left: 0.75rem; }}
.sec-desc {{ font-size: 0.75rem; color: {GRAY_400}; text-align: right; max-width: 280px; }}

/* Dimensions */
.dim-row {{ display: flex; align-items: center; padding: 0.75rem 0;
    border-bottom: 1px solid {GRAY_100}; gap: 0.75rem; }}
.dim-num {{ font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
    color: {GRAY_400}; min-width: 28px; }}
.dim-name {{ flex: 1.5; font-weight: 600; font-size: 0.88rem; color: {GRAY_800}; }}
.dim-notes {{ flex: 2.5; font-size: 0.8rem; color: {GRAY_600}; line-height: 1.4; }}
.dim-bar-wrap {{ flex: 1.5; display: flex; align-items: center; gap: 0.5rem; }}
.dim-bar-bg {{ flex: 1; height: 6px; background: {GRAY_100}; border-radius: 3px; overflow: hidden; }}
.dim-bar-fill {{ height: 100%; border-radius: 3px; }}
.dim-score {{ font-family: 'JetBrains Mono', monospace; font-size: 0.88rem;
    font-weight: 700; color: {NAVY}; min-width: 40px; }}
.dim-badge {{ font-size: 0.65rem; font-weight: 700; padding: 0.15rem 0.5rem;
    border-radius: 10px; text-transform: uppercase; letter-spacing: 0.05em; }}
.badge-unprompted {{ background: {GREEN_LIGHT}; color: {GREEN}; }}
.badge-prompted {{ background: {YELLOW_LIGHT}; color: {YELLOW}; }}

/* Signals */
.signal-card {{ background: {WHITE}; border: 1px solid {GRAY_200};
    border-radius: 12px; padding: 1.5rem; height: 100%; }}
.signal-header {{ display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem; }}
.signal-header h4 {{ font-family: 'Playfair Display', serif; font-size: 1.1rem;
    font-weight: 400; color: {GRAY_800}; margin: 0; }}
.signal-count {{ font-size: 0.65rem; font-weight: 700; padding: 0.1rem 0.5rem;
    border-radius: 10px; text-transform: uppercase; letter-spacing: 0.05em; }}
.signal-item {{ padding: 0.6rem 0; border-bottom: 1px solid {GRAY_100}; }}
.signal-item:last-child {{ border-bottom: none; }}
.signal-item-num {{ font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: {GRAY_400}; }}
.signal-item-title {{ font-weight: 700; font-size: 0.85rem; color: {GRAY_800}; margin-bottom: 0.2rem; }}
.signal-item-desc {{ font-size: 0.8rem; color: {GRAY_600}; line-height: 1.45; }}

/* Next Steps */
.next-steps-card {{ background: {NAVY}; color: white; border-radius: 12px; padding: 1.75rem; margin: 1rem 0; }}
.next-steps-card h4 {{ font-family: 'Playfair Display', serif; font-size: 1.1rem;
    font-weight: 400; margin: 0 0 1rem 0; }}
.ns-item {{ display: flex; gap: 0.75rem; padding: 0.5rem 0;
    border-bottom: 1px solid rgba(255,255,255,0.1); }}
.ns-item:last-child {{ border-bottom: none; }}
.ns-num {{ font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
    color: {ORANGE}; min-width: 24px; padding-top: 2px; }}
.ns-text {{ font-size: 0.85rem; line-height: 1.5; opacity: 0.85; }}

/* Question Log */
.qlog-header {{ display: flex; padding: 0.5rem 0; border-bottom: 2px solid {GRAY_200};
    font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.1em;
    color: {GRAY_400}; font-weight: 700; }}
.qlog-row {{ display: flex; padding: 0.65rem 0; border-bottom: 1px solid {GRAY_100};
    align-items: flex-start; }}
.qlog-q {{ flex: 0.3; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem;
    color: {GRAY_400}; padding-top: 2px; }}
.qlog-question {{ flex: 4; }}
.qlog-question-text {{ font-size: 0.85rem; font-weight: 600; color: {GRAY_800}; }}
.qlog-question-spec {{ font-size: 0.72rem; color: {GRAY_400}; margin-top: 2px; }}
.qlog-level {{ flex: 0.5; font-size: 0.75rem; color: {GRAY_600}; text-align: center; }}
.qlog-score {{ flex: 0.5; font-family: 'JetBrains Mono', monospace; font-size: 0.85rem;
    font-weight: 700; color: {NAVY}; }}
.qlog-signal {{ flex: 1; text-align: right; }}
.signal-tag {{ display: inline-block; font-size: 0.62rem; font-weight: 700;
    padding: 0.15rem 0.5rem; border-radius: 10px; text-transform: uppercase; letter-spacing: 0.05em; }}
.tag-strong {{ background: {GREEN_LIGHT}; color: {GREEN}; }}
.tag-adequate {{ background: {BLUE_LIGHT}; color: {BLUE}; }}
.tag-prompted {{ background: {YELLOW_LIGHT}; color: {YELLOW}; }}
.tag-vague {{ background: {RED_LIGHT}; color: {RED}; }}
</style>
"""

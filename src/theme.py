"""Token-driven Minimalism & Swiss Style theme (UI/UX Pro Max) for CNXHKH SP1035."""
from __future__ import annotations

_SVG_PATHS: dict[str, str] = {
    "book": '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/><path d="M8 7h6"/><path d="M8 11h8"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "x": '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "star_fill": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" fill="currentColor"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "sparkles": '<path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
}


def svg_icon(name: str, size: int = 16, cls: str = "") -> str:
    """Return a clean decorative inline SVG icon (1.75px stroke, aria-hidden)."""
    inner = _SVG_PATHS.get(name, _SVG_PATHS["book"])
    extra = f' class="{cls}"' if cls else ""
    return (
        f'<svg{extra} width="{size}" height="{size}" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
        'style="flex-shrink:0;vertical-align:-0.16em;">'
        f"{inner}</svg>"
    )


def get_theme_css(dark: bool = False) -> str:
    """Generate semantic token-driven CSS for Light or Dark mode."""
    if dark:
        tokens = """
    color-scheme: dark;
    --bg: #0B1120;
    --sidebar-bg: #0F172A;
    --surface: #131C31;
    --surface-muted: #1E293B;
    --surface-hover: #25334B;
    --text: #F1F5F9;
    --text-muted: #94A3B8;
    --primary: #2DD4BF;
    --primary-btn: #0D9488;
    --primary-hover: #0F766E;
    --primary-soft: rgba(45, 212, 191, 0.14);
    --primary-border: rgba(45, 212, 191, 0.35);
    --accent: #FB923C;
    --accent-soft: rgba(251, 146, 60, 0.16);
    --ok: #34D399;
    --ok-soft: rgba(52, 211, 153, 0.14);
    --ok-border: rgba(52, 211, 153, 0.45);
    --bad: #F87171;
    --bad-soft: rgba(248, 113, 113, 0.15);
    --bad-border: rgba(248, 113, 113, 0.48);
    --info-soft: rgba(56, 189, 248, 0.14);
    --info-text: #7DD3FC;
    --purple-soft: rgba(192, 132, 252, 0.15);
    --purple-text: #D8B4FE;
    --border: rgba(148, 163, 184, 0.22);
    --border-strong: rgba(148, 163, 184, 0.36);
    --header-bg: rgba(11, 17, 32, 0.88);
    --hero-bg: linear-gradient(135deg, rgba(13, 148, 136, 0.18), rgba(19, 28, 49, 0.96) 65%);
    --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
    --shadow-md: 0 6px 18px rgba(0, 0, 0, 0.32);
    --secondary-background-color: #131C31;
"""
    else:
        tokens = """
    color-scheme: light;
    --bg: #F8FAFC;
    --sidebar-bg: #FFFFFF;
    --surface: #FFFFFF;
    --surface-muted: #F1F5F9;
    --surface-hover: #E2E8F0;
    --text: #0F172A;
    --text-muted: #475569;
    --primary: #0D9488;
    --primary-btn: #0D9488;
    --primary-hover: #0F766E;
    --primary-soft: rgba(13, 148, 136, 0.10);
    --primary-border: rgba(13, 148, 136, 0.30);
    --accent: #C2410C;
    --accent-soft: rgba(234, 88, 12, 0.11);
    --ok: #047857;
    --ok-soft: rgba(5, 150, 105, 0.10);
    --ok-border: rgba(5, 150, 105, 0.42);
    --bad: #B91C1C;
    --bad-soft: rgba(220, 38, 38, 0.09);
    --bad-border: rgba(220, 38, 38, 0.42);
    --info-soft: rgba(2, 132, 199, 0.10);
    --info-text: #0369A1;
    --purple-soft: rgba(126, 34, 206, 0.10);
    --purple-text: #6B21A8;
    --border: #E2E8F0;
    --border-strong: #CBD5E1;
    --header-bg: rgba(248, 250, 252, 0.88);
    --hero-bg: linear-gradient(135deg, rgba(13, 148, 136, 0.09), #FFFFFF 65%);
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
    --shadow-md: 0 6px 18px rgba(15, 23, 42, 0.06);
    --secondary-background-color: #FFFFFF;
"""

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {{
{tokens}
    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 16px;
    --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
}}

/* Global typography & surface rhythm */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    font-family: var(--font-sans) !important;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}}
[data-testid="stHeader"] {{
    background-color: var(--header-bg) !important;
    backdrop-filter: blur(8px);
}}
.block-container {{
    max-width: 1080px !important;
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
}}

/* Sidebar */
[data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child {{
    background-color: var(--sidebar-bg) !important;
    border-right: 1px solid var(--border) !important;
    color: var(--text) !important;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] > div[role="radiogroup"] {{
    gap: 0.2rem;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{
    padding: 0.42rem 0.65rem !important;
    border-radius: var(--radius-sm) !important;
    transition: background-color 180ms ease-out;
    cursor: pointer !important;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
    background-color: var(--surface-muted) !important;
}}

/* Headings & text parity */
h1, h2, h3, h4, h5, h6 {{
    font-family: var(--font-sans) !important;
    color: var(--text) !important;
    letter-spacing: -0.02em;
}}
p, li, label, strong, b {{
    color: var(--text);
}}
[data-testid="stCaptionContainer"], .stCaption {{
    color: var(--text-muted) !important;
}}
hr {{
    border-color: var(--border) !important;
    margin: 1.4rem 0 !important;
}}

/* Cards & expanders */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-md) !important;
    box-shadow: var(--shadow-sm);
    transition: border-color 180ms ease-out, box-shadow 180ms ease-out;
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    border-color: var(--border-strong) !important;
}}
[data-testid="stExpander"] details {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-md) !important;
    overflow: hidden;
}}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] details > summary {{
    background-color: var(--surface-muted) !important;
    color: var(--text) !important;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 180ms ease-out;
}}
[data-testid="stExpander"] summary:hover,
[data-testid="stExpander"] details > summary:hover {{
    background-color: var(--surface-hover) !important;
}}
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary div,
[data-testid="stExpander"] summary svg {{
    color: var(--text) !important;
    fill: currentColor;
}}
[data-testid="stExpander"] details > div {{
    background-color: var(--surface) !important;
}}

/* Buttons */
button {{
    font-family: var(--font-sans) !important;
    cursor: pointer !important;
    transition: background-color 180ms ease-out, border-color 180ms ease-out, color 180ms ease-out !important;
}}
button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible, a:focus-visible {{
    outline: 2px solid var(--primary) !important;
    outline-offset: 2px !important;
}}
button[kind="primary"], [data-testid="baseButton-primary"] {{
    background-color: var(--primary-btn) !important;
    border: 1px solid var(--primary-btn) !important;
    color: #FFFFFF !important;
    border-radius: var(--radius-sm) !important;
    font-weight: 600 !important;
    min-height: 2.65rem;
}}
button[kind="primary"]:hover, [data-testid="baseButton-primary"]:hover {{
    background-color: var(--primary-hover) !important;
    border-color: var(--primary-hover) !important;
}}
button[kind="secondary"], [data-testid="baseButton-secondary"], .stDownloadButton > button {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border-strong) !important;
    color: var(--text) !important;
    border-radius: var(--radius-sm) !important;
    font-weight: 500 !important;
    min-height: 2.6rem;
}}
button[kind="secondary"]:hover, [data-testid="baseButton-secondary"]:hover, .stDownloadButton > button:hover {{
    background-color: var(--surface-muted) !important;
    border-color: var(--primary) !important;
    color: var(--text) !important;
}}
button:disabled {{
    opacity: 0.48 !important;
    cursor: not-allowed !important;
}}

/* Inputs, selects & popovers */
input, textarea,
[data-baseweb="input"] > div,
[data-baseweb="select"],
[data-baseweb="select"] > div,
[data-baseweb="select"] > div > div,
[data-baseweb="base-input"] {{
    background-color: var(--surface) !important;
    color: var(--text) !important;
    border-color: var(--border-strong) !important;
    border-radius: var(--radius-sm) !important;
}}
[data-baseweb="select"] svg {{
    color: var(--text-muted) !important;
    fill: currentColor !important;
}}
[data-baseweb="tag"] {{
    background-color: var(--primary-soft) !important;
    color: var(--primary) !important;
    border: 1px solid var(--primary-border) !important;
}}
[data-baseweb="tag"] span,
[data-baseweb="tag"] svg {{
    color: var(--primary) !important;
    fill: currentColor !important;
}}
input::placeholder, textarea::placeholder {{
    color: var(--text-muted) !important;
    opacity: 0.78 !important;
}}
[data-baseweb="input"] button,
[data-testid="stTextInput"] button,
[data-testid="stNumberInput"] button {{
    background-color: transparent !important;
    color: var(--text-muted) !important;
    border: none !important;
    min-height: auto !important;
}}
[data-baseweb="input"] button:hover,
[data-testid="stTextInput"] button:hover,
[data-testid="stNumberInput"] button:hover {{
    color: var(--text) !important;
    background-color: var(--surface-muted) !important;
}}
[data-baseweb="popover"], ul[role="listbox"], li[role="option"] {{
    background-color: var(--surface) !important;
    color: var(--text) !important;
}}
li[role="option"]:hover {{
    background-color: var(--surface-muted) !important;
}}

/* Tables & metrics */
[data-testid="stTable"] table, table {{
    background-color: var(--surface) !important;
    color: var(--text) !important;
    border-collapse: collapse;
    border-radius: var(--radius-sm);
    overflow: hidden;
}}
[data-testid="stTable"] th, table th {{
    background-color: var(--surface-muted) !important;
    color: var(--text) !important;
    border-bottom: 1px solid var(--border-strong) !important;
    font-weight: 600;
}}
[data-testid="stTable"] td, table td {{
    color: var(--text) !important;
    border-bottom: 1px solid var(--border) !important;
}}
[data-testid="stMetric"] {{
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-md) !important;
    padding: 0.85rem 1rem !important;
    box-shadow: var(--shadow-sm);
}}
[data-testid="stMetricValue"] {{
    font-family: var(--font-mono) !important;
    font-variant-numeric: tabular-nums !important;
    color: var(--text) !important;
}}
[data-testid="stMetricLabel"] {{
    color: var(--text-muted) !important;
}}

/* Tabs & progress bars */
[data-testid="stTabs"] button {{
    color: var(--text-muted) !important;
    font-weight: 600 !important;
}}
[data-testid="stTabs"] button[aria-selected="true"] {{
    color: var(--primary) !important;
}}
[data-testid="stProgress"] > div > div {{
    background-color: var(--surface-muted) !important;
    border-radius: 999px !important;
}}
[data-testid="stProgress"] > div > div > div {{
    background-color: var(--primary-btn) !important;
    border-radius: 999px !important;
}}

/* Alerts (st.info / st.warning / st.success / st.error) */
[data-testid="stAlert"],
[data-testid="stAlertContainer"],
[data-testid="stAlert"] > div,
div[role="alert"] {{
    background-color: var(--surface-muted) !important;
    border: 1px solid var(--primary-border) !important;
    border-radius: var(--radius-md) !important;
    color: var(--text) !important;
}}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] div,
[data-testid="stAlert"] li,
[data-testid="stAlert"] svg,
[data-testid="stAlertContainer"] p,
[data-testid="stAlertContainer"] span,
[data-testid="stAlertContainer"] strong,
[data-testid="stAlertContainer"] div,
[data-testid="stAlertContainer"] svg,
div[role="alert"] p,
div[role="alert"] span,
div[role="alert"] strong,
div[role="alert"] svg {{
    color: var(--text) !important;
    fill: currentColor;
}}
[data-testid="stAlert"] [data-testid="stAlertContentInfo"] {{
    border-left: 3px solid var(--primary) !important;
    padding-left: 0.65rem;
}}
[data-testid="stAlert"] [data-testid="stAlertContentWarning"] {{
    border-left: 3px solid var(--accent) !important;
    padding-left: 0.65rem;
}}
[data-testid="stAlert"] [data-testid="stAlertContentSuccess"] {{
    border-left: 3px solid var(--ok) !important;
    padding-left: 0.65rem;
}}
[data-testid="stAlert"] [data-testid="stAlertContentError"] {{
    border-left: 3px solid var(--bad) !important;
    padding-left: 0.65rem;
}}

/* File uploader & toast */
[data-testid="stFileUploaderDropzone"] {{
    background-color: var(--surface-muted) !important;
    border: 1px dashed var(--border-strong) !important;
    border-radius: var(--radius-md) !important;
    color: var(--text) !important;
}}
[data-testid="stToast"] {{
    background-color: var(--surface-muted) !important;
    color: var(--text) !important;
    border: 1px solid var(--border-strong) !important;
}}

/* Custom Swiss-style components */
.cnxh-brand {{
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.25rem 0 0.5rem 0;
}}
.cnxh-brand-mark {{
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: var(--primary-soft);
    border: 1px solid var(--primary-border);
    color: var(--primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}
.cnxh-brand-title {{
    font-size: 1.05rem;
    font-weight: 800;
    line-height: 1.2;
    color: var(--text);
    letter-spacing: -0.02em;
}}
.cnxh-brand-sub {{
    font-size: 0.78rem;
    color: var(--text-muted);
    margin-top: 0.1rem;
}}
.cnxh-hero {{
    padding: 1.35rem 1.5rem;
    border-radius: var(--radius-lg);
    border: 1px solid var(--primary-border);
    background: var(--hero-bg);
    box-shadow: var(--shadow-md);
    margin-bottom: 1.15rem;
}}
.cnxh-hero-course {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--primary);
    background: var(--primary-soft);
    padding: 0.22rem 0.6rem;
    border-radius: 999px;
    margin-bottom: 0.5rem;
}}
.cnxh-hero-title {{
    margin: 0 0 0.3rem 0 !important;
    font-size: 1.85rem !important;
    font-weight: 800 !important;
    line-height: 1.2 !important;
    color: var(--text) !important;
}}
.cnxh-hero-sub {{
    margin: 0 !important;
    color: var(--text-muted) !important;
    font-size: 0.94rem;
    line-height: 1.5;
}}
.cnxh-metric {{
    padding: 0.95rem 1rem;
    border-radius: var(--radius-md);
    border: 1px solid var(--border);
    background: var(--surface);
    box-shadow: var(--shadow-sm);
    height: 100%;
    transition: border-color 180ms ease-out;
}}
.cnxh-metric:hover {{
    border-color: var(--primary-border);
}}
.cnxh-metric-label {{
    font-size: 0.76rem;
    color: var(--text-muted);
    font-weight: 600;
    letter-spacing: 0.01em;
}}
.cnxh-metric-val {{
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-size: 1.48rem;
    font-weight: 700;
    margin-top: 0.22rem;
    line-height: 1.2;
    color: var(--text);
}}
.cnxh-metric-sub {{
    font-size: 0.76rem;
    color: var(--text-muted);
    margin-top: 0.25rem;
}}
.cnxh-qmeta {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem;
    align-items: center;
    margin-bottom: 0.45rem;
}}
.cnxh-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    padding: 0.16rem 0.56rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    line-height: 1.35;
    white-space: nowrap;
}}
.cnxh-badge-ch {{
    background: var(--primary-soft);
    color: var(--primary);
}}
.cnxh-badge-lms {{
    background: var(--ok-soft);
    color: var(--ok);
}}
.cnxh-badge-exam {{
    background: var(--accent-soft);
    color: var(--accent);
}}
.cnxh-badge-vd {{
    background: var(--purple-soft);
    color: var(--purple-text);
}}
.cnxh-badge-cdr {{
    background: var(--info-soft);
    color: var(--info-text);
}}
.cnxh-badge-warn {{
    background: var(--bad-soft);
    color: var(--bad);
}}
.cnxh-badge-soft {{
    background: var(--surface-muted);
    color: var(--text-muted);
}}
.cnxh-qtext {{
    font-size: 1.08rem;
    font-weight: 600;
    line-height: 1.62;
    color: var(--text);
    margin: 0.45rem 0 0.65rem 0;
    max-width: 78ch;
}}
.cnxh-opt {{
    display: flex;
    align-items: flex-start;
    gap: 0.55rem;
    padding: 0.72rem 0.92rem;
    border-radius: var(--radius-sm);
    margin-bottom: 0.45rem;
    border: 1px solid var(--border);
    line-height: 1.5;
    font-size: 0.96rem;
}}
.cnxh-opt-ok {{
    background: var(--ok-soft);
    border-color: var(--ok-border);
    color: var(--text);
}}
.cnxh-opt-bad {{
    background: var(--bad-soft);
    border-color: var(--bad-border);
    color: var(--text);
}}
.cnxh-opt-dim {{
    background: var(--surface-muted);
    border-color: var(--border);
    color: var(--text-muted);
}}
.cnxh-exp {{
    margin-top: 0.85rem;
    padding: 0.95rem 1.1rem;
    border-radius: var(--radius-md);
    line-height: 1.6;
    font-size: 0.94rem;
    color: var(--text);
}}
.cnxh-exp-ok {{
    background: var(--ok-soft);
    border-left: 4px solid var(--ok);
}}
.cnxh-exp-bad {{
    background: var(--bad-soft);
    border-left: 4px solid var(--bad);
}}
.cnxh-exp-head {{
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-weight: 700;
    margin-bottom: 0.3rem;
}}
.cnxh-exp-ok .cnxh-exp-head {{
    color: var(--ok);
}}
.cnxh-exp-bad .cnxh-exp-head {{
    color: var(--bad);
}}
.cnxh-exp-ref {{
    display: flex;
    align-items: center;
    gap: 0.35rem;
    margin-top: 0.55rem;
    font-size: 0.8rem;
    color: var(--text-muted);
}}
.cnxh-emph {{
    padding: 0.55rem 0.85rem;
    margin: 0.35rem 0;
    border-left: 3px solid var(--primary);
    background: var(--primary-soft);
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    font-size: 0.93rem;
    line-height: 1.5;
    color: var(--text);
}}
.cnxh-timer, .cnxh-timer-low {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.45rem;
    width: 100%;
    padding: 0.52rem 0.85rem;
    border-radius: var(--radius-sm);
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-weight: 700;
    font-size: 0.96rem;
}}
.cnxh-timer {{
    background: var(--primary-soft);
    border: 1px solid var(--primary-border);
    color: var(--primary);
}}
.cnxh-timer-low {{
    background: var(--bad-soft);
    border: 1px solid var(--bad-border);
    color: var(--bad);
}}
.cnxh-mono {{
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
}}

/* Accessible reduced motion */
@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{
        transition-duration: 0.01ms !important;
        animation-duration: 0.01ms !important;
    }}
}}
</style>
"""

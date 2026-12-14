import streamlit as st

SECTIONS = [
    "Dashboard analitik",
    "Parashikimi i çmimit",
    "Pronat",
    "Raport & eksport",
    "Krahaso prona",
    "Rreth platformës",
]

# Sidebar / menu — ngjyrë petrol (si referenca vizuale e përdoruesit)
SIDEBAR_BG = "#243c44"
SIDEBAR_BG_DEEP = "#1a3339"
SIDEBAR_TEXT = "#f1f5f9"
SIDEBAR_MUTED = "#cbd5e1"
SIDEBAR_ACCENT = "#5eead4"


def inject_premium_css() -> None:
    st.markdown(
        f"""
        <style>
        /* ——— Sidebar / menu ——— */
        section[data-testid="stSidebar"] > div {{
            background: linear-gradient(165deg, {SIDEBAR_BG} 0%, {SIDEBAR_BG_DEEP} 100%);
        }}
        div[data-testid="stSidebar"] {{
            background-color: {SIDEBAR_BG};
            border-right: 1px solid rgba(255, 255, 255, 0.08);
        }}
        div[data-testid="stSidebar"] hr {{
            border-color: rgba(255, 255, 255, 0.12);
            margin: 0.75rem 0;
        }}
        div[data-testid="stSidebar"] h1,
        div[data-testid="stSidebar"] h2,
        div[data-testid="stSidebar"] h3,
        div[data-testid="stSidebar"] h4,
        div[data-testid="stSidebar"] .stMarkdown p,
        div[data-testid="stSidebar"] .stMarkdown li,
        div[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        div[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
        div[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
        div[data-testid="stSidebar"] label,
        div[data-testid="stSidebar"] span,
        div[data-testid="stSidebar"] .stRadio label,
        div[data-testid="stSidebar"] [data-baseweb="radio"] div {{
            color: {SIDEBAR_TEXT} !important;
        }}
        div[data-testid="stSidebar"] .stCaption,
        div[data-testid="stSidebar"] .stCaption p,
        div[data-testid="stSidebar"] small {{
            color: {SIDEBAR_MUTED} !important;
        }}
        div[data-testid="stSidebar"] strong {{
            color: {SIDEBAR_ACCENT} !important;
        }}
        div[data-testid="stSidebar"] input,
        div[data-testid="stSidebar"] textarea {{
            color: {SIDEBAR_TEXT} !important;
            background-color: {SIDEBAR_BG_DEEP} !important;
            border-color: rgba(255, 255, 255, 0.18) !important;
        }}
        div[data-testid="stSidebar"] [data-testid="stAlert"] {{
            background-color: rgba(45, 212, 191, 0.12);
            border: 1px solid rgba(45, 212, 191, 0.35);
        }}
        div[data-testid="stSidebar"] [data-testid="stAlert"] p {{
            color: #ccfbf1 !important;
        }}

        /* ——— Faqja kryesore (dark + light mode via theme vars) ——— */
        .re-header {{
            padding: 1.25rem 1.5rem;
            border-radius: 12px;
            background: linear-gradient(135deg, #0f766e 0%, #134e4a 50%, #243c44 100%);
            color: #f8fafc;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        }}
        .re-header h1 {{
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
            color: #f8fafc !important;
        }}
        .re-header p {{
            margin: 0.35rem 0 0;
            opacity: 0.92;
            font-size: 0.95rem;
            color: #ecfdf5 !important;
        }}

        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] span,
        label[data-testid="stWidgetLabel"],
        .stSelectbox label,
        .stTextInput label,
        .stNumberInput label,
        .stRadio label,
        .stCheckbox label,
        .stSlider label,
        .stMultiSelect label,
        section[data-testid="stMain"] .stMarkdown p,
        section[data-testid="stMain"] .stMarkdown li,
        section[data-testid="stMain"] h1,
        section[data-testid="stMain"] h2,
        section[data-testid="stMain"] h3,
        section[data-testid="stMain"] h4,
        section[data-testid="stMain"] .stCaption,
        section[data-testid="stMain"] .stCaption p {{
            color: var(--text-color) !important;
        }}

        div[data-testid="stMetric"] {{
            background: var(--secondary-background-color);
            padding: 0.75rem;
            border-radius: 10px;
            border: 1px solid rgba(148, 163, 184, 0.25);
        }}
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricLabel"],
        div[data-testid="stMetric"] [data-testid="stMetricLabel"] p,
        div[data-testid="stMetric"] [data-testid="stMetricValue"],
        div[data-testid="stMetric"] p {{
            color: var(--text-color) !important;
        }}

        div[data-testid="stAlert"] p,
        div[data-testid="stAlert"] span {{
            color: var(--text-color) !important;
        }}

        div[data-testid="stDataFrame"] {{
            color: var(--text-color);
        }}

        /* Light mode fallback (nëse përdoruesi ndërron temën në Streamlit) */
        [data-theme="light"] section[data-testid="stMain"] [data-testid="stWidgetLabel"],
        [data-theme="light"] section[data-testid="stMain"] [data-testid="stWidgetLabel"] p {{
            color: #0f172a !important;
        }}
        [data-theme="light"] div[data-testid="stMetric"] label,
        [data-theme="light"] div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
            color: #0f172a !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="re-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_branding() -> None:
    st.markdown(
        f"""
        <div style="margin-bottom: 0.25rem;">
            <p style="margin:0;font-size:1.15rem;font-weight:700;color:{SIDEBAR_TEXT};">
                Real Estate Data Engine
            </p>
            <p style="margin:0.35rem 0 0;font-size:0.82rem;color:{SIDEBAR_MUTED};line-height:1.35;">
                Sistemet e procesimit të të dhënave — analizë &amp; ML
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def plotly_theme(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, sans-serif", color="#f1f5f9"),
        title_font_size=18,
        margin=dict(l=20, r=20, t=50, b=20),
        colorway=["#2dd4bf", "#38bdf8", "#a78bfa", "#fbbf24", "#fb7185"],
    )
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.2)", zerolinecolor="rgba(148, 163, 184, 0.2)")
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.2)", zerolinecolor="rgba(148, 163, 184, 0.2)")
    return fig

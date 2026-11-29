"""
DermaFusion AI — Explainable Multimodal Dermatology Decision Support
Main Streamlit Application Entry Point
"""
import streamlit as st
import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Page config must be first Streamlit command
st.set_page_config(
    page_title="DermaFusion AI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

from config import APP_TITLE, APP_SUBTITLE, APP_TAGLINE, VERSION, DEMO_MODE
from src.database.db import init_db

# ── Custom CSS ──────────────────────────────────────────────────────────────
CUSTOM_CSS = """
<style>
    :root {
        --primary: #1B6B93;
        --primary-light: #4FC0D0;
        --secondary: #A2FF86;
        --bg-light: #F8FFFE;
        --text-dark: #1a1a2e;
        --card-bg: #ffffff;
        --border: #e0e7ef;
        --success: #28a745;
        --warning: #ffc107;
        --danger: #dc3545;
        --info: #17a2b8;
    }
    .main .block-container { max-width: 1200px; padding-top: 1rem; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1B6B93 0%, #164B60 100%);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] span { color: #e0f0ff !important; }
    .metric-card {
        background: white; border-radius: 12px; padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border-left: 4px solid var(--primary); margin-bottom: 1rem;
    }
    .metric-value { font-size: 2rem; font-weight: 700; color: #1B6B93; }
    .metric-label { font-size: 0.9rem; color: #666; margin-top: 0.3rem; }
    .badge { padding: 4px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 600; display: inline-block; }
    .badge-demo { background: #fff3cd; color: #856404; border: 1px solid #ffc107; }
    .badge-success { background: #d4edda; color: #155724; }
    .badge-danger { background: #f8d7da; color: #721c24; }
    .badge-info { background: #d1ecf1; color: #0c5460; }
    .info-card {
        background: white; border-radius: 12px; padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 1rem;
    }
    .demo-banner {
        background: linear-gradient(90deg, #fff3cd, #ffeaa7);
        border: 1px solid #ffc107; border-radius: 8px;
        padding: 0.8rem 1.5rem; margin-bottom: 1rem;
        text-align: center; font-weight: 600; color: #856404;
    }
    .page-header {
        background: linear-gradient(135deg, #1B6B93, #4FC0D0);
        color: white; padding: 1.5rem 2rem; border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .page-header h2 { color: white !important; margin: 0; }
    .page-header p { color: rgba(255,255,255,0.9); margin: 0.3rem 0 0; }
    .stButton>button { border-radius: 8px; font-weight: 600; transition: all 0.3s ease; }
    .disclaimer {
        background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px;
        padding: 1rem; margin-top: 2rem; font-size: 0.85rem; color: #6c757d;
    }
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ── Initialize database ────────────────────────────────────────────────────
if "db_initialized" not in st.session_state:
    init_db()
    st.session_state.db_initialized = True

# ── Session state defaults ──────────────────────────────────────────────────
_defaults = {
    "current_patient_id": None,
    "current_visit_id": None,
    "current_prediction_id": None,
    "chat_history": [],
    "analysis_images": [],
}
for key, val in _defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Sidebar navigation ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        f"""
        <div style='text-align:center; padding: 1rem 0;'>
            <h2 style='color:white; margin:0;'>🔬 {APP_TITLE}</h2>
            <p style='color:#a0d8ef; font-size:0.8rem; margin:0.3rem 0 0;'>{APP_TAGLINE}</p>
            <p style='color:#88c8d8; font-size:0.7rem;'>v{VERSION}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")

    try:
        from streamlit_option_menu import option_menu

        selected = option_menu(
            menu_title=None,
            options=[
                "Dashboard",
                "Patient Management",
                "New Skin Analysis",
                "Tamil Voice Assistant",
                "Multimodal AI Results",
                "Explainable AI",
                "Disease Progression",
                "Treatment Response",
                "Dermatologist Assistant",
                "Doctor Directory",
                "Reports & Export",
                "Model Evaluation",
                "Settings",
            ],
            icons=[
                "house-fill",
                "people-fill",
                "camera-fill",
                "mic-fill",
                "cpu-fill",
                "lightbulb-fill",
                "graph-up",
                "clipboard2-pulse-fill",
                "chat-dots-fill",
                "geo-alt-fill",
                "file-earmark-pdf-fill",
                "bar-chart-line-fill",
                "gear-fill",
            ],
            default_index=0,
            styles={
                "container": {"padding": "0!important", "background-color": "transparent"},
                "icon": {"color": "#a0d8ef", "font-size": "16px"},
                "nav-link": {
                    "font-size": "14px",
                    "text-align": "left",
                    "margin": "2px 0",
                    "padding": "8px 12px",
                    "color": "#d0e8f0",
                    "border-radius": "8px",
                },
                "nav-link-selected": {
                    "background-color": "#4FC0D0",
                    "color": "white",
                    "font-weight": "600",
                },
            },
        )
    except ImportError:
        st.warning("Install `streamlit-option-menu` for the sidebar menu.")
        selected = st.selectbox(
            "Navigation",
            [
                "Dashboard",
                "Patient Management",
                "New Skin Analysis",
                "Tamil Voice Assistant",
                "Multimodal AI Results",
                "Explainable AI",
                "Disease Progression",
                "Treatment Response",
                "Dermatologist Assistant",
                "Doctor Directory",
                "Reports & Export",
                "Model Evaluation",
                "Settings",
            ],
        )

    st.markdown("---")
    if DEMO_MODE:
        st.markdown(
            "<div style='text-align:center;'><span class='badge badge-demo'>⚠️ DEMO MODE</span></div>",
            unsafe_allow_html=True,
        )
    st.markdown(
        "<p style='text-align:center; color:#88c8d8; font-size:0.7rem; margin-top:1rem;'>"
        "© 2025 DermaFusion AI<br>Research Prototype</p>",
        unsafe_allow_html=True,
    )

# ── Demo mode banner ────────────────────────────────────────────────────────
if DEMO_MODE:
    st.markdown(
        '<div class="demo-banner">'
        "⚠️ DEMO MODE — Synthetic data and demonstration models are in use. "
        "Results are <b>not</b> clinically validated.</div>",
        unsafe_allow_html=True,
    )

# ── Route to selected page ─────────────────────────────────────────────────
if selected == "Dashboard":
    from pages.p01_Dashboard import render_page
elif selected == "Patient Management":
    from pages.p02_Patient_Management import render_page
elif selected == "New Skin Analysis":
    from pages.p03_Skin_Analysis import render_page
elif selected == "Tamil Voice Assistant":
    from pages.p04_Tamil_Voice_Assistant import render_page
elif selected == "Multimodal AI Results":
    from pages.p05_AI_Results import render_page
elif selected == "Explainable AI":
    from pages.p06_Explainable_AI import render_page
elif selected == "Disease Progression":
    from pages.p07_Disease_Progression import render_page
elif selected == "Treatment Response":
    from pages.p08_Treatment_Response import render_page
elif selected == "Dermatologist Assistant":
    from pages.p09_Dermatologist_Assistant import render_page
elif selected == "Doctor Directory":
    from pages.p10_Doctor_Directory import render_page
elif selected == "Reports & Export":
    from pages.p11_Reports import render_page
elif selected == "Model Evaluation":
    from pages.p12_Model_Evaluation import render_page
elif selected == "Settings":
    from pages.p13_Settings import render_page
else:
    from pages.p01_Dashboard import render_page

render_page()

# ── Footer disclaimer ──────────────────────────────────────────────────────
st.markdown(
    '<div class="disclaimer">'
    "<strong>⚕️ Medical Disclaimer:</strong> DermaFusion AI is a research prototype for "
    "decision-support purposes only. It does <b>not</b> provide medical diagnosis, treatment "
    "advice, or clinical recommendations. All AI-generated outputs must be reviewed by a "
    "qualified healthcare professional. Never disregard professional medical advice based on "
    "information from this application.</div>",
    unsafe_allow_html=True,
)

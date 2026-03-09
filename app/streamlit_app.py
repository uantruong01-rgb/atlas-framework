"""
ATLAS Framework - Main Streamlit Application
Run: streamlit run app/streamlit_app.py
"""

import streamlit as st
from pathlib import Path
import sys

# Add root to Python path for imports
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config import config

# -- Page configuration -------------------------------------------------
st.set_page_config(
    page_title="ATLAS | SAP BTP Test Automation",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -- Custom CSS ---------------------------------------------------------
st.markdown("""
<style>
    div[data-testid="metric-container"] {
        background-color: #f0f7ff;
        border: 1px solid #1565c0;
        border-radius: 8px;
        padding: 12px;
    }
    .stButton > button {
        background-color: #1565c0;
        color: white;
        border-radius: 6px;
        border: none;
        padding: 8px 20px;
    }
    .stButton > button:hover {
        background-color: #0d47a1;
    }
    .badge-ok    { background:#e8f5e9; color:#2e7d32;
                   padding:3px 10px; border-radius:12px;
                   font-size:13px; font-weight:600; }
    .badge-warn  { background:#fff3e0; color:#e65100;
                   padding:3px 10px; border-radius:12px;
                   font-size:13px; font-weight:600; }
    .badge-error { background:#ffebee; color:#c62828;
                   padding:3px 10px; border-radius:12px;
                   font-size:13px; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# -- Sidebar ------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 10px 0 5px 0;">
        <span style="font-size:36px">🤖</span>
        <div style="font-size:22px; font-weight:900; color:#1565c0; letter-spacing:3px;">ATLAS</div>
        <div style="font-size:9px; color:#0d9e6e; letter-spacing:1.5px;">AUTOMATED TESTING & LEARNING AGENT SYSTEM</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    # System status
    st.subheader("⚡ System Status")

    validation = config.validate()
    sap_ok   = validation.get("SAP_BTP_BASE_URL", False)
    groq_ok  = validation.get("GROQ_API_KEY", False)
    creds_ok = all(
        validation.get(f"{r.upper()}_USERNAME", False)
        for r in config.all_roles
    )

    col1, col2 = st.columns(2)
    with col1:
        st.success("SAP ✓") if sap_ok  else st.error("SAP ✗")
        st.success("AI ✓")  if groq_ok else st.error("AI ✗")
    with col2:
        st.success("Users ✓") if creds_ok else st.warning("Users !")

    st.divider()

    st.caption(f"🌐 Env: `{config.test_environment.upper()}`")
    st.caption(f"🤖 LLM: `{config.primary_llm_provider}`")
    st.caption(f"🖥️ Headless: `{config.is_headless}`")

    st.divider()
    st.caption("ATLAS v1.0.0 | Laidon Consulting")


# -- Main Page ----------------------------------------------------------
st.title("🤖 ATLAS Framework")
st.markdown("**AI-Powered Playwright Test Automation for SAP BTP**")
st.divider()

# Quick stats
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📁 Projects", "0")
with col2:
    st.metric("📋 Test Cases", "0")
with col3:
    st.metric("✅ Passed", "0")
with col4:
    st.metric("❌ Failed", "0")

st.divider()

# Workflow overview
st.subheader("🔄 Workflow")

steps = [
    ("1️⃣", "Projects",  "Create and manage test projects",       "📁"),
    ("2️⃣", "Input",     "Enter test scenario",                   "📝"),
    ("3️⃣", "Generate",  "AI generates Playwright code",          "🤖"),
    ("4️⃣", "Review",    "Review and approve generated code",     "👀"),
    ("5️⃣", "Run",       "Execute tests and view reports",        "▶️"),
]

cols = st.columns(5)
for i, (num, name, desc, icon) in enumerate(steps):
    with cols[i]:
        st.markdown(f"""
        <div style="
            text-align:center;
            padding:16px 8px;
            background:linear-gradient(135deg,#f0f7ff,#f0fff8);
            border-radius:10px;
            border:1px solid #1565c0;
            height:130px;
        ">
            <div style="font-size:28px">{icon}</div>
            <div style="font-weight:700;color:#1565c0;
                        margin:6px 0 4px">{name}</div>
            <div style="font-size:12px;color:#555">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

st.divider()

# Configuration status
st.subheader("⚙️ Configuration Status")

tab1, tab2, tab3 = st.tabs(["SAP & Users", "AI Providers", "Playwright"])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**SAP BTP**")
        for key in ["SAP_BTP_BASE_URL", "SAP_IDP_URL"]:
            ok = validation.get(key, False)
            st.markdown(f"{'✅' if ok else '❌'} `{key}`")

    with col2:
        st.markdown("**User Credentials**")
        for role in config.all_roles:
            prefix = role.upper()
            ok = validation.get(f"{prefix}_USERNAME", False) and \
                 validation.get(f"{prefix}_PASSWORD", False)
            st.markdown(f"{'✅' if ok else '❌'} `{role.capitalize()}`")

with tab2:
    providers = {
        "Groq (Primary)": "GROQ_API_KEY",
        "Google Gemini":  "GEMINI_API_KEY",
        "OpenRouter":     "OPENROUTER_API_KEY",
    }
    for name, key in providers.items():
        ok   = validation.get(key, False)
        note = "" if ok else " *(not configured)*"
        st.markdown(f"{'✅' if ok else '⚠️'} **{name}**{note}")

    st.info("💡 Ollama (local) requires no API key -- install from https://ollama.com for offline use")

with tab3:
    st.markdown(f"- **Headless mode:** `{config.is_headless}`")
    st.markdown(f"- **Slow motion:** `{config.slow_mo}ms`")
    st.markdown(f"- **Default timeout:** `{config.default_timeout}ms`")
    st.info("💡 Set `PLAYWRIGHT_HEADLESS=false` in .env to see the browser running live")

st.divider()

# Getting started guide
with st.expander("🚀 Getting Started", expanded=not sap_ok):
    st.markdown("""
**Step 1:** Fill in your `.env` file
```
SAP_BTP_BASE_URL=https://your-app.cfapps.region.hana.ondemand.com
SAP_IDP_URL=https://your-account.authentication.region.hana.ondemand.com
GROQ_API_KEY=gsk_...
```

**Step 2:** Fill in credentials for all 4 roles
```
REQUESTOR_USERNAME=...
APPROVER_USERNAME=...
STEWARD_USERNAME=...
ADMIN_USERNAME=...
```

**Step 3:** Go to **Projects** to create your first project
    """)

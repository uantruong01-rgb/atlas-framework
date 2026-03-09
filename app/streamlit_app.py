"""
SAP BTP Test Hub - Main Streamlit App
Chạy: streamlit run app/streamlit_app.py
"""

import streamlit as st
from pathlib import Path
import sys

# Thêm root vào Python path để import config, agents...
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config import config

# ── Cấu hình trang ─────────────────────────────────────────
st.set_page_config(
    page_title="SAP BTP Test Hub",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS tùy chỉnh ──────────────────────────────────────────
st.markdown("""
<style>
    /* Sidebar */
    .css-1d391kg { background-color: #003D8F; }

    /* Metric cards */
    div[data-testid="metric-container"] {
        background-color: #f0f4ff;
        border: 1px solid #0070F2;
        border-radius: 8px;
        padding: 12px;
    }

    /* Buttons */
    .stButton > button {
        background-color: #0070F2;
        color: white;
        border-radius: 6px;
        border: none;
        padding: 8px 20px;
    }
    .stButton > button:hover {
        background-color: #003D8F;
    }

    /* Status badges */
    .badge-ok      { background:#e8f5e9; color:#2e7d32;
                     padding:3px 10px; border-radius:12px;
                     font-size:13px; font-weight:600; }
    .badge-warn    { background:#fff3e0; color:#e65100;
                     padding:3px 10px; border-radius:12px;
                     font-size:13px; font-weight:600; }
    .badge-error   { background:#ffebee; color:#c62828;
                     padding:3px 10px; border-radius:12px;
                     font-size:13px; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ────────────────────────────────────────────────
with st.sidebar:
    st.image("https://www.sap.com/dam/application/shared/logos/sap-logo-svg.svg",
             width=80)
    st.title("SAP BTP Test Hub")
    st.caption("AI-Powered Test Automation")
    st.divider()

    # Trạng thái hệ thống
    st.subheader("⚡ System Status")

    # Kiểm tra config
    validation = config.validate()
    sap_ok      = validation.get("SAP_BTP_BASE_URL", False)
    groq_ok     = validation.get("GROQ_API_KEY", False)
    creds_ok    = all(
        validation.get(f"{r.upper()}_USERNAME", False)
        for r in config.all_roles
    )

    col1, col2 = st.columns(2)
    with col1:
        if sap_ok:
            st.success("SAP ✓")
        else:
            st.error("SAP ✗")
        if groq_ok:
            st.success("AI ✓")
        else:
            st.error("AI ✗")
    with col2:
        if creds_ok:
            st.success("Users ✓")
        else:
            st.warning("Users !")

    st.divider()

    # Environment info
    st.caption(f"🌍 Env: `{config.test_environment.upper()}`")
    st.caption(f"🤖 LLM: `{config.primary_llm_provider}`")
    st.caption(f"🖥️ Headless: `{config.is_headless}`")

    st.divider()
    st.caption("v1.0.0 | Phase 1")


# ── Main Page ──────────────────────────────────────────────
st.title("🧪 SAP BTP Test Hub")
st.markdown("**AI-Powered Playwright Test Automation**")
st.divider()

# Quick stats
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📁 Projects", "0", help="Số dự án đã tạo")
with col2:
    st.metric("📋 Test Cases", "0", help="Tổng số test cases")
with col3:
    st.metric("✅ Passed", "0", help="Test cases đã pass")
with col4:
    st.metric("❌ Failed", "0", help="Test cases đã fail")

st.divider()

# Workflow overview
st.subheader("🔄 Workflow")

steps = [
    ("1️⃣", "Projects",   "Tạo và quản lý dự án test",          "📁"),
    ("2️⃣", "Input",      "Nhập kịch bản test",                  "📝"),
    ("3️⃣", "Generate",   "AI tự động sinh Playwright code",     "🤖"),
    ("4️⃣", "Review",     "Review và approve code",              "👀"),
    ("5️⃣", "Run",        "Chạy test và xem báo cáo",            "▶️"),
]

cols = st.columns(5)
for i, (num, name, desc, icon) in enumerate(steps):
    with cols[i]:
        st.markdown(f"""
        <div style="
            text-align:center;
            padding:16px 8px;
            background:#f0f4ff;
            border-radius:10px;
            border:1px solid #0070F2;
            height:130px;
        ">
            <div style="font-size:28px">{icon}</div>
            <div style="font-weight:700;color:#003D8F;
                        margin:6px 0 4px">{name}</div>
            <div style="font-size:12px;color:#666">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

st.divider()

# Config status chi tiết
st.subheader("⚙️ Configuration Status")

tab1, tab2, tab3 = st.tabs(["SAP & Users", "AI Providers", "Playwright"])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**SAP BTP**")
        for key in ["SAP_BTP_BASE_URL", "SAP_IDP_URL"]:
            ok = validation.get(key, False)
            icon = "✅" if ok else "❌"
            st.markdown(f"{icon} `{key}`")

    with col2:
        st.markdown("**User Credentials**")
        for role in config.all_roles:
            prefix = role.upper()
            u_ok = validation.get(f"{prefix}_USERNAME", False)
            p_ok = validation.get(f"{prefix}_PASSWORD", False)
            ok   = u_ok and p_ok
            icon = "✅" if ok else "❌"
            st.markdown(f"{icon} `{role.capitalize()}`")

with tab2:
    providers = {
        "Groq (Primary)":       "GROQ_API_KEY",
        "Google Gemini":        "GEMINI_API_KEY",
        "OpenRouter":           "OPENROUTER_API_KEY",
    }
    for name, key in providers.items():
        ok   = validation.get(key, False)
        icon = "✅" if ok else "⚠️"
        note = "" if ok else " *(chưa cấu hình)*"
        st.markdown(f"{icon} **{name}**{note}")

    st.info(
        "💡 Ollama (local) không cần API key — "
        "cài từ https://ollama.com nếu muốn dùng offline"
    )

with tab3:
    st.markdown(f"- **Headless mode:** `{config.is_headless}`")
    st.markdown(f"- **Slow motion:** `{config.slow_mo}ms`")
    st.markdown(f"- **Default timeout:** `{config.default_timeout}ms`")
    st.info(
        "💡 Đặt `PLAYWRIGHT_HEADLESS=false` trong .env "
        "để thấy browser chạy trực tiếp"
    )

st.divider()

# Getting started guide
with st.expander("🚀 Hướng dẫn bắt đầu", expanded=not sap_ok):
    st.markdown("""
    **Bước 1:** Điền thông tin vào file `.env`
```
    SAP_BTP_BASE_URL=https://your-app.cfapps.region.hana.ondemand.com
    SAP_IDP_URL=https://your-account.authentication.region.hana.ondemand.com
    GROQ_API_KEY=gsk_...
```

    **Bước 2:** Điền credentials 4 roles
```
    REQUESTOR_USERNAME=...
    APPROVER_USERNAME=...
    STEWARD_USERNAME=...
    ADMIN_USERNAME=...
```

    **Bước 3:** Vào trang **Projects** để tạo dự án đầu tiên
    """)
"""
Page 1: Quản lý Dự án
"""
import streamlit as st
import json
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config

st.set_page_config(page_title="Projects | SAP Test Hub",
                   page_icon="📁", layout="wide")

st.title("📁 Projects")
st.caption("Tạo và quản lý các dự án kiểm thử Playwright")
st.divider()

# ── Load danh sách projects ────────────────────────────────
def load_projects() -> list:
    index_file = config.projects_dir / "index.json"
    if not index_file.exists():
        return []
    with open(index_file, "r", encoding="utf-8") as f:
        return json.load(f)

def save_projects(projects: list):
    index_file = config.projects_dir / "index.json"
    with open(index_file, "w", encoding="utf-8") as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)

# ── Tạo project mới ────────────────────────────────────────
with st.expander("➕ Tạo dự án mới", expanded=True):
    with st.form("new_project_form"):
        col1, col2 = st.columns(2)
        with col1:
            proj_name = st.text_input(
                "Tên dự án *",
                placeholder="VD: SAP Access Management Sprint 3"
            )
            proj_desc = st.text_area(
                "Mô tả",
                placeholder="Mô tả ngắn về dự án...",
                height=80
            )
        with col2:
            proj_env = st.selectbox(
                "Môi trường",
                ["dev", "staging", "prod"]
            )
            active_roles = st.multiselect(
                "Roles sẽ test",
                config.all_roles,
                default=config.all_roles
            )

        submitted = st.form_submit_button(
            "🚀 Tạo dự án", use_container_width=True
        )

        if submitted:
            if not proj_name.strip():
                st.error("Vui lòng nhập tên dự án!")
            else:
                # Tạo project ID từ tên
                proj_id = proj_name.lower().strip()
                proj_id = "".join(
                    c if c.isalnum() else "-"
                    for c in proj_id
                ).strip("-")

                new_project = {
                    "id":           proj_id,
                    "name":         proj_name.strip(),
                    "description":  proj_desc.strip(),
                    "environment":  proj_env,
                    "roles":        active_roles,
                    "created_at":   datetime.now().isoformat(),
                    "status":       "active",
                    "test_cases":   [],
                }

                # Tạo thư mục project
                proj_dir = config.projects_dir / proj_id
                proj_dir.mkdir(exist_ok=True)

                # Lưu vào index
                projects = load_projects()
                if any(p["id"] == proj_id for p in projects):
                    st.error(f"Dự án '{proj_id}' đã tồn tại!")
                else:
                    projects.append(new_project)
                    save_projects(projects)
                    st.success(f"✅ Đã tạo dự án: **{proj_name}**")
                    st.rerun()

# ── Danh sách projects ─────────────────────────────────────
st.subheader("📋 Danh sách dự án")
projects = load_projects()

if not projects:
    st.info("Chưa có dự án nào. Hãy tạo dự án đầu tiên ở trên!")
else:
    for proj in projects:
        with st.container():
            col1, col2, col3, col4 = st.columns([4, 2, 2, 2])
            with col1:
                st.markdown(f"**{proj['name']}**")
                st.caption(proj.get("description", ""))
            with col2:
                st.markdown(f"🌍 `{proj['environment'].upper()}`")
                roles_str = ", ".join(proj.get("roles", []))
                st.caption(f"Roles: {roles_str}")
            with col3:
                tc_count = len(proj.get("test_cases", []))
                st.metric("Test Cases", tc_count)
            with col4:
                created = proj.get("created_at", "")[:10]
                st.caption(f"Tạo: {created}")
                if st.button("Mở", key=f"open_{proj['id']}"):
                    st.session_state["current_project"] = proj["id"]
                    st.success(f"Đã chọn: {proj['name']}")
            st.divider()
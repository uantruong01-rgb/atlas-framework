"""
ATLAS Framework - Page 1: Project Management
"""
import streamlit as st
import json
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config

st.set_page_config(page_title="Projects | ATLAS", page_icon="📁", layout="wide")

st.title("📁 Projects")
st.caption("Create and manage Playwright test projects")
st.divider()

# -- Load / Save projects -----------------------------------------------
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

# -- Create new project -------------------------------------------------
with st.expander("➕ Create New Project", expanded=True):
    with st.form("new_project_form"):
        col1, col2 = st.columns(2)
        with col1:
            proj_name = st.text_input(
                "Project Name *",
                placeholder="e.g. SAP Access Management Sprint 3"
            )
            proj_desc = st.text_area(
                "Description",
                placeholder="Short description of this project...",
                height=80
            )
        with col2:
            proj_env = st.selectbox("Environment", ["dev", "staging", "prod"])
            active_roles = st.multiselect(
                "Roles to test",
                config.all_roles,
                default=config.all_roles
            )

        submitted = st.form_submit_button("🚀 Create Project", use_container_width=True)

        if submitted:
            if not proj_name.strip():
                st.error("Please enter a project name!")
            else:
                proj_id = proj_name.lower().strip()
                proj_id = "".join(
                    c if c.isalnum() else "-" for c in proj_id
                ).strip("-")

                new_project = {
                    "id":          proj_id,
                    "name":        proj_name.strip(),
                    "description": proj_desc.strip(),
                    "environment": proj_env,
                    "roles":       active_roles,
                    "created_at":  datetime.now().isoformat(),
                    "status":      "active",
                    "test_cases":  [],
                }

                proj_dir = config.projects_dir / proj_id
                proj_dir.mkdir(exist_ok=True)

                projects = load_projects()
                if any(p["id"] == proj_id for p in projects):
                    st.error(f"Project '{proj_id}' already exists!")
                else:
                    projects.append(new_project)
                    save_projects(projects)
                    st.success(f"✅ Project created: **{proj_name}**")
                    st.rerun()

# -- Project list -------------------------------------------------------
st.subheader("📋 Project List")
projects = load_projects()

if not projects:
    st.info("No projects yet. Create your first project above!")
else:
    for proj in projects:
        with st.container():
            col1, col2, col3, col4 = st.columns([4, 2, 2, 2])
            with col1:
                st.markdown(f"**{proj['name']}**")
                st.caption(proj.get("description", ""))
            with col2:
                st.markdown(f"🌐 `{proj['environment'].upper()}`")
                st.caption(f"Roles: {', '.join(proj.get('roles', []))}")
            with col3:
                st.metric("Test Cases", len(proj.get("test_cases", [])))
            with col4:
                st.caption(f"Created: {proj.get('created_at', '')[:10]}")
                if st.button("Open", key=f"open_{proj['id']}"):
                    st.session_state["current_project"] = proj["id"]
                    st.success(f"Selected: {proj['name']}")
            st.divider()

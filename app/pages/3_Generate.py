"""
ATLAS Framework - Page 3: Generate Test
Input description -> AI generates code -> Review -> Run
"""
import streamlit as st
import asyncio
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config
from agents.test_generator import generate_test

st.set_page_config(page_title="Generate | ATLAS", page_icon="🤖", layout="wide")

st.title("🤖 Generate Test with AI")
st.caption("Describe your test scenario in Vietnamese or English — AI will generate Playwright code automatically")

# -- Session state init -------------------------------------------------
if "gen_result"  not in st.session_state: st.session_state.gen_result  = None
if "gen_running" not in st.session_state: st.session_state.gen_running = False
if "run_output"  not in st.session_state: st.session_state.run_output  = ""
if "run_running" not in st.session_state: st.session_state.run_running = False
if "saved_path"  not in st.session_state: st.session_state.saved_path  = None

# -- SECTION 1: Input ---------------------------------------------------
st.subheader("📝 Test Scenario Description")

with st.expander("💡 View Example Description", expanded=False):
    st.code("""Requestor logs into SimpleMDG. Click Application to enter the main app.
Wait for Welcome text to appear. Click My Request menu.
Enter CR0000015077 into the search field. Click action button (...) at end of row.
Select Copy request from dropdown. Verify form has these fields:
Description, Priority, Reason, Other reason.""", language="text")

col_input, col_config = st.columns([3, 1])

with col_input:
    description = st.text_area(
        "Test scenario description",
        height=180,
        placeholder="Example: Requestor logs in, goes to My Request, searches for CR0000015077, copies the request...",
        key="description_input",
    )

with col_config:
    test_id = st.text_input(
        "Test ID",
        value=f"TC_{datetime.now().strftime('%H%M%S')}",
        help="Unique ID for this test",
    )
    st.caption("**AI Provider**")
    st.info(f"🤖 {config.primary_llm_provider.upper()}\n\n`{config.get_llm_config(config.primary_llm_provider)['model']}`")

# -- Generate Button ----------------------------------------------------
btn_generate = st.button(
    "⚡ Generate Test Code",
    type="primary",
    disabled=not description.strip() or st.session_state.gen_running,
    use_container_width=True,
)

# -- SECTION 2: Agent Progress ------------------------------------------
if btn_generate and description.strip():
    st.session_state.gen_result  = None
    st.session_state.saved_path  = None
    st.session_state.run_output  = ""
    st.session_state.gen_running = True

    st.subheader("🔄 Agent Pipeline")

    prog_cols   = st.columns(4)
    agent_names = ["BA Agent", "SAP Expert", "Developer", "QA Reviewer"]
    agent_icons = ["📋", "🔍", "💻", "✅"]
    agent_descs = [
        "Analyze → JSON steps",
        "Map selectors",
        "Generate Python code",
        "Review & fix",
    ]

    placeholders = []
    for i, col in enumerate(prog_cols):
        with col:
            ph = st.empty()
            ph.info(f"{agent_icons[i]} **{agent_names[i]}**\n\n_{agent_descs[i]}_\n\n⏳ Waiting...")
            placeholders.append(ph)

    progress_bar = st.progress(0, text="Starting...")

    def on_progress(step: int, message: str):
        progress_bar.progress(step / 4, text=message)
        for i in range(step):
            placeholders[i].success(
                f"{agent_icons[i]} **{agent_names[i]}**\n\n_{agent_descs[i]}_\n\n✅ Done"
            )
        if step < 4:
            placeholders[step].warning(
                f"{agent_icons[step]} **{agent_names[step]}**\n\n_{agent_descs[step]}_\n\n🔄 Running..."
            )

    with st.spinner("AI is working..."):
        result = asyncio.run(
            generate_test(
                description=description,
                test_id=test_id,
                on_progress=on_progress,
            )
        )

    progress_bar.progress(1.0, text="Complete!")
    for i in range(4):
        placeholders[i].success(
            f"{agent_icons[i]} **{agent_names[i]}**\n\n_{agent_descs[i]}_\n\n✅ Done"
        )

    st.session_state.gen_result  = result
    st.session_state.gen_running = False

    if result["success"]:
        st.success("🎉 Code generated successfully!")
    else:
        st.error(f"❌ Generation failed: {result['error']}")

# -- SECTION 3: Results -------------------------------------------------
if st.session_state.gen_result and st.session_state.gen_result["success"]:
    result = st.session_state.gen_result

    st.divider()
    st.subheader("📊 Generation Results")

    tab_steps, tab_code, tab_selectors = st.tabs([
        f"📋 Steps ({len(result['steps'])})",
        "💻 Generated Code",
        "🔍 Selectors",
    ])

    with tab_steps:
        for step in result["steps"]:
            action_icons = {
                "navigate": "🌐", "click": "🖱️", "fill": "⌨️",
                "search": "🔍", "wait": "⏳", "verify": "✅", "select": "📂",
            }
            icon = action_icons.get(step.get("action", ""), "▶️")
            with st.container():
                c1, c2, c3 = st.columns([1, 2, 4])
                c1.markdown(f"**Step {step['step_id']}**")
                c2.markdown(f"{icon} `{step.get('action', '').upper()}`")
                c3.markdown(step.get("description", ""))

    with tab_code:
        code = result["code_final"]
        col_copy, col_lines = st.columns([3, 1])
        col_lines.metric("Lines", len(code.splitlines()))
        st.code(code, language="python", line_numbers=True)

        st.divider()
        col_save, col_run, col_download = st.columns(3)

        with col_save:
            if st.button("💾 Save Test File", use_container_width=True):
                save_dir = config.projects_dir / "generated"
                save_dir.mkdir(parents=True, exist_ok=True)
                filename  = f"test_{test_id.lower()}.py"
                save_path = save_dir / filename

                # Ensure correct sys.path depth for generated files
                fixed_code = re.sub(
                    r"sys\.path\.insert\(0,\s*str\(Path\(__file__\)(?:\.parent)+\)\)",
                    "sys.path.insert(0, str(Path(__file__).parent.parent.parent))",
                    code
                )
                save_path.write_text(fixed_code, encoding="utf-8")
                st.session_state.saved_path = save_path
                st.success(f"✅ Saved: `{save_path}`")
                st.rerun()

        with col_run:
            if st.button(
                "▶️ Run Test",
                type="primary",
                use_container_width=True,
                disabled=st.session_state.saved_path is None,
            ):
                st.session_state.run_running = True
                st.rerun()

        with col_download:
            st.download_button(
                "⬇️ Download .py",
                data=code,
                file_name=f"test_{test_id.lower()}.py",
                mime="text/plain",
                use_container_width=True,
            )

        if st.session_state.saved_path is None:
            st.caption("💡 Click **Save Test File** first, then **Run Test**")

    with tab_selectors:
        for step in result["steps_with_selectors"]:
            sel = step.get("selector")
            if sel:
                st.markdown(f"**Step {step['step_id']}** — {step.get('description', '')}")
                st.code(sel, language="css")

# -- SECTION 4: Run Output ----------------------------------------------
if st.session_state.run_running and st.session_state.saved_path:
    st.divider()
    st.subheader("▶️ Test Execution")

    saved_path       = st.session_state.saved_path
    output_placeholder = st.empty()
    output_placeholder.info("🚀 Starting test...")

    with st.spinner(f"Running `{saved_path.name}`..."):
        try:
            proc = subprocess.run(
                [sys.executable, str(saved_path)],
                capture_output=True,
                text=True,
                cwd=str(config.projects_dir.parent),
                timeout=300,
            )
            output = proc.stdout + proc.stderr
            st.session_state.run_output  = output
            st.session_state.run_running = False

            if proc.returncode == 0:
                output_placeholder.success("✅ Test PASSED!")
            else:
                output_placeholder.error("❌ Test FAILED!")

        except subprocess.TimeoutExpired:
            st.session_state.run_running = False
            output_placeholder.error("⏰ Test timeout (5 minutes)")
        except Exception as e:
            st.session_state.run_running = False
            output_placeholder.error(f"❌ Error: {e}")

    st.rerun()

if st.session_state.run_output:
    result_icon = "✅" if "PASSED" in st.session_state.run_output else "🔄"
    with st.expander(f"{result_icon} Execution Log", expanded=True):
        st.code(st.session_state.run_output, language="log")

    screenshots = list(config.screenshots_dir.glob("*.png"))
    if screenshots:
        st.subheader("📸 Screenshots")
        screenshots.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        cols = st.columns(3)
        for i, shot in enumerate(screenshots[:6]):
            with cols[i % 3]:
                st.image(str(shot), caption=shot.stem, use_container_width=True)

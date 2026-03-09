"""
ATLAS Framework - Page 5: Run Tests & Results
Select tests -> run -> view results in real time -> export report.
"""
import streamlit as st
import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from core.test_runner import TestRunner, TestResult
from config import config

st.set_page_config(page_title="Run Tests | ATLAS", page_icon="▶️", layout="wide")
st.title("▶️ Run Tests")

runner = TestRunner()
tests  = runner.list_tests()

# -- Session state ------------------------------------------------------
if "run_results" not in st.session_state: st.session_state.run_results = []
if "is_running"  not in st.session_state: st.session_state.is_running  = False
if "run_log"     not in st.session_state: st.session_state.run_log     = []

# -- SECTION 1: Select Tests --------------------------------------------
st.subheader("🗂️ Select Tests to Run")

if not tests:
    st.warning("No tests found. Go to **Generate** to create tests first.")
    st.stop()

quick_run = st.session_state.pop("quick_run", None)

col_select, col_options = st.columns([3, 1])

with col_select:
    filenames = [t["filename"] for t in tests]
    selected = st.multiselect(
        "Select test files",
        options=filenames,
        default=[quick_run] if quick_run and quick_run in filenames else filenames,
        format_func=lambda x: x.replace("test_", "").replace(".py", "").upper(),
    )

with col_options:
    headless         = st.toggle("Headless mode", value=False, help="Hide browser window during run")
    show_screenshots = st.toggle("Show screenshots", value=True)

# -- Run Buttons --------------------------------------------------------
col_run, col_clear = st.columns([3, 1])

btn_run = col_run.button(
    f"⚡ Run {len(selected)} Test(s)",
    type="primary",
    disabled=not selected or st.session_state.is_running,
    use_container_width=True,
)
if col_clear.button("🗑️ Clear Results", use_container_width=True):
    st.session_state.run_results = []
    st.session_state.run_log     = []
    st.rerun()

# -- SECTION 2: Run -----------------------------------------------------
if btn_run and selected:
    st.session_state.is_running  = True
    st.session_state.run_results = []
    st.session_state.run_log     = []

    st.divider()
    st.subheader("🔄 Running Tests...")

    progress_bar = st.progress(0)
    status_text  = st.empty()
    log_placeholder = st.empty()
    log_lines = []

    def on_output(line: str):
        log_lines.append(line)
        log_placeholder.code("\n".join(log_lines[-30:]), language="log")

    all_results = []

    for i, filename in enumerate(selected):
        test_display = filename.replace("test_", "").replace(".py", "").upper()
        status_text.info(f"🔄 Running {i+1}/{len(selected)}: **{test_display}**")
        progress_bar.progress(i / len(selected))

        log_lines.append(f"\n{'='*50}")
        log_lines.append(f"▶ START: {test_display}")
        log_lines.append(f"{'='*50}")

        result = runner.run_test(filename, on_output=on_output)
        all_results.append(result)

        icon = "✅" if result.passed else "❌"
        log_lines.append(f"\n{icon} {test_display}: {result.status.upper()} ({result.duration:.1f}s)")

    progress_bar.progress(1.0)
    passed  = sum(1 for r in all_results if r.passed)
    total   = len(all_results)
    overall = "✅ ALL PASSED" if passed == total else f"⚠️ {passed}/{total} PASSED"
    status_text.success(f"Done! {overall}")

    st.session_state.run_results = [r.to_dict() for r in all_results]
    st.session_state.run_log     = log_lines
    st.session_state.is_running  = False

    if show_screenshots:
        screenshots_taken = []
        for r in all_results:
            screenshots_taken.extend(r.screenshots)
        st.session_state["last_screenshots"] = [str(s) for s in screenshots_taken]

    st.rerun()

# -- SECTION 3: Results -------------------------------------------------
if st.session_state.run_results:
    st.divider()
    results = st.session_state.run_results

    st.subheader("📊 Results Summary")

    passed  = sum(1 for r in results if r["status"] == "passed")
    failed  = sum(1 for r in results if r["status"] == "failed")
    errored = sum(1 for r in results if r["status"] == "error")
    total   = len(results)
    avg_dur = sum(r["duration"] for r in results) / total if total else 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total",      total)
    col2.metric("✅ Passed",  passed)
    col3.metric("❌ Failed",  failed)
    col4.metric("⚠️ Error",   errored)
    col5.metric("⏱ Avg Time", f"{avg_dur:.1f}s")

    if total > 0:
        pass_rate = passed / total
        st.progress(pass_rate, text=f"Pass rate: {pass_rate*100:.0f}%")

    st.divider()
    st.subheader("📋 Test Details")

    for r in results:
        status_icon  = {"passed": "✅", "failed": "❌", "error": "⚠️", "pending": "⏳"}.get(r["status"], "❓")
        status_color = {"passed": "green", "failed": "red", "error": "orange"}.get(r["status"], "gray")

        with st.expander(
            f"{status_icon} `{r['test_id']}` — **{r['status'].upper()}** ({r['duration']}s)",
            expanded=(r["status"] != "passed"),
        ):
            col_a, col_b, col_c = st.columns(3)
            col_a.markdown(f"**File:** `{r['file']}`")
            col_b.markdown(f"**Status:** :{status_color}[{r['status'].upper()}]")
            col_c.markdown(f"**Duration:** {r['duration']}s")

            if r["output"]:
                st.code(r["output"][-2000:], language="log")

    if show_screenshots:
        screenshots = list(config.screenshots_dir.glob("*.png"))
        if screenshots:
            st.divider()
            st.subheader("📸 Screenshots")
            screenshots.sort(key=lambda x: x.stat().st_mtime)
            cols = st.columns(3)
            for i, shot in enumerate(screenshots):
                with cols[i % 3]:
                    st.image(str(shot), caption=shot.stem, use_container_width=True)

    st.divider()
    col_exp1, col_exp2 = st.columns(2)

    json_data = json.dumps(results, indent=2, ensure_ascii=False)
    col_exp1.download_button(
        "⬇️ Export JSON",
        data=json_data,
        file_name=f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json",
    )

    lines = [
        f"ATLAS Framework — Test Results {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "="*50
    ]
    for r in results:
        icon = "PASS" if r["status"] == "passed" else "FAIL"
        lines.append(f"[{icon}] {r['test_id']} ({r['duration']}s)")
    lines.append(f"\nTotal: {total} | Passed: {passed} | Failed: {failed + errored}")
    report_text = "\n".join(lines)

    col_exp2.download_button(
        "⬇️ Export TXT Report",
        data=report_text,
        file_name=f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        mime="text/plain",
    )

"""
Page 4 — Review Tests
Xem, edit, xóa các test đã generated.
"""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from core.test_runner import TestRunner

st.set_page_config(page_title="Review Tests", page_icon="📋", layout="wide")
st.title("📋 Review Tests")
st.caption("Xem và quản lý các test đã được AI sinh ra")

runner = TestRunner()
tests  = runner.list_tests()

if not tests:
    st.info("💡 Chưa có test nào. Vào trang **Generate** để tạo test mới.")
    st.stop()

st.metric("Total Tests", len(tests))
st.divider()

for test in tests:
    with st.expander(f"📄 `{test['filename']}` — {test['modified']}", expanded=False):
        col1, col2, col3 = st.columns([2, 1, 1])
        col1.markdown(f"**Test ID:** `{test['test_id']}`")
        col2.markdown(f"**Size:** {test['size']:,} bytes")

        # Xóa test
        if col3.button("🗑️ Delete", key=f"del_{test['filename']}"):
            if runner.delete_test(test['filename']):
                st.success(f"Deleted: {test['filename']}")
                st.rerun()

        # Xem code
        code = runner.get_test_code(test['filename'])
        st.code(code, language="python", line_numbers=True)

        # Run nhanh từ đây
        if st.button(f"▶️ Run {test['test_id']}", key=f"run_{test['filename']}", type="primary"):
            st.session_state["quick_run"] = test['filename']
            st.switch_page("pages/5_Run.py")
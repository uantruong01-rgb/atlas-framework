"""
ATLAS Framework - Page 2: Test Scenario Input
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config

st.set_page_config(page_title="Input | ATLAS", page_icon="📝", layout="wide")

st.title("📝 Input Test Scenario")
st.caption("Describe your test scenario in 3 ways: free text, Excel upload, or direct table entry. Vietnamese and English are both supported.")
st.divider()

# -- Select input method ------------------------------------------------
method = st.radio(
    "Select input method:",
    ["📄 Free Text", "📊 Upload Excel/CSV", "📋 Direct Table Entry"],
    horizontal=True
)
st.divider()

ROLES   = config.all_roles
ACTIONS = [
    "login", "navigate", "click", "fill_form",
    "select", "submit", "verify", "wait",
    "screenshot", "logout"
]

# -- Method A: Free Text ------------------------------------------------
if method == "📄 Free Text":
    st.subheader("📄 Describe Your Test Scenario")

    scenario_name = st.text_input(
        "Scenario Name *",
        placeholder="e.g. Full Approval Workflow"
    )

    scenario_text = st.text_area(
        "Scenario Description (Vietnamese or English) *",
        height=300,
        placeholder="""Example:
Requestor logs into SimpleMDG. Click Application to enter the main app.
Wait for Welcome text. Click My Request menu.
Enter CR0000015077 into the search field.
Click action button (...) at end of row.
Select Copy request from dropdown.
Verify form fields: Description, Priority, Reason, Other reason."""
    )

    if st.button("📤 Send to AI for Analysis", use_container_width=True):
        if not scenario_name or not scenario_text:
            st.error("Please fill in both the scenario name and description!")
        else:
            st.session_state["pending_scenario"] = {
                "method":  "text",
                "name":    scenario_name,
                "content": scenario_text,
            }
            st.success("✅ Scenario saved! Go to the **Generate** page for AI analysis.")

# -- Method B: Upload Excel ---------------------------------------------
elif method == "📊 Upload Excel/CSV":
    st.subheader("📊 Upload Excel/CSV File")

    with st.expander("📥 Download Sample Template"):
        template_df = pd.DataFrame({
            "Step":     [1, 2, 3],
            "Actor":    ["requestor", "requestor", "approver"],
            "Action":   ["login", "fill_form", "approve"],
            "Element":  ["Login Page", "Create Request Form", "Approval Queue"],
            "Input":    ["", "Title=Test Request, Priority=High", "Comment=Approved"],
            "Expected": ["Dashboard visible", "Status=Pending", "Status=Approved"],
            "Notes":    ["", "UI5 form", ""],
        })
        st.dataframe(template_df, use_container_width=True)
        csv_data = template_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download CSV Template",
            csv_data,
            "scenario_template.csv",
            "text/csv"
        )

    uploaded = st.file_uploader(
        "Upload Excel (.xlsx) or CSV (.csv)",
        type=["xlsx", "csv"]
    )

    if uploaded:
        try:
            if uploaded.name.endswith(".csv"):
                df = pd.read_csv(uploaded)
            else:
                df = pd.read_excel(uploaded)

            st.success(f"✅ Read {len(df)} steps from file")
            st.dataframe(df, use_container_width=True)

            scenario_name = st.text_input(
                "Scenario Name",
                value=uploaded.name.replace(".xlsx", "").replace(".csv", "")
            )

            if st.button("📤 Use This File", use_container_width=True):
                st.session_state["pending_scenario"] = {
                    "method":  "excel",
                    "name":    scenario_name,
                    "content": df.to_dict("records"),
                }
                st.success("✅ Saved! Go to **Generate** for AI processing.")

        except Exception as e:
            st.error(f"Error reading file: {e}")

# -- Method C: Direct Table Entry ---------------------------------------
else:
    st.subheader("📋 Direct Table Entry")

    scenario_name = st.text_input(
        "Scenario Name *",
        placeholder="e.g. TC001 - Full Approval Workflow"
    )

    if "table_data" not in st.session_state:
        st.session_state.table_data = pd.DataFrame({
            "Step":     [1, 2, 3, 4],
            "Actor":    ["requestor", "requestor", "approver", "requestor"],
            "Action":   ["login", "fill_form", "approve", "verify"],
            "Element":  ["Login Page", "Create Request Form", "Approval Queue", "Dashboard"],
            "Input":    ["", "Title=My Request", "Comment=OK", ""],
            "Expected": ["Dashboard", "Status=Pending", "Status=Approved", "Status=Approved"],
        })

    edited_df = st.data_editor(
        st.session_state.table_data,
        column_config={
            "Step":     st.column_config.NumberColumn("Step", min_value=1),
            "Actor":    st.column_config.SelectboxColumn("Actor",  options=ROLES),
            "Action":   st.column_config.SelectboxColumn("Action", options=ACTIONS),
            "Element":  st.column_config.TextColumn("Element/Page"),
            "Input":    st.column_config.TextColumn("Input Data"),
            "Expected": st.column_config.TextColumn("Expected Result"),
        },
        num_rows="dynamic",
        use_container_width=True
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("➕ Add Row", use_container_width=True):
            new_row = pd.DataFrame({
                "Step":     [len(edited_df) + 1],
                "Actor":    ["requestor"],
                "Action":   ["click"],
                "Element":  [""],
                "Input":    [""],
                "Expected": [""],
            })
            st.session_state.table_data = pd.concat(
                [edited_df, new_row], ignore_index=True
            )
            st.rerun()

    with col2:
        if st.button("📤 Use This Table", use_container_width=True):
            if not scenario_name:
                st.error("Please enter a scenario name!")
            else:
                st.session_state["pending_scenario"] = {
                    "method":  "table",
                    "name":    scenario_name,
                    "content": edited_df.to_dict("records"),
                }
                st.success("✅ Saved! Go to **Generate** for AI processing.")

# -- Pending scenario indicator -----------------------------------------
if "pending_scenario" in st.session_state:
    st.divider()
    sc = st.session_state["pending_scenario"]
    st.info(
        f"📌 Pending scenario: **{sc['name']}** "
        f"(input via {sc['method']}) → Go to **Generate**"
    )

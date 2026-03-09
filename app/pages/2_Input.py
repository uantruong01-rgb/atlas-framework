"""
Page 2: Nhập kịch bản test
"""
import streamlit as st
import pandas as pd
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from config import config

st.set_page_config(page_title="Input | SAP Test Hub",
                   page_icon="📝", layout="wide")

st.title("📝 Nhập Kịch bản Test")
st.caption("Mô tả kịch bản test theo 3 cách: text, Excel, hoặc bảng trực tiếp")
st.divider()

# ── Chọn phương thức nhập ──────────────────────────────────
method = st.radio(
    "Chọn cách nhập kịch bản:",
    ["📄 Text tự nhiên", "📊 Upload Excel/CSV", "📋 Nhập bảng trực tiếp"],
    horizontal=True
)
st.divider()

ROLES    = config.all_roles
ACTIONS  = [
    "login", "navigate", "click", "fill_form",
    "select", "submit", "verify", "wait",
    "screenshot", "logout"
]

# ── Cách A: Text tự nhiên ──────────────────────────────────
if method == "📄 Text tự nhiên":
    st.subheader("📄 Mô tả kịch bản bằng text")

    scenario_name = st.text_input(
        "Tên kịch bản *",
        placeholder="VD: Full Approval Workflow"
    )

    scenario_text = st.text_area(
        "Mô tả kịch bản (tiếng Việt hoặc tiếng Anh) *",
        height=300,
        placeholder="""VD:
Kịch bản: Requestor tạo yêu cầu và Approver phê duyệt

- Requestor đăng nhập vào hệ thống
- Chọn menu Tạo yêu cầu mới
- Điền tiêu đề: Truy cập báo cáo Q4, loại: Data Access, ưu tiên: High
- Nhấn Submit, kiểm tra thông báo thành công
- Approver đăng nhập, vào hàng chờ phê duyệt
- Tìm request vừa tạo, nhấn Approve
- Nhập comment: Đã xác nhận
- Requestor kiểm tra trạng thái = Approved"""
    )

    if st.button("📤 Gửi cho AI phân tích", use_container_width=True):
        if not scenario_name or not scenario_text:
            st.error("Vui lòng điền tên và nội dung kịch bản!")
        else:
            st.session_state["pending_scenario"] = {
                "method": "text",
                "name":   scenario_name,
                "content": scenario_text,
            }
            st.success("✅ Kịch bản đã được lưu! Vào trang **Generate** để AI phân tích.")

# ── Cách B: Upload Excel ───────────────────────────────────
elif method == "📊 Upload Excel/CSV":
    st.subheader("📊 Upload file Excel/CSV")

    # Hiển thị template
    with st.expander("📥 Tải template Excel mẫu"):
        template_df = pd.DataFrame({
            "Step":     [1, 2, 3],
            "Actor":    ["requestor", "requestor", "approver"],
            "Action":   ["login", "fill_form", "approve"],
            "Element":  ["Login Page", "Create Request Form", "Approval Queue"],
            "Input":    ["", "Title=Test Request, Priority=High", "Comment=Approved"],
            "Expected": ["Dashboard hiển thị", "Status=Pending", "Status=Approved"],
            "Notes":    ["", "UI5 form", ""],
        })
        st.dataframe(template_df, use_container_width=True)

        # Tạo file download
        csv_data = template_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download template CSV",
            csv_data,
            "scenario_template.csv",
            "text/csv"
        )

    uploaded = st.file_uploader(
        "Upload file Excel (.xlsx) hoặc CSV (.csv)",
        type=["xlsx", "csv"]
    )

    if uploaded:
        try:
            if uploaded.name.endswith(".csv"):
                df = pd.read_csv(uploaded)
            else:
                df = pd.read_excel(uploaded)

            st.success(f"✅ Đọc được {len(df)} bước từ file")
            st.dataframe(df, use_container_width=True)

            scenario_name = st.text_input(
                "Tên kịch bản",
                value=uploaded.name.replace(".xlsx","").replace(".csv","")
            )

            if st.button("📤 Dùng file này", use_container_width=True):
                st.session_state["pending_scenario"] = {
                    "method":  "excel",
                    "name":    scenario_name,
                    "content": df.to_dict("records"),
                }
                st.success("✅ Đã lưu! Vào trang **Generate** để AI xử lý.")

        except Exception as e:
            st.error(f"Lỗi đọc file: {e}")

# ── Cách C: Nhập bảng trực tiếp ───────────────────────────
else:
    st.subheader("📋 Nhập bảng trực tiếp")

    scenario_name = st.text_input(
        "Tên kịch bản *",
        placeholder="VD: TC001 - Full Approval Workflow"
    )

    # Template bảng mặc định
    if "table_data" not in st.session_state:
        st.session_state.table_data = pd.DataFrame({
            "Step":     [1, 2, 3, 4],
            "Actor":    ["requestor","requestor","approver","requestor"],
            "Action":   ["login","fill_form","approve","verify"],
            "Element":  ["Login Page","Create Request Form","Approval Queue","Dashboard"],
            "Input":    ["","Title=My Request","Comment=OK",""],
            "Expected": ["Dashboard","Status=Pending","Status=Approved","Status=Approved"],
        })

    edited_df = st.data_editor(
        st.session_state.table_data,
        column_config={
            "Step":     st.column_config.NumberColumn("Step", min_value=1),
            "Actor":    st.column_config.SelectboxColumn("Actor",   options=ROLES),
            "Action":   st.column_config.SelectboxColumn("Action",  options=ACTIONS),
            "Element":  st.column_config.TextColumn("Element/Page"),
            "Input":    st.column_config.TextColumn("Input Data"),
            "Expected": st.column_config.TextColumn("Expected Result"),
        },
        num_rows="dynamic",
        use_container_width=True
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("➕ Thêm dòng", use_container_width=True):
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
        if st.button("📤 Dùng bảng này", use_container_width=True):
            if not scenario_name:
                st.error("Vui lòng nhập tên kịch bản!")
            else:
                st.session_state["pending_scenario"] = {
                    "method":  "table",
                    "name":    scenario_name,
                    "content": edited_df.to_dict("records"),
                }
                st.success("✅ Đã lưu! Vào trang **Generate** để AI xử lý.")

# ── Hiển thị scenario đang chờ ────────────────────────────
if "pending_scenario" in st.session_state:
    st.divider()
    sc = st.session_state["pending_scenario"]
    st.info(
        f"📌 Kịch bản đang chờ xử lý: **{sc['name']}** "
        f"(nhập bằng {sc['method']}) → Vào trang **Generate**"
    )
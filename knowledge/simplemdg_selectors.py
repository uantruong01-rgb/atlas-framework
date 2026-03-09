"""
SimpleMDG - Confirmed Selectors
Tổng hợp tất cả selectors đã xác nhận từ UI inspection.
"""

# ── Trang chủ (index.html) ─────────────────────────────────
HOME = {
    "app_button":   'a[onclick="return newlogin();"]',
    "admin_button": 'a:has-text("Administration")',
}

# ── Main App (main/index.html) ─────────────────────────────
MAIN = {
    # Welcome text — dùng để xác nhận app đã load xong
    "welcome_text": '#__title3-inner',

    # Top navigation menu items
    "menu_dashboard":  'span.sapMITHTextContent:has-text("Dashboard")',
    "menu_my_request": 'span.sapMITHTextContent:has-text("My Request")',
    "menu_my_project": 'span.sapMITHTextContent:has-text("My Project")',
    "menu_master_data":'span.sapMITHTextContent:has-text("Master Data")',
}

# ── My Request Page ────────────────────────────────────────
MY_REQUEST = {
    # Search field
    "search_input":  '#__xmlview2--requestHistorySearchField-I',
    "search_button": '#__xmlview2--requestHistorySearchField-search',

    # Action button "..." ở cuối mỗi dòng
    # Dùng :has-text vì ID có thể thay đổi (__clone100, __clone101...)
    "action_button": 'bdi:has-text("...")',

    # Dropdown menu items
    "copy_request":  'div.sapUiMnuItmTxt:has-text("Copy request")',
    "new_request":   'button:has-text("New Request")',
}

# ── Copy Request Form ──────────────────────────────────────
# Fields xuất hiện sau khi click "Copy request"
COPY_REQUEST_FORM = {
    # Các field cần verify sau khi copy
    "description_field": 'input[placeholder*="Description"], '
                         'textarea[placeholder*="Description"]',
    "priority_field":    '[id*="priority"], [id*="Priority"]',
    "reason_field":      '[id*="reason"], [id*="Reason"]',
    "other_reason_field":'[id*="otherReason"], [id*="OtherReason"]',
}
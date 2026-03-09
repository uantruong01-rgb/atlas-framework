"""
SimpleMDG - Confirmed Selectors
All selectors verified from real UI inspection.
"""

# -- Home Page (index.html) -------------------------------------------
HOME = {
    "app_button":   'a[onclick="return newlogin();"]',
    "admin_button": 'a:has-text("Administration")',
}

# -- Main App (main/index.html) ----------------------------------------
MAIN = {
    # Welcome text -- used to confirm app has fully loaded
    "welcome_text": '#__title3-inner',

    # Top navigation menu items
    "menu_dashboard":   'span.sapMITHTextContent:has-text("Dashboard")',
    "menu_my_request":  'span.sapMITHTextContent:has-text("My Request")',
    "menu_my_project":  'span.sapMITHTextContent:has-text("My Project")',
    "menu_master_data": 'span.sapMITHTextContent:has-text("Master Data")',
}

# -- My Request Page ---------------------------------------------------
MY_REQUEST = {
    # Search field
    "search_input":  '#__xmlview2--requestHistorySearchField-I',
    "search_button": '#__xmlview2--requestHistorySearchField-search',

    # Action button "..." at end of each row
    # Use :has-text because IDs can change (__clone100, __clone101...)
    "action_button": 'bdi:has-text("...")',

    # Dropdown menu items
    "copy_request": 'div.sapUiMnuItmTxt:has-text("Copy request")',
    "new_request":  'button:has-text("New Request")',
}

# -- Copy Request Form -------------------------------------------------
# Fields that appear after clicking "Copy request"
COPY_REQUEST_FORM = {
    "description_field":  'textarea[id*="idRqDescInput"]',
    "priority_field":     'span[id*="idPriorityCombo-labelText"]',
    "reason_field":       'span[id*="idReasonCombo-labelText"]',
    "other_reason_field": 'textarea[id*="area0-inner"]',
}

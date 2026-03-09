"""
ATLAS Framework - RequestorPage
All Requestor actions on SimpleMDG.
"""
from playwright.async_api import Page
from loguru import logger
from .base_page import BasePage
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from config import config
from knowledge.simplemdg_selectors import HOME, MAIN, MY_REQUEST, COPY_REQUEST_FORM


class RequestorPage(BasePage):

    def __init__(self, page: Page):
        super().__init__(page, "requestor")

    # -- Step 1: Enter the Application ----------------------------------
    async def click_application(self):
        """
        Click the green 'Application' button on the home page.
        Waits for the main app to load by checking the Welcome text.
        """
        logger.info("[requestor] Clicking Application button...")
        await self.click(HOME["app_button"], "Application button")

        # Wait for main/index.html to load
        await self.page.wait_for_url("**/main/index.html**", timeout=30000)

        # SAP UI5 loads slowly -- wait for Welcome text
        logger.info("[requestor] Waiting for Welcome text (app load)...")
        welcome = await self.wait_for_text(
            MAIN["welcome_text"],
            timeout=60000   # SAP BTP can take up to 60 seconds
        )
        logger.success(f"[requestor] App loaded: '{welcome}'")
        await self.screenshot("01_main_dashboard")
        return welcome

    # -- Step 2: Navigate to My Request ---------------------------------
    async def go_to_my_request(self):
        """Click the 'My Request' item in the top navigation menu."""
        logger.info("[requestor] Navigating to My Request...")
        await self.click(MAIN["menu_my_request"], "My Request menu")

        # Wait for My Request page -- search field must be visible
        await self.page.wait_for_selector(
            MY_REQUEST["search_input"],
            timeout=30000,
            state="visible"
        )
        await self.wait_network_idle()
        logger.success("[requestor] My Request page loaded")
        await self.screenshot("02_my_request_page")

    # -- Step 3: Search for a CR ----------------------------------------
    async def search_cr(self, cr_number: str):
        """
        Type CR number into the search field and press Enter.
        Waits for results to appear.
        """
        logger.info(f"[requestor] Searching for: {cr_number}")

        await self.fill(
            MY_REQUEST["search_input"],
            cr_number,
            "CR search field"
        )

        await self.page.keyboard.press("Enter")

        # Wait for results to load
        await self.wait_network_idle(timeout=15000)
        await self.page.wait_for_timeout(1500)

        logger.success(f"[requestor] Search completed for: {cr_number}")
        await self.screenshot("03_search_result")

    # -- Step 4: Click action button "..." ------------------------------
    async def click_action_menu(self):
        """
        Click the '...' button at the end of the first result row.
        SAP UI5 uses dynamic IDs so we find it by text content.
        """
        logger.info("[requestor] Clicking action menu (...)")

        # Wait for SAP table busy indicator to disappear
        await self.page.wait_for_timeout(500)
        try:
            await self.page.wait_for_selector(
                '#__xmlview2--tableMyRequests-busyIndicator',
                state="hidden", timeout=15000
            )
        except Exception:
            pass
        await self.page.wait_for_timeout(500)

        # Click the first action button in the list
        buttons = await self.page.query_selector_all(MY_REQUEST["action_button"])

        if not buttons:
            raise Exception("Action button '...' not found!")

        await buttons[0].click()
        logger.info("[requestor] Action menu opened")

        # Wait for dropdown to appear
        await self.page.wait_for_selector(
            MY_REQUEST["copy_request"],
            timeout=10000,
            state="visible"
        )
        await self.screenshot("04_action_menu_open")

    # -- Step 5: Click "Copy request" -----------------------------------
    async def click_copy_request(self):
        """Click 'Copy request' from the dropdown menu."""
        logger.info("[requestor] Clicking 'Copy request'...")
        await self.click(MY_REQUEST["copy_request"], "Copy request")

        # Wait for the copy form to appear
        await self.wait_network_idle(timeout=20000)
        await self.page.wait_for_timeout(2000)

        logger.success("[requestor] Copy request form opened")
        await self.screenshot("05_copy_request_form")

    # -- Step 6: Verify form fields -------------------------------------
    async def verify_copy_form_fields(self) -> dict:
        """
        Check that the Copy Request form has all 4 required fields.
        Selectors confirmed from SimpleMDG UI inspection.

        SAP UI5 structure:
        - Description  : textarea[id*="idRqDescInput"]
        - Priority     : span[id*="idPriorityCombo-labelText"]
        - Reason       : span[id*="idReasonCombo-labelText"]
        - Other reason : textarea[id*="area0-inner"]
        """
        logger.info("[requestor] Verifying copy request form fields...")

        # Wait for form to fully load
        await self.page.wait_for_timeout(2000)
        await self.wait_network_idle(timeout=15000)

        results = {}

        # Use [id*=] to avoid dependency on dynamic view numbers
        fields_to_check = [
            ("Description", [
                'textarea[id*="idRqDescInput"]',        # Confirmed ✓
                'textarea[id*="RqDesc"]',
                'textarea[id*="escInput"]',
            ]),
            ("Priority", [
                'span[id*="idPriorityCombo-labelText"]', # Confirmed ✓
                '[id*="idPriorityCombo"]',
                '[id*="Priority"]',
            ]),
            ("Reason", [
                'span[id*="idReasonCombo-labelText"]',   # Confirmed ✓
                '[id*="idReasonCombo"]',
                '[id*="Reason"]:not([id*="Other"])',
            ]),
            ("Other reason", [
                'textarea[id*="area0-inner"]',           # Confirmed ✓
                'textarea[id*="area0"]',
            ]),
        ]

        for field_name, selectors in fields_to_check:
            found = False
            matched_selector = ""

            for selector in selectors:
                visible = await self.is_visible(selector, timeout=3000)
                if visible:
                    found = True
                    matched_selector = selector
                    break

            results[field_name] = found
            icon = "✅" if found else "❌"
            info = f"via '{matched_selector}'" if found else "NOT FOUND"
            logger.info(f"  {icon} {field_name}: {info}")

        await self.screenshot("06_form_verified")
        return results

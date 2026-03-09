"""
RequestorPage - Tất cả actions của Requestor trên SimpleMDG.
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

    # ── Bước 1: Vào trang Application ─────────────────────
    async def click_application(self):
        """
        Click nút 'Application' (màu xanh lá) trên trang chủ.
        Chờ trang main load xong bằng cách đợi Welcome text.
        """
        logger.info("[requestor] Clicking Application button...")
        await self.click(HOME["app_button"], "Application button")

        # Chờ trang main/index.html load
        await self.page.wait_for_url("**/main/index.html**", timeout=30000)

        # SAP UI5 tải khá lâu — chờ Welcome text xuất hiện
        logger.info("[requestor] Waiting for Welcome text (app load)...")
        welcome = await self.wait_for_text(
            MAIN["welcome_text"],
            timeout=60000   # SAP BTP có thể tải tới 60 giây
        )
        logger.success(f"[requestor] App loaded: '{welcome}'")
        await self.screenshot("01_main_dashboard")
        return welcome

    # ── Bước 2: Click menu My Request ─────────────────────
    async def go_to_my_request(self):
        """Click menu 'My Request' trên top navigation."""
        logger.info("[requestor] Navigating to My Request...")
        await self.click(MAIN["menu_my_request"], "My Request menu")

        # Chờ trang My Request load — đợi search field xuất hiện
        await self.page.wait_for_selector(
            MY_REQUEST["search_input"],
            timeout=30000,
            state="visible"
        )
        await self.wait_network_idle()
        logger.success("[requestor] My Request page loaded")
        await self.screenshot("02_my_request_page")

    # ── Bước 3: Tìm kiếm CR ───────────────────────────────
    async def search_cr(self, cr_number: str):
        """
        Nhập CR number vào ô tìm kiếm và nhấn Enter.
        Chờ kết quả xuất hiện.
        """
        logger.info(f"[requestor] Searching for: {cr_number}")

        await self.fill(
            MY_REQUEST["search_input"],
            cr_number,
            "CR search field"
        )

        # Nhấn Enter để search
        await self.page.keyboard.press("Enter")

        # Chờ kết quả load
        await self.wait_network_idle(timeout=15000)
        await self.page.wait_for_timeout(1500)

        logger.success(f"[requestor] Search completed for: {cr_number}")
        await self.screenshot("03_search_result")

    # ── Bước 4: Click action button "..." ─────────────────
    async def click_action_menu(self):
        """
        Click nút '...' ở cuối dòng kết quả đầu tiên.
        SAP UI5 dùng dynamic ID nên tìm bằng text '...'
        """
        logger.info("[requestor] Clicking action menu (...)")

        # Chờ action button xuất hiện
        await self.page.wait_for_selector(
            MY_REQUEST["action_button"],
            timeout=15000,
            state="visible"
        )

        # Click vào action button đầu tiên trong danh sách
        buttons = await self.page.query_selector_all(
            MY_REQUEST["action_button"]
        )

        if not buttons:
            raise Exception("Action button '...' not found!")

        await buttons[0].click()
        logger.info("[requestor] Action menu opened")

        # Chờ dropdown menu xuất hiện
        await self.page.wait_for_selector(
            MY_REQUEST["copy_request"],
            timeout=10000,
            state="visible"
        )
        await self.screenshot("04_action_menu_open")

    # ── Bước 5: Click "Copy request" ──────────────────────
    async def click_copy_request(self):
        """Click 'Copy request' trong dropdown menu."""
        logger.info("[requestor] Clicking 'Copy request'...")
        await self.click(MY_REQUEST["copy_request"], "Copy request")

        # Chờ form mới xuất hiện
        await self.wait_network_idle(timeout=20000)
        await self.page.wait_for_timeout(2000)

        logger.success("[requestor] Copy request form opened")
        await self.screenshot("05_copy_request_form")

    # ── Bước 6: Verify form fields ────────────────────────
    async def verify_copy_form_fields(self) -> dict:
        """
        Kiểm tra form Copy Request có đủ 4 fields.
        Selectors confirmed từ UI inspection của SimpleMDG.
        
        SAP UI5 structure:
        - Description  : textarea[id*="idRqDescInput"]
        - Priority     : span[id*="idPriorityCombo-labelText"]
        - Reason       : span[id*="idReasonCombo-labelText"]
        - Other reason : textarea[id*="area0-inner"] hoặc thứ 2 trong form
        """
        logger.info("[requestor] Verifying copy request form fields...")

        # Chờ form load hoàn toàn
        await self.page.wait_for_timeout(2000)
        await self.wait_network_idle(timeout=15000)

        results = {}

        # Selectors confirmed từ SimpleMDG HTML inspection
        # Dùng [id*=] để tránh dependency vào số động (__xmlview4, __xmlview5...)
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
                # Fallback: textarea thứ 2 trong form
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
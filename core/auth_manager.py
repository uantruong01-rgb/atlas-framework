"""
SAP BTP Test Hub - Authentication Manager
Xử lý SAP IDP login với SSO redirect chain (2-3 bước).
Lưu session state để tái sử dụng, tránh login lại nhiều lần.
"""

import json
import asyncio
from pathlib import Path
from typing import Optional
from playwright.async_api import (
    async_playwright, Browser, BrowserContext, Page, Playwright
)
from loguru import logger
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config


class AuthManager:
    """
    Quản lý authentication cho 4 roles.

    Cách dùng:
        auth = AuthManager()
        success = await auth.login_role("requestor")
        if success:
            print("Login OK!")
    """

    # Các pattern URL để nhận biết đang ở trang login SAP IDP
    LOGIN_URL_PATTERNS = [
        "/login", "/saml", "/oauth", "/auth",
        "authentication", "sso", "signin",
        "logon", "idp", "identity"
    ]

    # ── SAP IAS (Identity Authentication Service) selectors ──
    # Confirmed từ: aecawiatr.accounts.ondemand.com
    # Flow: Email → Continue button → Password → Continue button

    USERNAME_SELECTORS = [
        '#j_username',                              # SAP IAS confirmed
        'input[name="j_username"]',                 # SAP IAS fallback
        'input[placeholder="Email or User Name"]',  # SAP IAS placeholder
        'input[name="username"]',
        'input[type="email"]',
    ]

    PASSWORD_SELECTORS = [
        '#j_password',                  # SAP IAS confirmed pattern
        'input[name="j_password"]',     # SAP IAS fallback
        'input[type="password"]',
        'input[name="password"]',
    ]

    CONTINUE_SELECTORS = [
        'button:has-text("Continue")',  # SAP IAS - confirmed
        'a:has-text("Continue")',
        'input[value="Continue"]',
        'button[type="submit"]',
        '#logOnFormSubmit',
    ]

    SUBMIT_SELECTORS = CONTINUE_SELECTORS
    def __init__(self):
        self.sessions_dir = config.sessions_dir
        logger.info(f"AuthManager initialized | sessions: {self.sessions_dir}")

    # =========================================================
    # Public Methods
    # =========================================================

    async def login_role(
        self,
        role: str,
        force_relogin: bool = False,
        headless: bool = None,
    ) -> bool:
        """
        Login cho 1 role cụ thể.

        Args:
            role: 'requestor' | 'approver' | 'steward' | 'admin'
            force_relogin: True = xóa session cũ và login lại
            headless: None = dùng config, True/False = override

        Returns:
            True nếu login thành công
        """
        role = role.lower().strip()

        if force_relogin:
            self._clear_session(role)

        headless_mode = headless if headless is not None else config.is_headless

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                headless=headless_mode,
                slow_mo=config.slow_mo,
                args=["--start-maximized"],
            )
            try:
                success = await self._do_login(browser, role)
                return success
            finally:
                await browser.close()

    async def login_all_roles(
        self,
        force_relogin: bool = False,
        headless: bool = None,
    ) -> dict:
        """
        Login tuần tự cho tất cả 4 roles.
        Trả về dict kết quả: {'requestor': True, 'approver': False, ...}
        """
        results = {}
        for role in config.all_roles:
            logger.info(f"{'─'*40}")
            logger.info(f"Processing role: {role.upper()}")
            results[role] = await self.login_role(
                role,
                force_relogin=force_relogin,
                headless=headless
            )
        return results

    def has_session(self, role: str) -> bool:
        """Kiểm tra role đã có session chưa."""
        return self._get_session_path(role).exists()

    def session_status(self) -> dict:
        """Trả về trạng thái session của 4 roles."""
        return {
            role: self.has_session(role)
            for role in config.all_roles
        }

    def clear_all_sessions(self):
        """Xóa tất cả sessions — buộc login lại."""
        for role in config.all_roles:
            self._clear_session(role)
        logger.info("All sessions cleared")

    # =========================================================
    # Core Login Logic
    # =========================================================

    async def _do_login(self, browser: Browser, role: str) -> bool:
        """
        Thực hiện login cho 1 role.
        Nếu đã có session hợp lệ → load lại (không login).
        Nếu chưa có → thực hiện login và lưu session.
        """
        creds = config.get_credentials(role)

        if not creds["username"] or not creds["password"]:
            logger.error(
                f"[{role}] Credentials chưa cấu hình! "
                f"Kiểm tra .env file."
            )
            return False

        # Tạo context — load session cũ nếu có
        context = await self._create_context(browser, role)
        page    = await context.new_page()

        try:
            # Bước 1: Truy cập URL ứng dụng
            app_url = config.sap_base_url
            logger.info(f"[{role}] Navigating to: {app_url}")

            await page.goto(app_url, wait_until="domcontentloaded",
                            timeout=config.default_timeout)

            # Bước 2: Chờ redirect chain ổn định (SAP BTP hay redirect 2-3 lần)
            await self._wait_for_redirect_chain(page)

            current_url = page.url
            logger.info(f"[{role}] Current URL after redirects: {current_url}")

            # Bước 3: Kiểm tra có đang ở login page không
            if await self._is_login_page(page):
                logger.info(f"[{role}] Login page detected — entering credentials")
                success = await self._fill_credentials(page, creds)

                if not success:
                    logger.error(f"[{role}] Failed to fill credentials")
                    await self._screenshot(page, role, "fill_failed")
                    return False

                # Bước 4: Submit và chờ redirect về app
                await self._wait_for_app_load(page, role)

            else:
                logger.info(f"[{role}] Already logged in (session reused)")

            # Bước 5: Xác nhận đã vào được app
            if await self._verify_logged_in(page, role):
                logger.success(f"[{role}] ✅ Login successful!")
                await self._save_session(context, role)
                await self._screenshot(page, role, "logged_in")
                return True
            else:
                logger.error(f"[{role}] ❌ Login verification failed")
                await self._screenshot(page, role, "verify_failed")
                return False

        except Exception as e:
            logger.error(f"[{role}] Login error: {e}")
            await self._screenshot(page, role, "error")
            return False

        finally:
            await context.close()

    async def _wait_for_redirect_chain(self, page: Page):
        """
        Chờ SAP BTP hoàn tất chuỗi redirect SSO.
        SAP BTP thường có 2-3 redirect trước khi dừng ở login page hoặc app.
        """
        try:
            # Chờ network idle — không còn request nào đang chạy
            await page.wait_for_load_state(
                "networkidle",
                timeout=15000
            )
        except Exception:
            # Timeout networkidle là bình thường với SAP — thử domcontentloaded
            try:
                await page.wait_for_load_state(
                    "domcontentloaded",
                    timeout=10000
                )
            except Exception:
                pass

        # Thêm delay nhỏ để đảm bảo JS redirect đã xong
        await page.wait_for_timeout(1000)

    async def _is_login_page(self, page: Page) -> bool:
        """
        Nhận biết trang login SAP IDP.
        Kiểm tra cả URL pattern và sự hiện diện của form login.
        """
        current_url = page.url.lower()

        # Kiểm tra URL
        for pattern in self.LOGIN_URL_PATTERNS:
            if pattern in current_url:
                logger.debug(f"Login detected via URL pattern: {pattern}")
                return True

        # Kiểm tra có username input field không
        for selector in self.USERNAME_SELECTORS:
            try:
                el = await page.wait_for_selector(
                    selector, timeout=2000, state="visible"
                )
                if el:
                    logger.debug(f"Login detected via selector: {selector}")
                    return True
            except Exception:
                continue

        return False

    async def _fill_credentials(self, page: Page, creds: dict) -> bool:
        """
        Điền credentials vào SAP IAS form.
        Flow 2 bước: Email → Continue → Password → Continue
        """
        username = creds["username"]
        password = creds["password"]

        # ── BƯỚC 1: Điền Email/Username ──────────────────────
        logger.info("Step 1: Filling username...")
        username_filled = False

        for selector in self.USERNAME_SELECTORS:
            try:
                el = await page.wait_for_selector(
                    selector, timeout=5000, state="visible"
                )
                if el:
                    await el.click()
                    await page.wait_for_timeout(300)
                    await el.fill(username)
                    await page.wait_for_timeout(300)

                    # Xác nhận đã điền
                    val = await el.input_value()
                    if val == username:
                        logger.info(f"Username filled: '{username}' via {selector}")
                        username_filled = True
                        break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue

        if not username_filled:
            logger.error("Could not find username field!")
            return False

        # ── BƯỚC 2: Click Continue (sau username) ────────────
        logger.info("Step 2: Clicking Continue after username...")
        if not await self._click_continue(page):
            logger.error("Could not click Continue after username!")
            return False

        # Chờ page transition — SAP IAS load password field
        await page.wait_for_timeout(2000)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await page.wait_for_timeout(500)

        # ── BƯỚC 3: Điền Password ─────────────────────────────
        logger.info("Step 3: Filling password...")
        password_filled = False

        for selector in self.PASSWORD_SELECTORS:
            try:
                el = await page.wait_for_selector(
                    selector, timeout=5000, state="visible"
                )
                if el:
                    await el.click()
                    await page.wait_for_timeout(300)
                    await el.fill(password)
                    await page.wait_for_timeout(300)
                    logger.info(f"Password filled via {selector}")
                    password_filled = True
                    break
            except Exception as e:
                logger.debug(f"Password selector {selector} failed: {e}")
                continue

        if not password_filled:
            logger.error("Could not find password field!")
            return False

        # ── BƯỚC 4: Click Continue (sau password) ────────────
        logger.info("Step 4: Clicking Continue after password...")
        if not await self._click_continue(page):
            # Fallback: nhấn Enter
            logger.warning("Continue not found — trying Enter key")
            await page.keyboard.press("Enter")

        return True

    async def _click_continue(self, page: Page) -> bool:
        """Click nút Continue của SAP IAS."""
        for selector in self.CONTINUE_SELECTORS:
            try:
                el = await page.wait_for_selector(
                    selector, timeout=3000, state="visible"
                )
                if el:
                    await el.click()
                    logger.info(f"Continue clicked via: {selector}")
                    await page.wait_for_timeout(500)
                    return True
            except Exception:
                continue
        return False

    async def _click_next_if_exists(self, page: Page):
        """Deprecated — SAP IAS dùng _click_continue thay thế."""
        pass

    async def _wait_for_app_load(self, page: Page, role: str):
        """
        Sau khi submit login, chờ SAP BTP redirect về app chính.
        """
        logger.info(f"[{role}] Waiting for app to load after login...")
        try:
            # Chờ URL thay đổi về base URL
            await page.wait_for_url(
                f"**{config.sap_base_url.split('//')[1].split('/')[0]}**",
                timeout=30000
            )
        except Exception:
            pass

        # Chờ network idle
        await self._wait_for_redirect_chain(page)
        logger.info(f"[{role}] App loaded. URL: {page.url}")

    async def _verify_logged_in(self, page: Page, role: str) -> bool:
        """
        Xác nhận đã login thành công.
        Kiểm tra: không còn ở trang login, URL là app URL.
        """
        current_url = page.url.lower()

        # Nếu vẫn ở trang login → thất bại
        still_on_login = any(
            p in current_url for p in self.LOGIN_URL_PATTERNS
        )
        if still_on_login:
            logger.warning(f"[{role}] Still on login page: {current_url}")
            return False

        # Nếu URL chứa base domain → thành công
        base_domain = config.sap_base_url.split("//")[-1].split("/")[0]
        if base_domain in current_url:
            logger.info(f"[{role}] On app domain ✓")
            return True

        # Trường hợp không rõ → kiểm tra không còn form login
        is_still_login = await self._is_login_page(page)
        return not is_still_login

    # =========================================================
    # Session Management
    # =========================================================

    async def _create_context(
        self, browser: Browser, role: str
    ) -> BrowserContext:
        """Tạo BrowserContext, load session cũ nếu có."""
        options = {
            "viewport":            {"width": 1920, "height": 1080},
            "ignore_https_errors": True,
        }

        session_path = self._get_session_path(role)
        if session_path.exists():
            logger.info(f"[{role}] Loading existing session")
            options["storage_state"] = str(session_path)

        return await browser.new_context(**options)

    async def _save_session(self, context: BrowserContext, role: str):
        """Lưu cookies + localStorage vào file JSON."""
        session_path = self._get_session_path(role)
        storage_state = await context.storage_state()

        with open(session_path, "w", encoding="utf-8") as f:
            json.dump(storage_state, f, indent=2)

        logger.info(f"[{role}] Session saved: {session_path}")

    def _get_session_path(self, role: str) -> Path:
        return self.sessions_dir / f"{role}_session.json"

    def _clear_session(self, role: str):
        path = self._get_session_path(role)
        if path.exists():
            path.unlink()
            logger.info(f"[{role}] Session cleared")

    # =========================================================
    # Screenshots
    # =========================================================

    async def _screenshot(self, page: Page, role: str, label: str):
        """Chụp screenshot để debug."""
        try:
            path = config.screenshots_dir / f"{role}_{label}.png"
            await page.screenshot(path=str(path), full_page=False)
            logger.debug(f"[{role}] Screenshot: {path}")
        except Exception:
            pass
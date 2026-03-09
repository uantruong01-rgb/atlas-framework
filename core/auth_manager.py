"""
ATLAS Framework - Authentication Manager
Handles SAP IDP login with SSO redirect chain (2-3 steps).
Saves session state for reuse to avoid repeated logins.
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
    Manages authentication for 4 roles.

    Usage:
        auth = AuthManager()
        success = await auth.login_role("requestor")
        if success:
            print("Login OK!")
    """

    # URL patterns to identify SAP IDP login page
    LOGIN_URL_PATTERNS = [
        "/login", "/saml", "/oauth", "/auth",
        "authentication", "sso", "signin",
        "logon", "idp", "identity"
    ]

    # SAP IAS (Identity Authentication Service) selectors
    # Confirmed from: aecawiatr.accounts.ondemand.com
    # Flow: Email -> Continue button -> Password -> Continue button

    USERNAME_SELECTORS = [
        '#j_username',                              # SAP IAS confirmed
        'input[name="j_username"]',                 # SAP IAS fallback
        'input[placeholder="Email or User Name"]',  # SAP IAS placeholder
        'input[name="username"]',
        'input[type="email"]',
    ]

    PASSWORD_SELECTORS = [
        '#j_password',                  # SAP IAS confirmed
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
        Login for a specific role.

        Args:
            role: 'requestor' | 'approver' | 'steward' | 'admin'
            force_relogin: True = clear old session and re-login
            headless: None = use config value, True/False = override

        Returns:
            True if login was successful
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
        Login sequentially for all 4 roles.
        Returns dict of results: {'requestor': True, 'approver': False, ...}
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
        """Check whether a session file exists for the role."""
        return self._get_session_path(role).exists()

    def session_status(self) -> dict:
        """Return session status for all 4 roles."""
        return {
            role: self.has_session(role)
            for role in config.all_roles
        }

    def clear_all_sessions(self):
        """Delete all sessions -- forces re-login on next run."""
        for role in config.all_roles:
            self._clear_session(role)
        logger.info("All sessions cleared")

    # =========================================================
    # Core Login Logic
    # =========================================================

    async def _do_login(self, browser: Browser, role: str) -> bool:
        """
        Perform login for one role.
        If valid session exists -> reload it (no login needed).
        If no session -> perform login and save session.
        """
        creds = config.get_credentials(role)

        if not creds["username"] or not creds["password"]:
            logger.error(
                f"[{role}] Credentials not configured! "
                f"Check the .env file."
            )
            return False

        context = await self._create_context(browser, role)
        page    = await context.new_page()

        try:
            # Step 1: Navigate to app URL
            app_url = config.sap_base_url
            logger.info(f"[{role}] Navigating to: {app_url}")

            await page.goto(app_url, wait_until="domcontentloaded",
                            timeout=config.default_timeout)

            # Step 2: Wait for SSO redirect chain to settle
            await self._wait_for_redirect_chain(page)

            current_url = page.url
            logger.info(f"[{role}] Current URL after redirects: {current_url}")

            # Step 3: Check if on login page
            if await self._is_login_page(page):
                logger.info(f"[{role}] Login page detected -- entering credentials")
                success = await self._fill_credentials(page, creds)

                if not success:
                    logger.error(f"[{role}] Failed to fill credentials")
                    await self._screenshot(page, role, "fill_failed")
                    return False

                # Step 4: Submit and wait for redirect back to app
                await self._wait_for_app_load(page, role)

            else:
                logger.info(f"[{role}] Already logged in (session reused)")

            # Step 5: Confirm we are in the app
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
        Wait for SAP BTP to complete its SSO redirect chain.
        SAP BTP typically has 2-3 redirects before settling.
        """
        try:
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            try:
                await page.wait_for_load_state("domcontentloaded", timeout=10000)
            except Exception:
                pass

        # Small delay to ensure JS redirects are complete
        await page.wait_for_timeout(1000)

    async def _is_login_page(self, page: Page) -> bool:
        """
        Detect whether current page is the SAP IDP login page.
        Checks both URL patterns and presence of login form fields.
        """
        current_url = page.url.lower()

        for pattern in self.LOGIN_URL_PATTERNS:
            if pattern in current_url:
                logger.debug(f"Login detected via URL pattern: {pattern}")
                return True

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
        Fill credentials into the SAP IAS form.
        2-step flow: Email -> Continue -> Password -> Continue
        """
        username = creds["username"]
        password = creds["password"]

        # -- STEP 1: Fill Email/Username --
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

                    val = await el.input_value()
                    if val == username:
                        logger.info(f"Username filled via {selector}")
                        username_filled = True
                        break
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue

        if not username_filled:
            logger.error("Could not find username field!")
            return False

        # -- STEP 2: Click Continue after username --
        logger.info("Step 2: Clicking Continue after username...")
        if not await self._click_continue(page):
            logger.error("Could not click Continue after username!")
            return False

        await page.wait_for_timeout(2000)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await page.wait_for_timeout(500)

        # -- STEP 3: Fill Password --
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

        # -- STEP 4: Click Continue after password --
        logger.info("Step 4: Clicking Continue after password...")
        if not await self._click_continue(page):
            logger.warning("Continue not found -- trying Enter key")
            await page.keyboard.press("Enter")

        return True

    async def _click_continue(self, page: Page) -> bool:
        """Click the SAP IAS Continue button."""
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

    async def _wait_for_app_load(self, page: Page, role: str):
        """Wait for SAP BTP to redirect back to the main app after login."""
        logger.info(f"[{role}] Waiting for app to load after login...")
        try:
            await page.wait_for_url(
                f"**{config.sap_base_url.split('//')[1].split('/')[0]}**",
                timeout=30000
            )
        except Exception:
            pass

        await self._wait_for_redirect_chain(page)
        logger.info(f"[{role}] App loaded. URL: {page.url}")

    async def _verify_logged_in(self, page: Page, role: str) -> bool:
        """
        Confirm login was successful.
        Checks: no longer on login page, URL is app domain.
        """
        current_url = page.url.lower()

        still_on_login = any(p in current_url for p in self.LOGIN_URL_PATTERNS)
        if still_on_login:
            logger.warning(f"[{role}] Still on login page: {current_url}")
            return False

        base_domain = config.sap_base_url.split("//")[-1].split("/")[0]
        if base_domain in current_url:
            logger.info(f"[{role}] On app domain ✓")
            return True

        is_still_login = await self._is_login_page(page)
        return not is_still_login

    # =========================================================
    # Session Management
    # =========================================================

    async def _create_context(self, browser: Browser, role: str) -> BrowserContext:
        """Create BrowserContext, loading existing session if available."""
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
        """Save cookies + localStorage to JSON file."""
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
        """Capture screenshot for debugging."""
        try:
            path = config.screenshots_dir / f"{role}_{label}.png"
            await page.screenshot(path=str(path), full_page=False)
            logger.debug(f"[{role}] Screenshot: {path}")
        except Exception:
            pass

"""
ATLAS Framework - BasePage
Common methods shared across all page objects.
"""
from playwright.async_api import Page
from loguru import logger
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from config import config


class BasePage:
    def __init__(self, page: Page, role: str):
        self.page    = page
        self.role    = role
        self.timeout = config.default_timeout

    async def goto(self, url: str):
        logger.info(f"[{self.role}] goto: {url}")
        await self.page.goto(url, wait_until="domcontentloaded")

    async def click(self, selector: str, description: str = ""):
        desc = description or selector
        logger.info(f"[{self.role}] click: {desc}")
        locator = self.page.locator(selector).first
        await locator.wait_for(state="visible", timeout=self.timeout)
        await locator.click()

    async def fill(self, selector: str, value: str, description: str = ""):
        desc = description or selector
        logger.info(f"[{self.role}] fill '{value}' → {desc}")
        locator = self.page.locator(selector).first
        await locator.wait_for(state="visible", timeout=self.timeout)
        await locator.click()
        await self.page.keyboard.press("Control+A")  # Select all
        await locator.fill(value)                    # Type new value

    async def wait_for_text(self, selector: str, timeout: int = None) -> str:
        t = timeout or self.timeout
        locator = self.page.locator(selector).first
        await locator.wait_for(state="visible", timeout=t)
        return await locator.inner_text()

    async def is_visible(self, selector: str, timeout: int = 5000) -> bool:
        try:
            locator = self.page.locator(selector).first
            await locator.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            return False

    async def screenshot(self, name: str):
        path = config.screenshots_dir / f"{self.role}_{name}.png"
        await self.page.screenshot(path=str(path))
        logger.debug(f"[{self.role}] screenshot: {path.name}")

    async def wait_network_idle(self, timeout: int = 15000):
        try:
            await self.page.wait_for_load_state("networkidle", timeout=timeout)
        except Exception:
            pass

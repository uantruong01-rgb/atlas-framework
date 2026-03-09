import asyncio
import sys
from pathlib import Path
import logging
from loguru import logger
from playwright.async_api import async_playwright
from config import config

# Set up logging
logger.remove(0)
logger.add(sys.stderr, format="{time:YYYY-MM-DD at HH:mm:ss!UTC} | {level} | {message}")

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

async def test_TC_225437():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=config.is_headless, slow_mo=config.slow_mo)
        context = await browser.new_context(
            storage_state=str(config.sessions_dir / "requestor_session.json"),
            viewport={"width": 1920, "height": 1080},
            ignore_https_errors=True
        )
        page = await context.new_page()
        try:
            # STEP 1: Go to home page (session auto-handles auth)
            logger.info("Step 1: Navigate to home")
            await page.goto(config.sap_base_url)
            await page.wait_for_load_state("networkidle", timeout=15000)
            await page.screenshot(path=str(config.screenshots_dir / "step1_home.png"))
            logger.success("Home page loaded")

            # STEP 2: Click Application button
            logger.info("Step 2: Click Application")
            await page.wait_for_timeout(2000)
            await page.locator('a[onclick="return newlogin();"]').first.click()
            await page.wait_for_load_state("networkidle", timeout=15000)
            logger.success("Application button clicked")

            # STEP 3: Wait for app load (Welcome text)
            logger.info("Step 3: Wait for app load")
            await page.wait_for_timeout(2000)
            await page.wait_for_selector('#__title3-inner', state="visible", timeout=60000)
            logger.success("App loaded")

            # STEP 4: Click My Request menu
            logger.info("Step 4: My Request")
            await page.locator('span.sapMITHTextContent:has-text("My Request")').first.click()
            await page.wait_for_load_state("networkidle", timeout=15000)
            await page.screenshot(path=str(config.screenshots_dir / "step4_my_request.png"))
            logger.success("My Request page loaded")

            # STEP 5: Search CR
            logger.info("Step 5: Search CR")
            await page.wait_for_timeout(1000)
            await page.locator('#__xmlview2--requestHistorySearchField-I').first.click()
            await page.keyboard.press("Control+A")
            await page.locator('#__xmlview2--requestHistorySearchField-I').first.fill("CR0000015075")
            logger.success("Search input filled")

            # STEP 6: Search for request ID
            logger.info("Step 6: Search for request ID")
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("networkidle", timeout=15000)
            await page.screenshot(path=str(config.screenshots_dir / "step6_search_results.png"))
            logger.success("Search results loaded")

            # STEP 7: Copy request
            logger.info("Step 7: Copy request")
            await page.wait_for_timeout(1000)
            buttons = await page.query_selector_all('bdi:has-text("...")')
            await buttons[0].click()
            await page.wait_for_timeout(500)
            await page.locator('div.sapUiMnuItmTxt:has-text("Copy request")').first.click()
            await page.wait_for_load_state("networkidle", timeout=15000)
            await page.screenshot(path=str(config.screenshots_dir / "step7_copy_request.png"))
            logger.success("Request copied")

        except Exception as e:
            logger.error(f"Error: {e}")
            await page.screenshot(path=str(config.screenshots_dir / "error.png"))
            raise
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(test_TC_225437())
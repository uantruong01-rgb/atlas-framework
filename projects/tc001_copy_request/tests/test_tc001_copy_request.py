"""
TC001 - Copy Request
Kịch bản: Requestor login → Application → My Request
          → Search CR0000015077 → Copy request → Verify form
"""
import asyncio
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from playwright.async_api import async_playwright
from loguru import logger
from config import config
from core.auth_manager import AuthManager
from projects.tc001_copy_request.pages import RequestorPage


async def test_tc001_copy_request():
    """
    TC001: Requestor copy một CR đã tồn tại.
    """
    CR_TO_COPY = "CR0000015077"

    logger.info("=" * 60)
    logger.info("TC001 - Copy Request")
    logger.info(f"CR to copy: {CR_TO_COPY}")
    logger.info("=" * 60)

    auth = AuthManager()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=config.is_headless,
            slow_mo=config.slow_mo,
        )

        # Load session đã lưu của requestor
        session_path = config.sessions_dir / "requestor_session.json"
        context_opts = {
            "viewport":            {"width": 1920, "height": 1080},
            "ignore_https_errors": True,
        }

        if session_path.exists():
            logger.info("Loading existing requestor session...")
            context_opts["storage_state"] = str(session_path)
        else:
            logger.warning("No session found — will need to login first!")

        context = await browser.new_context(**context_opts)
        page    = await context.new_page()
        req     = RequestorPage(page)

        try:
            # ── Bước 1: Truy cập trang chủ ────────────────
            logger.info("\n── STEP 1: Navigate to home ──")
            await req.goto(config.sap_base_url)

            # Chờ redirect và page load
            await page.wait_for_load_state("networkidle", timeout=20000)
            await page.wait_for_timeout(1000)

            current_url = page.url
            logger.info(f"Current URL: {current_url}")

            # ── Bước 2: Click Application button ──────────
            logger.info("\n── STEP 2: Click Application button ──")

            # Kiểm tra có đang ở trang chủ không (có Application button)
            if "index.html" in current_url and "main" not in current_url:
                welcome = await req.click_application()
                logger.success(f"Welcome text: {welcome}")
            elif "main/index.html" in current_url:
                # Session còn hiệu lực, đã vào thẳng main
                logger.info("Already in main app (session active)")
                welcome = await req.wait_for_text(
                    '#__title3-inner', timeout=30000
                )
                logger.success(f"Welcome text: {welcome}")
            else:
                raise Exception(f"Unexpected URL: {current_url}")

            # ── Bước 3: Click My Request menu ─────────────
            logger.info("\n── STEP 3: Navigate to My Request ──")
            await req.go_to_my_request()

            # ── Bước 4: Search CR ──────────────────────────
            logger.info(f"\n── STEP 4: Search for {CR_TO_COPY} ──")
            await req.search_cr(CR_TO_COPY)

            # ── Bước 5: Click action menu ──────────────────
            logger.info("\n── STEP 5: Click action menu (...) ──")
            await req.click_action_menu()

            # ── Bước 6: Click Copy request ─────────────────
            logger.info("\n── STEP 6: Click Copy request ──")
            await req.click_copy_request()

            # ── Bước 7: Verify form fields ─────────────────
            logger.info("\n── STEP 7: Verify form fields ──")
            results = await req.verify_copy_form_fields()

            # ── TỔNG KẾT ───────────────────────────────────
            logger.info("\n" + "=" * 60)
            logger.info("TC001 RESULTS:")
            logger.info("=" * 60)

            all_passed = True
            for field, found in results.items():
                icon = "✅" if found else "❌"
                logger.info(f"  {icon} {field}: {'FOUND' if found else 'NOT FOUND'}")
                if not found:
                    all_passed = False

            if all_passed:
                logger.success("\n🎉 TC001 PASSED! All fields verified.")
            else:
                logger.error("\n❌ TC001 FAILED! Some fields not found.")

            return all_passed

        except Exception as e:
            logger.error(f"TC001 ERROR: {e}")
            await req.screenshot("error")
            raise

        finally:
            await context.close()
            await browser.close()


if __name__ == "__main__":
    result = asyncio.run(test_tc001_copy_request())
    sys.exit(0 if result else 1)
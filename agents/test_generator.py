"""
ATLAS Framework - AI Agent Pipeline
4 agents run sequentially: BA -> SAP Expert -> Developer -> QA Reviewer
Each agent calls Groq API directly (no Autogen, simpler architecture).
"""

import json
import re
import asyncio
from pathlib import Path
from typing import Optional
from loguru import logger
import httpx
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import config


# -- Groq API caller ----------------------------------------------------
async def call_groq(
    system_prompt: str,
    user_message: str,
    temperature: float = 0.2,
    max_tokens: int = 4000,
) -> str:
    """Call Groq API and return text response."""
    llm_cfg = config.get_llm_config("groq")

    headers = {
        "Authorization": f"Bearer {llm_cfg['api_key']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": llm_cfg["model"],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message},
        ],
    }

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]


def load_knowledge() -> str:
    """Load SAP UI5 knowledge base as context for agents."""
    kb_path = Path(__file__).parent.parent / "knowledge" / "sap_ui5_patterns.md"
    if kb_path.exists():
        return kb_path.read_text(encoding="utf-8")
    return ""


def extract_json(text: str) -> dict | list:
    """Extract JSON from LLM response (strips markdown fences)."""
    try:
        return json.loads(text.strip())
    except Exception:
        pass

    patterns = [
        r"```json\s*([\s\S]*?)\s*```",
        r"```\s*([\s\S]*?)\s*```",
        r"(\{[\s\S]*\})",
        r"(\[[\s\S]*\])",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                continue

    raise ValueError(f"Cannot extract JSON from:\n{text[:500]}")


def extract_python_code(text: str) -> str:
    """Extract Python code from LLM response."""
    match = re.search(r"```python\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()

    match = re.search(r"```\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()

    return text.strip()


# ══════════════════════════════════════════════════════════════════════
# AGENT 1: BA Agent -- Analyze description -> JSON steps
# ══════════════════════════════════════════════════════════════════════
async def ba_agent(description: str) -> list[dict]:
    """
    Accepts a Vietnamese or English description,
    returns a structured list of test steps.
    """
    logger.info("🤖 BA Agent: Analyzing description...")

    system_prompt = """You are a Business Analyst specializing in SAP BTP test automation.
Your job: analyze a test scenario description and break it down into structured steps.

Output ONLY valid JSON array. No explanation, no markdown, just JSON.

Each step must have:
{
  "step_id": 1,
  "action": "navigate|click|fill|search|wait|verify|select",
  "role": "requestor|approver|steward|admin",
  "target": "what to interact with (in English)",
  "value": "value to input (if applicable, else null)",
  "expected": "what should happen after this step",
  "description": "human readable description"
}

Common actions:
- navigate: go to a URL or page
- click: click a button/menu/link
- fill: type text into input field
- search: search for something (fill + Enter)
- wait: wait for something to appear
- verify: check that something exists/visible
- select: choose from dropdown

IMPORTANT RULES:
- Do NOT include login steps (fill username, fill password, click login)
- The system uses pre-saved sessions, so authentication is automatic
- Start directly from: navigate to app URL -> click Application button -> wait for Welcome text
- Focus only on the business workflow steps after login
"""

    user_message = f"""Analyze this test scenario and return structured JSON steps:

{description}

Return ONLY a JSON array of steps. Example format:
[
  {{"step_id": 1, "action": "navigate", "role": "requestor", "target": "SAP BTP home page", "value": null, "expected": "Home page loads", "description": "Open SimpleMDG application"}},
  {{"step_id": 2, "action": "click", "role": "requestor", "target": "Application button", "value": null, "expected": "Main app opens", "description": "Click green Application button"}}
]"""

    response = await call_groq(system_prompt, user_message, temperature=0.1)

    try:
        steps = extract_json(response)
        logger.success(f"BA Agent: {len(steps)} steps extracted")
        for s in steps:
            logger.debug(f"  Step {s['step_id']}: [{s['action']}] {s['description']}")
        return steps
    except Exception as e:
        logger.error(f"BA Agent JSON parse error: {e}\nResponse: {response[:300]}")
        raise


# ══════════════════════════════════════════════════════════════════════
# AGENT 2: SAP Expert Agent -- Map steps -> selectors
# ══════════════════════════════════════════════════════════════════════
async def sap_expert_agent(steps: list[dict]) -> list[dict]:
    """
    Receives JSON steps from BA Agent, adds Playwright selectors to each step.
    """
    logger.info("🤖 SAP Expert Agent: Mapping selectors...")

    knowledge = load_knowledge()

    system_prompt = f"""You are an SAP UI5 automation expert with deep knowledge of SimpleMDG application.
Your job: add Playwright selectors to each test step based on the knowledge base.

KNOWLEDGE BASE (confirmed selectors from real UI inspection):
{knowledge}

Output ONLY valid JSON array with selector added to each step. No explanation.

Add these fields to each step:
- "selector": Playwright CSS selector string (use confirmed selectors from knowledge base)
- "selector_strategy": "id|css|text|role" (how the selector works)
- "wait_before_ms": milliseconds to wait before action (0 for most, 2000 for SAP page loads)
- "notes": any special handling needed
"""

    user_message = f"""Add selectors to these test steps:

{json.dumps(steps, indent=2, ensure_ascii=False)}

Use ONLY confirmed selectors from the knowledge base.
If unsure, use the closest matching pattern.
Return ONLY the JSON array with selectors added."""

    response = await call_groq(system_prompt, user_message, temperature=0.1)

    try:
        steps_with_selectors = extract_json(response)
        logger.success(f"SAP Expert Agent: Selectors mapped for {len(steps_with_selectors)} steps")
        for s in steps_with_selectors:
            sel = s.get("selector", "NO SELECTOR")
            logger.debug(f"  Step {s['step_id']}: {sel}")
        return steps_with_selectors
    except Exception as e:
        logger.error(f"SAP Expert Agent error: {e}\nResponse: {response[:300]}")
        raise


# ══════════════════════════════════════════════════════════════════════
# AGENT 3: Developer Agent -- Generate Playwright Python code
# ══════════════════════════════════════════════════════════════════════
async def developer_agent(
    steps_with_selectors: list[dict],
    test_id: str,
    description: str,
) -> str:
    """
    Receives steps with selectors, generates a complete Playwright Python test.
    """
    logger.info("🤖 Developer Agent: Generating Python code...")

    knowledge = load_knowledge()

    system_prompt = f"""You are a senior Python automation engineer specializing in Playwright and SAP BTP.
Your job: write a complete, runnable Playwright Python test based on provided steps.

KNOWLEDGE BASE:
{knowledge}

CODE REQUIREMENTS:
1. Use async/await throughout
2. CRITICAL: Always use existing session - NEVER implement login flow!
   The test MUST start with loading session:
   storage_state=str(config.sessions_dir / "role_session.json")
3. After loading session, go directly to app URL - session handles auth automatically
4. Always wait for app load: await page.wait_for_selector('#__title3-inner', state="visible", timeout=60000)
5. For filling inputs:
   await page.locator('REAL_SELECTOR').first.click()
   await page.keyboard.press("Control+A")
   await page.locator('REAL_SELECTOR').first.fill("value")
6. For network wait: await page.wait_for_load_state("networkidle", timeout=15000)
7. For action menu "...":
   buttons = await page.query_selector_all('bdi:has-text("...")')
   await buttons[0].click()
8. Screenshots: await page.screenshot(path=str(config.screenshots_dir / "stepN_name.png"))
9. NEVER use placeholder selectors - use ONLY confirmed selectors from knowledge base
10. NEVER implement username/password login - session file handles this
11. sys.path: sys.path.insert(0, str(Path(__file__).parent.parent.parent))

WORKING TEMPLATE (TC001 - confirmed working):
```python
import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from playwright.async_api import async_playwright
from loguru import logger
from config import config

async def test_TCXXX():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=config.is_headless, slow_mo=config.slow_mo)
        context = await browser.new_context(
            storage_state=str(config.sessions_dir / "requestor_session.json"),
            viewport={{"width": 1920, "height": 1080}},
            ignore_https_errors=True
        )
        page = await context.new_page()
        try:
            logger.info("Step 1: Navigate to home")
            await page.goto(config.sap_base_url)
            await page.wait_for_load_state("networkidle", timeout=15000)

            logger.info("Step 2: Click Application")
            await page.locator('a[onclick="return newlogin();"]').first.click()

            logger.info("Step 3: Wait for app load")
            await page.wait_for_selector('#__title3-inner', state="visible", timeout=60000)
            logger.success("App loaded!")

            logger.info("Step 4: My Request")
            await page.locator('span.sapMITHTextContent:has-text("My Request")').first.click()
            await page.wait_for_load_state("networkidle", timeout=15000)

            logger.info("Step 5: Search CR")
            await page.locator('#__xmlview2--requestHistorySearchField-I').first.click()
            await page.keyboard.press("Control+A")
            await page.locator('#__xmlview2--requestHistorySearchField-I').first.fill("CR0000015077")
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("networkidle", timeout=15000)

            logger.info("Step 6: Action menu")
            buttons = await page.query_selector_all('bdi:has-text("...")')
            await buttons[0].click()

            logger.info("Step 7: Copy request")
            await page.locator('div.sapUiMnuItmTxt:has-text("Copy request")').first.click()
            await page.wait_for_load_state("networkidle", timeout=15000)

            logger.info("Step 8: Verify")
            await page.wait_for_selector('textarea[id*="idRqDescInput"]', state="visible", timeout=10000)
            logger.success("TC001 PASSED!")

        except Exception as e:
            logger.error(f"Error: {{e}}")
            await page.screenshot(path=str(config.screenshots_dir / "error.png"))
            raise
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(test_TCXXX())
```

Output ONLY the Python code block. No explanation."""

    user_message = f"""Generate a complete Playwright Python test for:

Test ID: {test_id}
Description: {description}

Steps with selectors:
{json.dumps(steps_with_selectors, indent=2, ensure_ascii=False)}

Write the complete runnable Python test file.
Use the template structure.
Include logger.info/success/error at each step.
Add screenshots at key points."""

    response = await call_groq(
        system_prompt, user_message,
        temperature=0.15,
        max_tokens=4000
    )

    code = extract_python_code(response)
    logger.success(f"Developer Agent: Generated {len(code.splitlines())} lines of code")
    return code


# ══════════════════════════════════════════════════════════════════════
# AGENT 4: QA Reviewer Agent -- Review and fix code
# ══════════════════════════════════════════════════════════════════════
async def qa_reviewer_agent(code: str, steps: list[dict]) -> str:
    """
    Reviews code from Developer Agent, fixes errors and improves quality.
    """
    logger.info("🤖 QA Reviewer Agent: Reviewing code...")

    system_prompt = """You are a QA automation lead reviewing Playwright Python test code.
Your job: review and fix the code to ensure it will run correctly.

CHECK FOR:
1. Syntax errors (missing colons, wrong indentation, etc.)
2. Missing imports (asyncio, Path, sys, playwright, loguru, config)
3. Correct async/await usage
4. Proper error handling (try/except/finally with browser.close())
5. Session file loading: config.sessions_dir / "{role}_session.json"
6. Screenshots path: config.screenshots_dir / "filename.png"
7. SAP-specific: timeout=60000 for Welcome text wait
8. Action menu: must use query_selector_all() not wait_for_selector for "..."

COMMON FIXES NEEDED:
- FIRST CHECK: sys.path must be exactly:
  sys.path.insert(0, str(Path(__file__).parent.parent.parent))
  File is at: projects/generated/test_xxx.py (2 levels from root)
  So parent.parent.parent = D:\\sap-test-hub (root) ✓
  NEVER use parent.parent.parent.parent ✗

- Replace: await page.wait_for_selector('bdi:has-text("...")')
  With:     buttons = await page.query_selector_all('bdi:has-text("...")')
            await buttons[0].click()

- Fix screenshot path: use config.screenshots_dir not hardcoded paths

- Replace: await page.wait_for_text(selector, timeout=X)
  With:     await page.wait_for_selector(selector, state="visible", timeout=X)

- Replace: await page.wait_network_idle()
  With:     await page.wait_for_load_state("networkidle", timeout=15000)

- Replace: await page.click(selector)
  With:     await page.locator(selector).first.click()

- Replace: await page.fill(selector, value)
  With:     await page.locator(selector).first.click()
            await page.keyboard.press("Control+A")
            await page.locator(selector).first.fill(value)

Output ONLY the corrected Python code. No explanation, no markdown fences."""

    user_message = f"""Review and fix this Playwright test code:
```python
{code}
```

Expected test steps:
{json.dumps([{"step_id": s["step_id"], "action": s["action"], "description": s["description"]} for s in steps], indent=2)}

Return ONLY the corrected Python code (no markdown fences, no explanation)."""

    response = await call_groq(
        system_prompt, user_message,
        temperature=0.1,
        max_tokens=4000
    )

    final_code = extract_python_code(response)
    logger.success(f"QA Reviewer Agent: Final code {len(final_code.splitlines())} lines")
    return final_code


# ══════════════════════════════════════════════════════════════════════
# ORCHESTRATOR -- Run all 4 agents sequentially
# ══════════════════════════════════════════════════════════════════════
async def generate_test(
    description: str,
    test_id: str = "TC_AUTO",
    on_progress=None,          # callback(step, message) for Streamlit UI
) -> dict:
    """
    Run the 4-agent pipeline and return full results.

    Returns:
        {
            "test_id": str,
            "description": str,
            "steps": list,
            "steps_with_selectors": list,
            "code_raw": str,
            "code_final": str,
            "success": bool,
            "error": str | None,
        }
    """
    result = {
        "test_id":              test_id,
        "description":          description,
        "steps":                [],
        "steps_with_selectors": [],
        "code_raw":             "",
        "code_final":           "",
        "success":              False,
        "error":                None,
    }

    def progress(step: int, message: str):
        logger.info(f"[{step}/4] {message}")
        if on_progress:
            on_progress(step, message)

    try:
        # -- Agent 1: BA ------------------------------------------------
        progress(1, "BA Agent: Analyzing description...")
        result["steps"] = await ba_agent(description)

        # -- Agent 2: SAP Expert ----------------------------------------
        progress(2, "SAP Expert: Mapping selectors...")
        result["steps_with_selectors"] = await sap_expert_agent(result["steps"])

        # -- Agent 3: Developer -----------------------------------------
        progress(3, "Developer: Generating Python code...")
        result["code_raw"] = await developer_agent(
            result["steps_with_selectors"],
            test_id,
            description,
        )

        # -- Agent 4: QA Reviewer ---------------------------------------
        progress(4, "QA Reviewer: Reviewing and fixing code...")
        result["code_final"] = await qa_reviewer_agent(
            result["code_raw"],
            result["steps_with_selectors"],
        )

        result["success"] = True
        logger.success(f"✅ Test generation complete: {test_id}")

    except Exception as e:
        result["error"] = str(e)
        result["success"] = False
        logger.error(f"❌ Generation failed: {e}")

    return result


# -- Quick test ---------------------------------------------------------
if __name__ == "__main__":
    async def main():
        description = """
        Requestor logs into SimpleMDG. Click Application to enter the main app.
        Wait for Welcome text to appear. Click My Request menu.
        Enter CR0000015077 into the search field. Click action button (...) at end of row.
        Select Copy request from the dropdown. Verify the form has the fields:
        Description, Priority, Reason, Other reason.
        """

        result = await generate_test(
            description=description,
            test_id="TC_COPY_001",
        )

        if result["success"]:
            print("\n" + "="*60)
            print("GENERATED TEST CODE:")
            print("="*60)
            print(result["code_final"])

            out_path = Path("projects/generated/test_generated.py")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(result["code_final"], encoding="utf-8")
            print(f"\n✅ Saved to: {out_path}")
        else:
            print(f"\n❌ Failed: {result['error']}")

    asyncio.run(main())

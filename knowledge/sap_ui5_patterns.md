# SimpleMDG - SAP UI5 Knowledge Base for AI Agents

## Confirmed Selectors (từ UI inspection thực tế)

### Trang chủ (index.html)

- Application button: `a[onclick="return newlogin();"]`
- Administration button: `a:has-text("Administration")`

### Main App (main/index.html)

- Welcome text (wait for app load): `#__title3-inner`
- Menu Dashboard: `span.sapMITHTextContent:has-text("Dashboard")`
- Menu My Request: `span.sapMITHTextContent:has-text("My Request")`
- Menu My Project: `span.sapMITHTextContent:has-text("My Project")`
- Menu Master Data: `span.sapMITHTextContent:has-text("Master Data")`

### My Request Page

### My Request Page — Copy Request Flow (2 steps, confirmed working)

#### STEP A — Wait for table ready FIRST, then click "...":

```python
# Chờ SAP table load xong
await page.wait_for_timeout(500)
try:
    await page.wait_for_selector(
        '#__xmlview2--tableMyRequests-busyIndicator',
        state="hidden", timeout=15000
    )
except Exception:
    pass
await page.wait_for_timeout(500)

# Sau đó mới click action button
buttons = await page.query_selector_all('bdi:has-text("...")')
await buttons[0].click()
await page.wait_for_timeout(500)
```

- Search input: `#__xmlview2--requestHistorySearchField-I`
- New Request button: `button:has-text("New Request")`

#### STEP B — Click action button "..." (MUST do first):

```python
buttons = await page.query_selector_all('bdi:has-text("...")')
await buttons[0].click()
await page.wait_for_timeout(500)  # chờ dropdown xuất hiện
```

#### STEP C — Then click "Copy request" from dropdown:

```python
await page.locator('div.sapUiMnuItmTxt:has-text("Copy request")').first.click()
await page.wait_for_load_state("networkidle", timeout=20000)
```

⚠️ NEVER click "Copy request" directly without clicking "..." first!
⚠️ NEVER use wait_for_selector for "..." button — use query_selector_all()

### Copy Request Form

- Description field: `textarea[id*="idRqDescInput"]`
- Priority dropdown label: `span[id*="idPriorityCombo-labelText"]`
- Reason dropdown label: `span[id*="idReasonCombo-labelText"]`
- Other reason field: `textarea[id*="area0-inner"]`

## BasePage Methods (dùng trong mọi test)

```python
await self.goto(url)                    # navigate
await self.click(selector, desc)        # click element
await self.fill(selector, value, desc)  # fill input
await self.wait_for_text(selector)      # wait + get text
await self.is_visible(selector)         # check visible
await self.screenshot(name)             # chụp ảnh
await self.wait_network_idle()          # chờ network
```

## Roles & Credentials (từ config)

- requestor: smdg.prestage@proton.me
- approver: nho531813@gmail.com
- steward: smdg.s4.qas@proton.me
- admin: P002465

## SAP UI5 Tips

- Trang tải chậm → luôn wait_for_text('#\_\_title3-inner', timeout=60000)
- Dynamic IDs → dùng [id*="partial"] thay vì id chính xác
- Dropdown SAP → là `<span>` label, không phải `<select>`
- Action menu → dùng query_selector_all() lấy phần tử đầu tiên
- Search → fill rồi keyboard.press("Enter")
- Shadow DOM → không cần pierce/ với Playwright mới

## SAP UI5 Busy Indicator — CRITICAL

SAP UI5 hiển thị busy indicator khi đang load data.
MUST wait for busy indicator to disappear before clicking:

```python
# Sau khi search, chờ busy indicator biến mất
async def wait_for_sap_ready(page, timeout=30000):
    """Chờ SAP UI5 table load xong (busy indicator biến mất)."""
    try:
        # Chờ busy indicator xuất hiện trước (nếu có)
        await page.wait_for_timeout(500)
        # Chờ busy indicator biến mất
        await page.wait_for_selector(
            '#__xmlview2--tableMyRequests-busyIndicator',
            state="hidden",
            timeout=timeout
        )
    except Exception:
        pass  # Nếu không có busy indicator thì OK
    await page.wait_for_timeout(500)  # Buffer thêm 500ms
```

⚠️ ALWAYS call wait_for_sap_ready() after:

- search/fill + Enter
- Any navigation
- Before clicking action buttons "..."

## TC001 Pattern (đã verified hoạt động)

1. goto(config.sap_base_url)
2. click('a[onclick="return newlogin();"]')
3. wait_for_text('#\_\_title3-inner', timeout=60000)
4. click('span.sapMITHTextContent:has-text("My Request")')
5. fill('#\_\_xmlview2--requestHistorySearchField-I', cr_number)
6. keyboard.press("Enter") + wait_network_idle()
7. buttons = query_selector_all('bdi:has-text("...")') → buttons[0].click()
8. click('div.sapUiMnuItmTxt:has-text("Copy request")')
9. verify: textarea[id*="idRqDescInput"], span[id*="idPriorityCombo-labelText"], etc.

# ATLAS Framework - Apply English Refactor
# Run from: D:\sap-test-hub
# Usage: .\apply_refactor.ps1

$ROOT = "D:\sap-test-hub"
$BACKUP = "D:\sap-test-hub-backup-$(Get-Date -Format 'yyyyMMdd_HHmmss')"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  ATLAS Framework - English Refactor" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Step 1: Backup
Write-Host "`n[1/3] Creating backup at: $BACKUP" -ForegroundColor Yellow
Copy-Item -Path $ROOT -Destination $BACKUP -Recurse -Exclude ".venv","__pycache__","*.pyc"
Write-Host "Backup complete." -ForegroundColor Green

# Step 2: Apply files
Write-Host "`n[2/3] Applying refactored files..." -ForegroundColor Yellow

$files = @(
    "config\config_manager.py",
    "core\auth_manager.py",
    "core\test_runner.py",
    "agents\test_generator.py",
    "app\streamlit_app.py",
    "app\pages\1_Projects.py",
    "app\pages\2_Input.py",
    "app\pages\3_Generate.py",
    "app\pages\4_Review.py",
    "app\pages\5_Run.py",
    "knowledge\sap_ui5_patterns.md",
    "knowledge\simplemdg_selectors.py",
    "projects\tc001_copy_request\pages\base_page.py",
    "projects\tc001_copy_request\pages\requestor_page.py",
    "projects\tc001_copy_request\tests\test_tc001_copy_request.py"
)

foreach ($f in $files) {
    $dest = Join-Path $ROOT $f
    Write-Host "  -> $f" -ForegroundColor Gray
}

Write-Host "`nPlease copy each refactored file from Claude to:" -ForegroundColor Yellow
Write-Host "  $ROOT" -ForegroundColor White

# Step 3: Git commit
Write-Host "`n[3/3] After copying files, commit to GitHub:" -ForegroundColor Yellow
Write-Host @"

  cd D:\sap-test-hub
  git add -A
  git commit -m "refactor: convert all code, UI, prompts to English"
  git push

"@ -ForegroundColor White

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Done! Verify with: streamlit run app\streamlit_app.py" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

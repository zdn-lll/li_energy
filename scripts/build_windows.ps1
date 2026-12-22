param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

& $Python -m pip install -r requirements.txt
& $Python -m pip install "pyinstaller>=6.0" "pywebview>=6.0"

& $Python -m PyInstaller `
    --noconfirm --clean --onefile --windowed `
    --name "LiEnergyLedger" `
    --icon "assets/app.ico" `
    --add-data "li_energy/static;li_energy/static" `
    --add-data "assets/app.ico;assets" `
    --collect-all webview `
    --collect-all clr_loader `
    --hidden-import webview.platforms.edgechromium `
    --hidden-import webview.platforms.winforms `
    --hidden-import webview.platforms.win32 `
    "desktop.py"

Write-Host "Built: $root\dist\LiEnergyLedger.exe"

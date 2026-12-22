param(
    [string]$BuildPython = $env:LI_ENERGY_BUILD_PYTHON
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath (Join-Path $root "android")

if (-not $env:JAVA_HOME) {
    $candidate = "C:\Program Files\Android\Android Studio\jbr"
    if (Test-Path -LiteralPath $candidate) { $env:JAVA_HOME = $candidate }
}
if (-not $env:ANDROID_HOME) {
    $candidate = Join-Path $env:LOCALAPPDATA "Android\Sdk"
    if (Test-Path -LiteralPath $candidate) { $env:ANDROID_HOME = $candidate }
}
if (-not $BuildPython) {
    $found = Get-Command python -ErrorAction SilentlyContinue
    if ($found) { $BuildPython = $found.Source }
}
if (-not $BuildPython) {
    throw "Set LI_ENERGY_BUILD_PYTHON to a Python 3.12 executable (Chaquopy build-time requirement)."
}
if (-not (Test-Path -LiteralPath (Join-Path $pwd "local.properties"))) {
    if (-not $env:ANDROID_HOME) { throw "ANDROID_HOME is not set." }
    $sdk = ($env:ANDROID_HOME -replace '\\','/')
    Set-Content -LiteralPath "local.properties" -Value "sdk.dir=$sdk" -Encoding ascii
}

$env:LI_ENERGY_BUILD_PYTHON = $BuildPython
& .\gradlew.bat --no-daemon assembleRelease
if ($LASTEXITCODE -ne 0) { throw "Gradle build failed." }

$source = Join-Path $root "android\app\build\outputs\apk\release\app-release.apk"
$target = Join-Path $root "dist\LiEnergyLedger-android.apk"
Copy-Item -LiteralPath $source -Destination $target -Force
Write-Host "Built: $target"

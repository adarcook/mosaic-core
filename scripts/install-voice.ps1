# Run from a checkout of experiment/second-brain-voice.
[CmdletBinding()]
param(
    [ValidateRange(1,65535)][int]$Port = 17493,
    [string]$ProfileId,
    [switch]$WithN8n,
    [switch]$Talk
)
$ErrorActionPreference = "Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    foreach ($tool in "git", "py", "nvidia-smi") {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
            throw "Missing $tool. See docs/VOICE.md."
        }
    }
    nvidia-smi "--query-gpu=name" "--format=csv"
    if ($LASTEXITCODE) { throw "Check the NVIDIA driver." }
    py -3.12 --version
    if ($LASTEXITCODE) { throw "Install Python 3.12 x64 with the launcher." }

    if (-not (Get-Command codex -ErrorAction SilentlyContinue)) {
        npm.cmd install --global "@openai/codex"
        if ($LASTEXITCODE) { throw "Codex installation failed. Check Node.js and npm." }
    }
    if ($WithN8n -and -not (Get-Command n8n -ErrorAction SilentlyContinue)) {
        try {
            $nodeVersion = node.exe --version
            if ($LASTEXITCODE -or $nodeVersion -notmatch '^v(\d+)\.') {
                throw "Cannot determine Node.js version."
            }
            if ([int]$Matches[1] -lt 24) {
                throw "n8n 2.50.9 requires Node.js >=24.0.0. Found $nodeVersion."
            }
            Write-Host "Installing n8n 2.50.9 with Node.js $nodeVersion"
            npm.cmd install --global n8n@2.50.9
            if ($LASTEXITCODE) {
                throw "npm exited with code $LASTEXITCODE. See npm errors above."
            }
        }
        catch {
            Write-Warning "Skipping optional n8n setup. $_ Continuing with voice setup."
        }
    }

    & .\scripts\setup-windows.ps1
    if ($LASTEXITCODE) { throw "Core setup failed." }
    $python = ".\.venv\Scripts\python.exe"
    & $python -m pip install -e ".[voice]"
    if ($LASTEXITCODE) { throw "Voice dependencies failed." }
    & $python -m pip check
    if ($LASTEXITCODE) { throw "Dependency conflict." }
    & $python -m pytest -q
    if ($LASTEXITCODE) { throw "Tests failed." }

    $options = @("--port", "$Port")
    if ($ProfileId) { $options += @("--profile", $ProfileId) }
    Write-Host "Check sends a fixed Hebrew test phrase to Codex and plays VoiceBox audio."
    & $python -m mosaic_core.voice check @options
    if ($LASTEXITCODE) { throw "Voice check failed. See docs/VOICE.md for retry commands." }
    if ($Talk) {
        & $python -m mosaic_core.voice talk @options
        if ($LASTEXITCODE) { throw "Voice turn failed." }
    }
}
finally {
    Pop-Location
}

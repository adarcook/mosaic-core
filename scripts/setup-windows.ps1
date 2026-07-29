$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "Checking Git..."
git --version | Out-Host

Write-Host "Checking Python 3.12..."
py -3.12 --version | Out-Host

Write-Host "Initializing Mosaic contracts submodule..."
git submodule update --init --recursive

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment..."
    py -3.12 -m venv .venv
}

$Python = Join-Path $Root ".venv\Scripts\python.exe"

Write-Host "Installing Mosaic Core and development dependencies..."
& $Python -m pip install --upgrade pip
& $Python -m pip install -e ".[dev]"

Write-Host "Validating pinned contracts..."
& $Python -c "from mosaic_core.contracts import ContractRegistry; ContractRegistry().validate_contract_examples(); print('Contracts are valid.')"

Write-Host "Running tests..."
& $Python -m pytest

Write-Host "Mosaic Core Windows setup completed."

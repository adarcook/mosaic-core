$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run scripts\setup-windows.ps1 first."
}

Set-Location $Root
& $Python -c "from mosaic_core.contracts import ContractRegistry; ContractRegistry().validate_contract_examples(); print('Contracts are valid.')"

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

git submodule update --init --recursive
Push-Location "contracts\mosaic-contracts"
git fetch origin
git checkout main
git pull --ff-only origin main
$ContractsCommit = git rev-parse HEAD
Pop-Location

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (Test-Path $Python) {
    & $Python -c "from mosaic_core.contracts import ContractRegistry; ContractRegistry().validate_contract_examples(); print('Contracts are valid.')"
} else {
    Write-Warning "Virtual environment not found; validation skipped. Run scripts\setup-windows.ps1."
}

Write-Host "Contracts updated to $ContractsCommit"
Write-Host "Review git diff and commit the submodule pointer when ready."

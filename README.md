# Mosaic Core

Mosaic Core is an existing optional local processing and analysis foundation. It is not the authoritative Pixel memory store and not a prerequisite for the current Personal Second Brain P0. Read the [single live task](https://github.com/adarcook/mosaic-docs/blob/main/engineering/CURRENT_TASK.md) for current product direction. Main is the working baseline. The Windows setup below remains available for Core-specific work, not a required step for the Pixel demo. Core consumes versioned contracts from the `mosaic-contracts` submodule.

## Windows 11 installation

### Requirements

Install these tools before cloning the repository:

- Git for Windows;
- Python 3.12 with the Python launcher (`py`);
- PowerShell 7 or Windows PowerShell 5.1.

Verify them in PowerShell:

```powershell
git --version
py -3.12 --version
$PSVersionTable.PSVersion
```

If script execution is blocked for the current terminal, allow locally downloaded scripts for this session only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

This does not permanently change the machine-wide execution policy.

## Install the merged Windows foundation

For Core-only work, use main:

```powershell
cd C:\path\where\you\keep\projects

git clone --recurse-submodules https://github.com/adarcook/mosaic-core.git
cd mosaic-core
.\scripts\setup-windows.ps1
```

The `--recurse-submodules` option is important. It checks out the exact `mosaic-contracts` commit pinned by Mosaic Core.

## Existing clone

If `mosaic-core` was cloned without submodules, or before the submodule was introduced:

```powershell
cd C:\path\to\mosaic-core

git pull
git submodule sync --recursive
git submodule update --init --recursive
.\scripts\setup-windows.ps1
```

Use old branches only as historical references; the Windows foundation PR #1 is already merged.

## Manual environment activation

The setup script creates a virtual environment at `.venv`.

Activate it manually when needed:

```powershell
.\.venv\Scripts\Activate.ps1
```

Deactivate it with:

```powershell
deactivate
```

The project scripts invoke `.venv\Scripts\python.exe` directly, so manual activation is not required for normal validation.

## Validate the installation

Run contract validation independently:

```powershell
.\scripts\validate-contracts.ps1
```

Run the test suite independently:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Confirm that the submodule is initialized and pinned:

```powershell
git submodule status
```

The output should show a commit hash followed by:

```text
contracts/mosaic-contracts
```

A leading `-` means the submodule was not initialized. Run:

```powershell
git submodule update --init --recursive
```

## Updating contracts later

Update the submodule to the current `mosaic-contracts/main`, validate it, and leave the new gitlink ready for review:

```powershell
.\scripts\update-contracts.ps1
```

Then inspect the change:

```powershell
git status
git diff --submodule
```

The update script deliberately does not create a commit automatically. A contracts update should be reviewed and committed as an intentional Mosaic Core change.

## Troubleshooting

### `py -3.12` is not found

Install Python 3.12 and ensure the Python launcher is selected during installation. Then open a new PowerShell terminal and run:

```powershell
py -3.12 --version
```

### PowerShell refuses to run a script

For the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then rerun the script.

### The contracts directory is empty

Run:

```powershell
git submodule sync --recursive
git submodule update --init --recursive
```

### Reset the Python environment

Close programs using the virtual environment, then run:

```powershell
Remove-Item -Recurse -Force .venv
.\scripts\setup-windows.ps1
```

## Contract integration

`contracts/mosaic-contracts` is a real Git submodule pinned to a specific commit. Core loads schemas and examples from the local checkout; it never downloads schemas while processing a request.

The initial registry maps:

- `nutrition.meal.recorded` version `1` to `meal-record.v1.schema.json`;
- `nutrition.meal.updated` version `1` to the same payload schema;
- `inventory.consumption.requested` version `1` to `consumption-request.v1.schema.json`.

## Current scope

This foundation PR provides local Windows setup, submodule initialization, schema loading, registry lookup, and validation tests. It does not yet expose the sync HTTP endpoint or persist events.

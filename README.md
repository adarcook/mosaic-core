# Mosaic Core

Mosaic Core is the local personal-intelligence layer of the Mosaic ecosystem. Phase 1 runs directly on the Windows 11 home computer and consumes versioned contracts from the `mosaic-contracts` Git submodule.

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

## Test the current pull request before merge

PR #1 is currently on branch `agent/windows-contract-foundation`. To test that exact code on the Windows 11 Core computer:

```powershell
cd C:\path\where\you\keep\projects

git clone --branch agent/windows-contract-foundation --recurse-submodules `
  https://github.com/adarcook/mosaic-core.git

cd mosaic-core
.\scripts\setup-windows.ps1
```

The setup script will:

1. verify Git and Python 3.12;
2. initialize and update Git submodules;
3. create `.venv` when it does not exist;
4. upgrade `pip`;
5. install Mosaic Core and its development dependencies;
6. load and validate the schemas from `mosaic-contracts`;
7. validate the canonical contract examples;
8. run the pytest test suite.

A successful run ends without a PowerShell error and reports passing validation and tests.

## Install after the pull request is merged

After the Windows foundation is merged into `main`, use:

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

To test the PR branch in an existing clone:

```powershell
git fetch origin
git switch agent/windows-contract-foundation
git pull --ff-only origin agent/windows-contract-foundation
git submodule sync --recursive
git submodule update --init --recursive
.\scripts\setup-windows.ps1
```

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

# Mosaic Core

Mosaic Core is the local personal-intelligence layer of the Mosaic ecosystem. Phase 1 runs directly on the Windows 11 home computer and consumes versioned contracts from the `mosaic-contracts` Git submodule.

## Windows 11 setup

Requirements:

- Git for Windows
- Python 3.12 available through the `py` launcher
- PowerShell 7 or Windows PowerShell 5.1

Clone with the contracts submodule:

```powershell
git clone --recurse-submodules https://github.com/adarcook/mosaic-core.git
cd mosaic-core
.\scripts\setup-windows.ps1
```

For an existing clone:

```powershell
git submodule update --init --recursive
.\scripts\setup-windows.ps1
```

Validate the pinned contracts at any time:

```powershell
.\scripts\validate-contracts.ps1
```

Update the submodule to the current `mosaic-contracts/main`, validate it, review the diff, and then commit the changed gitlink:

```powershell
.\scripts\update-contracts.ps1
```

The update script deliberately does not create a commit automatically.

## Contract integration

`contracts/mosaic-contracts` is a real Git submodule pinned to a specific commit. Core loads schemas and examples from the local checkout; it never downloads schemas while processing a request.

The initial registry maps:

- `nutrition.meal.recorded` version `1` to `meal-record.v1.schema.json`
- `nutrition.meal.updated` version `1` to the same payload schema
- `inventory.consumption.requested` version `1` to `consumption-request.v1.schema.json`

## Current scope

This foundation PR provides local Windows setup, submodule initialization, schema loading, registry lookup, and validation tests. It does not yet expose the sync HTTP endpoint or persist events.

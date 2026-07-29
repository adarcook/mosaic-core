from pathlib import Path

import pytest

from mosaic_core.contracts import ContractRegistry, ContractsError


def test_contract_examples_validate() -> None:
    ContractRegistry().validate_contract_examples()


def test_unknown_event_version_is_rejected() -> None:
    registry = ContractRegistry()
    with pytest.raises(ContractsError, match="Unsupported contract"):
        registry.validator_for("nutrition.meal.recorded", 2)


def test_missing_submodule_has_clear_error(tmp_path: Path) -> None:
    registry = ContractRegistry(repository_root=tmp_path)
    with pytest.raises(ContractsError, match="git submodule update"):
        registry.ensure_available()

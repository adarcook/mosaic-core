from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource


class ContractsError(RuntimeError):
    """Raised when the contracts checkout or a contract payload is invalid."""


@dataclass(frozen=True)
class ContractKey:
    event_type: str
    event_version: int


class ContractRegistry:
    def __init__(self, repository_root: Path | None = None) -> None:
        self.repository_root = repository_root or Path(__file__).resolve().parents[2]
        self.contracts_root = self.repository_root / "contracts" / "mosaic-contracts"
        self.schemas_root = self.contracts_root / "schemas"
        self.examples_root = self.contracts_root / "examples"
        self._registry: Registry | None = None
        self._validators: dict[ContractKey, Draft202012Validator] = {}

    def ensure_available(self) -> None:
        if not self.schemas_root.is_dir():
            raise ContractsError(
                "Mosaic contracts submodule is missing. Run: "
                "git submodule update --init --recursive"
            )

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ContractsError(f"Contract file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise ContractsError(f"Invalid JSON in contract file {path}: {exc}") from exc

    def build_resource_registry(self) -> Registry:
        self.ensure_available()
        registry = Registry()
        for path in sorted(self.schemas_root.rglob("*.schema.json")):
            schema = self._read_json(path)
            schema_id = schema.get("$id")
            if not isinstance(schema_id, str) or not schema_id:
                raise ContractsError(f"Schema has no valid $id: {path}")
            Draft202012Validator.check_schema(schema)
            registry = registry.with_resource(schema_id, Resource.from_contents(schema))
        self._registry = registry
        return registry

    def _schema_path_for(self, key: ContractKey) -> Path:
        mapping = {
            ContractKey("nutrition.meal.recorded", 1): self.schemas_root / "nutrition" / "meal-record.v1.schema.json",
            ContractKey("nutrition.meal.updated", 1): self.schemas_root / "nutrition" / "meal-record.v1.schema.json",
            ContractKey("inventory.consumption.requested", 1): self.schemas_root / "inventory" / "consumption-request.v1.schema.json",
        }
        try:
            return mapping[key]
        except KeyError as exc:
            raise ContractsError(
                f"Unsupported contract: {key.event_type} v{key.event_version}"
            ) from exc

    def validator_for(self, event_type: str, event_version: int) -> Draft202012Validator:
        key = ContractKey(event_type, event_version)
        if key not in self._validators:
            registry = self._registry or self.build_resource_registry()
            schema = self._read_json(self._schema_path_for(key))
            self._validators[key] = Draft202012Validator(schema, registry=registry)
        return self._validators[key]

    def validate_payload(
        self,
        event_type: str,
        event_version: int,
        payload: dict[str, Any],
    ) -> None:
        errors = sorted(
            self.validator_for(event_type, event_version).iter_errors(payload),
            key=lambda error: list(error.absolute_path),
        )
        if errors:
            details = "; ".join(
                f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
                for error in errors
            )
            raise ContractsError(details)

    def validate_contract_examples(self) -> None:
        meal = self._read_json(self.examples_root / "nutrition" / "meal-record.v1.json")
        self.validate_payload("nutrition.meal.recorded", 1, meal)

        batch = self._read_json(self.examples_root / "sync" / "meal-recorded-batch.v1.json")
        batch_schema = self._read_json(self.schemas_root / "sync" / "sync-batch.v1.schema.json")
        registry = self._registry or self.build_resource_registry()
        errors = list(Draft202012Validator(batch_schema, registry=registry).iter_errors(batch))
        if errors:
            raise ContractsError("; ".join(error.message for error in errors))

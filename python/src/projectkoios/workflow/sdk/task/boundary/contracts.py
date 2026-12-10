"""Exact payload, result, unit-result, and error boundary contracts."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from .._task_contract_validation import validate_candidate_contract_version
from ..payloads import WorkflowTaskPayloadContract

_ERROR_CODE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskPayloadResultContract(BaseTypedRecord):
    """Declare one method result carrying an exact typed payload."""

    payload_contract: WorkflowTaskPayloadContract

    def __post_init__(self) -> None:
        """Validate the exact payload contract."""
        super().__post_init__()
        if type(self.payload_contract) is not WorkflowTaskPayloadContract:
            raise TypeError("payload_contract must be WorkflowTaskPayloadContract")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact payload-result contract state."""
        return {"payload_contract": self.payload_contract}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one payload-result contract from typed state."""
        if set(values) != {"payload_contract"}:
            raise ValueError(
                "payload result contract fields do not match the closed schema"
            )
        return cls(
            payload_contract=WorkflowTaskPayloadContract.from_dict(
                _require_mapping(
                    value=values["payload_contract"],
                    label="payload_contract",
                )
            )
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskUnitResultContract(BaseTypedRecord):
    """Represent the explicit result contract for no domain value."""

    contract_version: str

    def __post_init__(self) -> None:
        """Validate the exact Task contract version."""
        super().__post_init__()
        validate_candidate_contract_version(self.contract_version)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact unit-result contract state."""
        return {"contract_version": self.contract_version}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one unit-result contract from typed state."""
        if set(values) != {"contract_version"}:
            raise ValueError(
                "unit result contract fields do not match the closed schema"
            )
        contract_version = values["contract_version"]
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a string")
        return cls(contract_version=contract_version)


type TaskResultContract = TaskPayloadResultContract | TaskUnitResultContract


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskErrorContract(BaseTypedRecord):
    """Declare one named typed alternative in a closed method error union."""

    error_code: str
    payload_contract: WorkflowTaskPayloadContract
    contract_version: str

    def __post_init__(self) -> None:
        """Validate the stable error code and exact typed payload contract."""
        super().__post_init__()
        if type(self.error_code) is not str:
            raise TypeError("error_code must be a string")
        if (
            len(self.error_code) > 128
            or not self.error_code.isascii()
            or _ERROR_CODE.fullmatch(self.error_code) is None
        ):
            raise ValueError("error_code must be a bounded semantic slug")
        if type(self.payload_contract) is not WorkflowTaskPayloadContract:
            raise TypeError("payload_contract must be WorkflowTaskPayloadContract")
        validate_candidate_contract_version(self.contract_version)

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact error-contract state."""
        return {
            "error_code": self.error_code,
            "payload_contract": self.payload_contract,
            "contract_version": self.contract_version,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one error contract from exact typed state."""
        expected = {"error_code", "payload_contract", "contract_version"}
        if set(values) != expected:
            raise ValueError("error contract fields do not match the closed schema")
        error_code = values["error_code"]
        contract_version = values["contract_version"]
        if type(error_code) is not str:
            raise TypeError("error_code must be a string")
        if type(contract_version) is not str:
            raise TypeError("contract_version must be a string")
        return cls(
            error_code=error_code,
            payload_contract=WorkflowTaskPayloadContract.from_dict(
                _require_mapping(
                    value=values["payload_contract"],
                    label="payload_contract",
                )
            ),
            contract_version=contract_version,
        )


def _require_mapping(
    *,
    value: SerializableValue,
    label: str,
) -> Mapping[str, SerializableValue]:
    """Require one decoded typed mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(f"{label} must be a mapping")
    return value


__all__: tuple[str, ...] = ()

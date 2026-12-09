"""Immutable constructor and method boundaries for Workflow SDK Tasks."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Self

from projectkoios.serialization.enums import StrWireEnum
from projectkoios.serialization.records import BaseTypedRecord
from projectkoios.serialization.typed_values import SerializableValue

from projectkoios.petrinet.cpn.transition.name import CpnTransitionName

from ...cpn.names import CpnFragmentPortName
from .._content_identity import content_identity
from .._task_contract_validation import validate_candidate_contract_version
from ..payloads import WorkflowTaskPayloadContract
from .contracts import (
    TaskErrorContract,
    TaskPayloadResultContract,
    TaskResultContract,
    TaskUnitResultContract,
)
from .identities import (
    TaskConstructorBoundaryIdentity,
    TaskMethodBoundaryIdentity,
)

_CONSTRUCTOR_PREFIX = "projectkoios.workflow.task-constructor-boundary:1:"
_METHOD_PREFIX = "projectkoios.workflow.task-method-boundary:1:"
_ROLE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_METHOD_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_MAX_BOUNDARY_PORTS = 64


class TaskResultKind(StrWireEnum):
    """Closed result-boundary contract variants."""

    PAYLOAD = "PAYLOAD"
    UNIT = "UNIT"


class TaskMethodRouteKind(StrWireEnum):
    """Closed execution routes for one declared Task method."""

    PURE = "PURE"
    EFFECTFUL = "EFFECTFUL"


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskArgumentPort(BaseTypedRecord):
    """Declare one ordered typed argument at one fragment input port."""

    role: str
    ordinal: int
    payload_contract: WorkflowTaskPayloadContract
    port_name: CpnFragmentPortName

    def __post_init__(self) -> None:
        """Validate one exact argument-to-port boundary."""
        super().__post_init__()
        _validate_role(value=self.role, label="role")
        if type(self.ordinal) is not int:
            raise TypeError("ordinal must be an integer")
        if not 0 <= self.ordinal < _MAX_BOUNDARY_PORTS:
            raise ValueError(f"ordinal must be in [0, {_MAX_BOUNDARY_PORTS})")
        if type(self.payload_contract) is not WorkflowTaskPayloadContract:
            raise TypeError("payload_contract must be WorkflowTaskPayloadContract")
        if type(self.port_name) is not CpnFragmentPortName:
            raise TypeError("port_name must be CpnFragmentPortName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact argument-boundary state."""
        return {
            "role": self.role,
            "ordinal": self.ordinal,
            "payload_contract": self.payload_contract,
            "port_name": self.port_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one argument boundary from exact typed state."""
        expected = {"role", "ordinal", "payload_contract", "port_name"}
        if set(values) != expected:
            raise ValueError("argument boundary fields do not match the closed schema")
        role = _require_string(value=values["role"], label="role")
        ordinal = values["ordinal"]
        if type(ordinal) is not int:
            raise TypeError("ordinal must be an integer")
        return cls(
            role=role,
            ordinal=ordinal,
            payload_contract=WorkflowTaskPayloadContract.from_dict(
                _require_mapping(
                    value=values["payload_contract"],
                    label="payload_contract",
                )
            ),
            port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["port_name"],
                    label="port_name",
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskResultPort(BaseTypedRecord):
    """Declare one payload or unit result contract at a fragment exit."""

    contract: TaskResultContract
    port_name: CpnFragmentPortName

    def __post_init__(self) -> None:
        """Validate the closed result contract and terminal success port."""
        super().__post_init__()
        if type(self.contract) not in {
            TaskPayloadResultContract,
            TaskUnitResultContract,
        }:
            raise TypeError("contract must be a closed Task result contract")
        if type(self.port_name) is not CpnFragmentPortName:
            raise TypeError("port_name must be CpnFragmentPortName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact result-boundary state with an explicit discriminant."""
        kind = (
            TaskResultKind.PAYLOAD
            if type(self.contract) is TaskPayloadResultContract
            else TaskResultKind.UNIT
        )
        return {
            "kind": kind.to_wire(),
            "contract": self.contract,
            "port_name": self.port_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one closed result boundary from exact typed state."""
        expected = {"kind", "contract", "port_name"}
        if set(values) != expected:
            raise ValueError("result boundary fields do not match the closed schema")
        kind = TaskResultKind.from_wire(
            _require_string(value=values["kind"], label="kind")
        )
        contract_mapping = _require_mapping(value=values["contract"], label="contract")
        contract: TaskResultContract
        if kind is TaskResultKind.PAYLOAD:
            contract = TaskPayloadResultContract.from_dict(contract_mapping)
        else:
            contract = TaskUnitResultContract.from_dict(contract_mapping)
        return cls(
            contract=contract,
            port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["port_name"],
                    label="port_name",
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskErrorPort(BaseTypedRecord):
    """Declare one typed error alternative at one exact exit port."""

    contract: TaskErrorContract
    port_name: CpnFragmentPortName

    def __post_init__(self) -> None:
        """Validate the exact error contract and port name."""
        super().__post_init__()
        if type(self.contract) is not TaskErrorContract:
            raise TypeError("contract must be TaskErrorContract")
        if type(self.port_name) is not CpnFragmentPortName:
            raise TypeError("port_name must be CpnFragmentPortName")

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact error-boundary state."""
        return {
            "contract": self.contract,
            "port_name": self.port_name,
        }

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one error boundary from exact typed state."""
        if set(values) != {"contract", "port_name"}:
            raise ValueError("error boundary fields do not match the closed schema")
        return cls(
            contract=TaskErrorContract.from_dict(
                _require_mapping(value=values["contract"], label="contract")
            ),
            port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["port_name"],
                    label="port_name",
                )
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskConstructorBoundary(BaseTypedRecord):
    """Describe the single canonical entry boundary of one SDK Task."""

    identity: TaskConstructorBoundaryIdentity = field(init=False)
    arguments: tuple[TaskArgumentPort, ...]
    initial_control_port_name: CpnFragmentPortName
    admission_errors: tuple[TaskErrorPort, ...]
    contract_version: str

    def __post_init__(self) -> None:
        """Validate the closed constructor boundary and derive its identity."""
        super().__post_init__()
        _validate_arguments(self.arguments)
        if type(self.initial_control_port_name) is not CpnFragmentPortName:
            raise TypeError("initial_control_port_name must be CpnFragmentPortName")
        _validate_errors(self.admission_errors, label="admission_errors")
        _validate_unique_ports(
            arguments=self.arguments,
            control=self.initial_control_port_name,
            result=None,
            errors=self.admission_errors,
        )
        validate_candidate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            TaskConstructorBoundaryIdentity(
                content_identity(
                    prefix=_CONSTRUCTOR_PREFIX,
                    values=self._identity_mapping(),
                )
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        """Return semantic state covered by the constructor identity."""
        return {
            "arguments": self.arguments,
            "initial_control_port_name": self.initial_control_port_name,
            "admission_errors": self.admission_errors,
            "contract_version": self.contract_version,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact constructor-boundary state."""
        return {"identity": self.identity, **self._identity_mapping()}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one constructor boundary and verify its identity."""
        expected = {
            "identity",
            "arguments",
            "initial_control_port_name",
            "admission_errors",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError(
                "constructor boundary fields do not match the closed schema"
            )
        contract_version = _require_string(
            value=values["contract_version"], label="contract_version"
        )
        represented_identity = TaskConstructorBoundaryIdentity.from_dict(
            _require_mapping(value=values["identity"], label="identity")
        )
        boundary = cls(
            arguments=_arguments_from_value(values["arguments"]),
            initial_control_port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["initial_control_port_name"],
                    label="initial_control_port_name",
                )
            ),
            admission_errors=_errors_from_value(values["admission_errors"]),
            contract_version=contract_version,
        )
        if boundary.identity != represented_identity:
            raise ValueError("constructor boundary identity differs from its content")
        return boundary


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskMethodBoundary(BaseTypedRecord):
    """Declare one named request-and-terminal boundary of an SDK Task."""

    identity: TaskMethodBoundaryIdentity = field(init=False)
    method_name: str
    arguments: tuple[TaskArgumentPort, ...]
    request_port_name: CpnFragmentPortName
    transition_name: CpnTransitionName
    result: TaskResultPort
    errors: tuple[TaskErrorPort, ...]
    route_kind: TaskMethodRouteKind
    contract_version: str

    def __post_init__(self) -> None:
        """Validate the closed method boundary and derive its identity."""
        super().__post_init__()
        if type(self.method_name) is not str:
            raise TypeError("method_name must be a string")
        if (
            len(self.method_name) > 128
            or not self.method_name.isascii()
            or _METHOD_NAME.fullmatch(self.method_name) is None
        ):
            raise ValueError("method_name must be a bounded Python-style name")
        _validate_arguments(self.arguments)
        if type(self.request_port_name) is not CpnFragmentPortName:
            raise TypeError("request_port_name must be CpnFragmentPortName")
        if type(self.transition_name) is not CpnTransitionName:
            raise TypeError("transition_name must be CpnTransitionName")
        if type(self.result) is not TaskResultPort:
            raise TypeError("result must be TaskResultPort")
        _validate_errors(self.errors, label="errors")
        if type(self.route_kind) is not TaskMethodRouteKind:
            raise TypeError("route_kind must be TaskMethodRouteKind")
        _validate_unique_ports(
            arguments=self.arguments,
            control=self.request_port_name,
            result=self.result.port_name,
            errors=self.errors,
        )
        validate_candidate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            TaskMethodBoundaryIdentity(
                content_identity(
                    prefix=_METHOD_PREFIX,
                    values=self._identity_mapping(),
                )
            ),
        )

    def _identity_mapping(self) -> Mapping[str, SerializableValue]:
        """Return semantic state covered by the method identity."""
        return {
            "method_name": self.method_name,
            "arguments": self.arguments,
            "request_port_name": self.request_port_name,
            "transition_name": self.transition_name,
            "result": self.result,
            "errors": self.errors,
            "route_kind": self.route_kind.to_wire(),
            "contract_version": self.contract_version,
        }

    def _mapping(self) -> Mapping[str, SerializableValue]:
        """Return exact method-boundary state."""
        return {"identity": self.identity, **self._identity_mapping()}

    @classmethod
    def from_mapping(
        cls,
        values: Mapping[str, SerializableValue],
    ) -> Self:
        """Reconstruct one method boundary and verify its identity."""
        expected = {
            "identity",
            "method_name",
            "arguments",
            "request_port_name",
            "transition_name",
            "result",
            "errors",
            "route_kind",
            "contract_version",
        }
        if set(values) != expected:
            raise ValueError("method boundary fields do not match the closed schema")
        represented_identity = TaskMethodBoundaryIdentity.from_dict(
            _require_mapping(value=values["identity"], label="identity")
        )
        boundary = cls(
            method_name=_require_string(
                value=values["method_name"], label="method_name"
            ),
            arguments=_arguments_from_value(values["arguments"]),
            request_port_name=CpnFragmentPortName.from_dict(
                _require_mapping(
                    value=values["request_port_name"],
                    label="request_port_name",
                )
            ),
            transition_name=CpnTransitionName.from_dict(
                _require_mapping(
                    value=values["transition_name"],
                    label="transition_name",
                )
            ),
            result=TaskResultPort.from_dict(
                _require_mapping(value=values["result"], label="result")
            ),
            errors=_errors_from_value(values["errors"]),
            route_kind=TaskMethodRouteKind.from_wire(
                _require_string(value=values["route_kind"], label="route_kind")
            ),
            contract_version=_require_string(
                value=values["contract_version"], label="contract_version"
            ),
        )
        if boundary.identity != represented_identity:
            raise ValueError("method boundary identity differs from its content")
        return boundary


def _validate_role(*, value: str, label: str) -> None:
    """Validate one bounded semantic argument role."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    if len(value) > 128 or not value.isascii() or _ROLE.fullmatch(value) is None:
        raise ValueError(f"{label} must be a bounded semantic slug")


def _validate_arguments(arguments: tuple[TaskArgumentPort, ...]) -> None:
    """Validate one complete canonically ordered argument inventory."""
    if type(arguments) is not tuple or any(
        type(item) is not TaskArgumentPort for item in arguments
    ):
        raise TypeError("arguments must be a tuple of TaskArgumentPort")
    if len(arguments) > _MAX_BOUNDARY_PORTS:
        raise ValueError(f"arguments exceeds {_MAX_BOUNDARY_PORTS} entries")
    if tuple(item.ordinal for item in arguments) != tuple(range(len(arguments))):
        raise ValueError("argument ordinals must be contiguous canonical order")
    if len({item.role for item in arguments}) != len(arguments):
        raise ValueError("argument roles must be unique")
    if len({item.port_name for item in arguments}) != len(arguments):
        raise ValueError("argument port names must be unique")


def _validate_errors(
    errors: tuple[TaskErrorPort, ...],
    *,
    label: str,
) -> None:
    """Validate one canonically ordered closed error union."""
    if type(errors) is not tuple or any(
        type(item) is not TaskErrorPort for item in errors
    ):
        raise TypeError(f"{label} must be a tuple of TaskErrorPort")
    if len(errors) > _MAX_BOUNDARY_PORTS:
        raise ValueError(f"{label} exceeds {_MAX_BOUNDARY_PORTS} entries")
    codes = tuple(item.contract.error_code for item in errors)
    if len(set(codes)) != len(codes):
        raise ValueError(f"{label} error codes must be unique")
    if codes != tuple(sorted(codes)):
        raise ValueError(f"{label} must use canonical error-code order")


def _validate_unique_ports(
    *,
    arguments: tuple[TaskArgumentPort, ...],
    control: CpnFragmentPortName,
    result: CpnFragmentPortName | None,
    errors: tuple[TaskErrorPort, ...],
) -> None:
    """Reject overlapping input, control, result, and error ports."""
    ports = tuple(item.port_name for item in arguments) + (control,)
    if result is not None:
        ports += (result,)
    ports += tuple(item.port_name for item in errors)
    if len(set(ports)) != len(ports):
        raise ValueError("boundary port names must be unique")


def _arguments_from_value(value: SerializableValue) -> tuple[TaskArgumentPort, ...]:
    """Reconstruct one tuple of argument boundaries."""
    if type(value) is not tuple:
        raise TypeError("arguments must be a tuple")
    return tuple(
        TaskArgumentPort.from_dict(
            _require_mapping(value=item, label="argument boundary")
        )
        for item in value
    )


def _errors_from_value(value: SerializableValue) -> tuple[TaskErrorPort, ...]:
    """Reconstruct one tuple of error boundaries."""
    if type(value) is not tuple:
        raise TypeError("errors must be a tuple")
    return tuple(
        TaskErrorPort.from_dict(_require_mapping(value=item, label="error boundary"))
        for item in value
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


def _require_string(*, value: SerializableValue, label: str) -> str:
    """Require one exact built-in string."""
    if type(value) is not str:
        raise TypeError(f"{label} must be a string")
    return value


__all__: tuple[str, ...] = ()

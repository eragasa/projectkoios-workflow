"""Immutable provenance for one Workflow compiler implementation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCompilerDescriptorIdentity,
    WorkflowCompilerIdentity,
)

from ._execution_plan_validation import (
    validate_contract_version,
    validate_plan_sha256,
    validate_version,
)

_SERIALIZER = TypedJsonMappingSerializer()
_COMPILER_DESCRIPTOR_PREFIX = "projectkoios.workflow.compiler-descriptor:1:"


def _content_identity(values: dict[str, SerializableValue]) -> str:
    return (
        _COMPILER_DESCRIPTOR_PREFIX
        + hashlib.sha256(_SERIALIZER.serialize(values)).hexdigest()
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCompilerDescriptor:
    """Close the exact compiler implementation used for one plan."""

    identity: WorkflowCompilerDescriptorIdentity = field(init=False)
    compiler_identity: WorkflowCompilerIdentity
    compiler_version: str
    compiler_distribution_sha256: str
    contract_version: str

    def __post_init__(self) -> None:
        if type(self.compiler_identity) is not WorkflowCompilerIdentity:
            raise TypeError(
                "compiler_identity must be WorkflowCompilerIdentity"
            )
        validate_version(self.compiler_version, "compiler_version")
        validate_plan_sha256(
            self.compiler_distribution_sha256,
            "compiler_distribution_sha256",
        )
        validate_contract_version(self.contract_version)
        object.__setattr__(
            self,
            "identity",
            WorkflowCompilerDescriptorIdentity(
                _content_identity(
                    {
                        "compiler_identity": self.compiler_identity.value,
                        "compiler_version": self.compiler_version,
                        "compiler_distribution_sha256": (
                            self.compiler_distribution_sha256
                        ),
                        "contract_version": self.contract_version,
                    }
                )
            ),
        )


__all__: tuple[str, ...] = ()

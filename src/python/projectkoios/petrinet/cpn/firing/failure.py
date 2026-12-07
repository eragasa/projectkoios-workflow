"""Closed CPN firing failure records."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from ..validation import CpnValidationIssue as _CpnValidationIssue
from .result.identity import (
    CpnFiringResultContentIdentity as _CpnFiringResultContentIdentity,
)


class CpnFiringFailureCode(StrEnum):
    """Closed pure-firing failure codes."""

    INVALID_DEFINITION = "invalid_definition"
    INVALID_PREDECESSOR_MARKING = "invalid_predecessor_marking"
    ENABLEMENT_MISMATCH = "enablement_mismatch"
    SELECTION_MISMATCH = "selection_mismatch"
    DIRECTIVE_MISMATCH = "directive_mismatch"
    TRANSITION_OR_BINDING_MISMATCH = "transition_or_binding_mismatch"
    EXTERNAL_OUTPUT_BINDING_MISMATCH = "external_output_binding_mismatch"
    INPUT_OCCURRENCE_RECONSTRUCTION_FAILED = (
        "input_occurrence_reconstruction_failed"
    )
    OUTPUT_EVALUATION_FAILED = "output_evaluation_failed"
    PRODUCED_TOKEN_INVALID = "produced_token_invalid"
    TOKEN_IDENTIFIER_COLLISION = "token_identifier_collision"


@dataclass(frozen=True, slots=True)
class CpnFiringFailure:
    """Structured pure-firing failure with no successor."""

    result_identity: _CpnFiringResultContentIdentity
    code: CpnFiringFailureCode
    operation_phase: str
    expected_condition: str
    observed_condition: str
    diagnostic: str
    validation_issues: tuple[_CpnValidationIssue, ...] = ()
    claim_boundary: tuple[str, ...] = (
        "pure generic firing only",
        "no external effect or authority",
        "no scientific acceptance",
    )

    def __post_init__(self) -> None:
        """Validate immutable structured failure state."""
        if type(self.result_identity) is not _CpnFiringResultContentIdentity:
            raise TypeError(
                "result_identity must be CpnFiringResultContentIdentity"
            )
        if not isinstance(self.code, CpnFiringFailureCode):
            raise TypeError("code must be CpnFiringFailureCode")
        for name in (
            "operation_phase",
            "expected_condition",
            "observed_condition",
            "diagnostic",
        ):
            value = getattr(self, name)
            if type(value) is not str:
                raise TypeError(f"{name} must be a string")
            if not value:
                raise ValueError(f"{name} must not be empty")
        if type(self.validation_issues) is not tuple or any(
            type(item) is not _CpnValidationIssue
            for item in self.validation_issues
        ):
            raise TypeError(
                "validation_issues must be a tuple of CpnValidationIssue"
            )
        if type(self.claim_boundary) is not tuple or any(
            type(item) is not str for item in self.claim_boundary
        ):
            raise TypeError("claim_boundary must be a tuple of strings")
        if not self.claim_boundary or any(
            not item for item in self.claim_boundary
        ):
            raise ValueError("claim_boundary must contain nonempty strings")

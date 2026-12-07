"""Closed CPN enablement failure records."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from ..validation import CpnValidationIssue as _CpnValidationIssue
from .result.identity import (
    CpnEnablementResultContentIdentity as _CpnEnablementResultContentIdentity,
)


class CpnEnablementFailureCode(StrEnum):
    """Closed operational failure codes for complete enablement."""

    INVALID_DEFINITION = "invalid_definition"
    INVALID_MARKING = "invalid_marking"
    UNSUPPORTED_EXPRESSION_EVALUATOR = "unsupported_expression_evaluator"
    UNSUPPORTED_ORDERING_POLICY = "unsupported_ordering_policy"
    GUARD_EVALUATION_FAILED = "guard_evaluation_failed"


@dataclass(frozen=True, slots=True)
class CpnEnablementFailure:
    """One structured failure with no enabled-binding payload."""

    result_identity: _CpnEnablementResultContentIdentity
    code: CpnEnablementFailureCode
    operation_phase: str
    expected_condition: str
    observed_condition: str
    diagnostic: str
    validation_issues: tuple[_CpnValidationIssue, ...] = ()
    claim_boundary: tuple[str, ...] = (
        "software enablement only",
        "no firing or external effect",
        "no scientific acceptance",
    )

    def __post_init__(self) -> None:
        """Validate immutable closed failure state."""
        if (
            type(self.result_identity)
            is not _CpnEnablementResultContentIdentity
        ):
            raise TypeError(
                "result_identity must be CpnEnablementResultContentIdentity"
            )
        if not isinstance(self.code, CpnEnablementFailureCode):
            raise TypeError("code must be CpnEnablementFailureCode")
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

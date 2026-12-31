"""Nominal pure Task deployment and external admission authority contracts.

Lookup results are in-process observations, not new repository records. The
runtime must retain the first success under the same authority across restart;
the executor cannot infer absence from a process-local cache or an empty read.
"""

from __future__ import annotations

import abc
import dataclasses
import enum
from typing import final

from projectkoios.workflow.execution.pure import executor, records
from projectkoios.workflow.execution.pure.durable import (
    firing,
    references,
    state,
)
from projectkoios.workflow.sdk import firing as sdk
from projectkoios.workflow.sdk import payloads
from projectkoios.workflow.sdk.workflow import identities

__all__ = (
    "AdmissionConflict",
    "AdmissionLookup",
    "AdmissionOutcome",
    "AdmissionReceipt",
    "AdmissionRefused",
    "AdmissionUnconfirmed",
    "DurableTaskRuntime",
)


class AdmissionRefused(Exception):
    """Neither this nor any earlier attempt succeeded or can still commit."""


class AdmissionConflict(Exception):
    """The proposed admission contradicts the retained first success."""


class AdmissionUnconfirmed(Exception):
    """An admission may have succeeded or may still commit."""


class AdmissionOutcome(enum.StrEnum):
    """Distinguish definitive absence from insufficient authority evidence."""

    ABSENT = "absent"
    FOUND = "found"
    INDETERMINATE = "indeterminate"
    ERROR = "error"


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class AdmissionReceipt:
    """Bind an occurrence's first success to its complete external projection.

    Parameters
    ----------
    run_id, request
        Run and exact compact request, including occurrence and attempt.
    result, admitted_outputs
        Correlated success and original ordered references and CPN binding.
    """

    run_id: identities.WorkflowRunIdentity
    request: firing.TaskRequested
    result: firing.FiringResultSummary
    admitted_outputs: references.AdmittedTaskOutputs

    def __post_init__(self) -> None:
        """Require an internally correlated nominal success and projection."""
        if (
            type(self.run_id) is not identities.WorkflowRunIdentity
            or type(self.request) is not firing.TaskRequested
            or type(self.result) is not firing.FiringResultSummary
            or type(self.admitted_outputs) is not references.AdmittedTaskOutputs
        ):
            raise TypeError("expected exact admission receipt fields")
        self.result.validate_request_correlation(request=self.request)
        self.admitted_outputs.validate_payload_metadata(result=self.result)


@final
@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class AdmissionLookup:
    """Report what the same durable authority can establish on recovery.

    Parameters
    ----------
    outcome
        ABSENT excludes both a past success and a possible delayed commit
        from any prior attempt. Without that guarantee use INDETERMINATE.
    receipt
        Required only for FOUND. No partial success accompanies uncertainty.
    """

    outcome: AdmissionOutcome
    receipt: AdmissionReceipt | None = None

    def __post_init__(self) -> None:
        """Reject foreign outcomes and missing or extraneous receipts."""
        if type(self.outcome) is not AdmissionOutcome:
            raise TypeError("expected an admission outcome")
        if (
            self.receipt is not None
            and type(self.receipt) is not AdmissionReceipt
        ):
            raise TypeError("expected an exact admission receipt")
        if (self.outcome is AdmissionOutcome.FOUND) != (
            self.receipt is not None
        ):
            raise ValueError("only FOUND requires a receipt")

    def checked_copy(self) -> AdmissionLookup:
        """Revalidate and detach evidence returned by the admission authority.

        Returns
        -------
        AdmissionLookup
            A fresh envelope, with a fully reconstructed receipt for FOUND.

        Raises
        ------
        Exception
            The adapter returned malformed, incomplete or inconsistent data.
        """
        if type(self) is not AdmissionLookup:
            raise TypeError("expected an exact admission lookup")
        lookup: AdmissionLookup = dataclasses.replace(self)
        if lookup.receipt is None:
            return lookup
        # Validate nominal fields before using their record operations. A
        # shallow copy alone would still trust nested, adapter-owned data.
        prior: AdmissionReceipt = dataclasses.replace(lookup.receipt)
        receipt: AdmissionReceipt = AdmissionReceipt(
            run_id=identities.WorkflowRunIdentity(value=prior.run_id.value),
            request=firing.TaskRequested.from_json(
                wire=prior.request.to_json()
            ),
            result=firing.FiringResultSummary.from_json(
                wire=prior.result.to_json()
            ),
            admitted_outputs=references.AdmittedTaskOutputs.from_json(
                wire=prior.admitted_outputs.to_json()
            ),
        )
        if receipt != prior:
            raise ValueError("reconstructed admission differs from lookup")
        return AdmissionLookup(outcome=lookup.outcome, receipt=receipt)


class DurableTaskRuntime(executor.WorkflowPureTaskRuntime):
    """Extend the inline adapter without inventing missing inline history.

    A single active caller is required. Stopping one caller does not cancel
    outstanding authority writes. Preserve the same retention scope on restart.
    """

    __slots__ = ()

    @abc.abstractmethod
    def materialize_inputs_replay_safely(
        self,
        *,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
    ) -> tuple[payloads.WorkflowInlinePayload, ...]:
        """Read exact inputs repeatably and without effects.

        Parameters
        ----------
        state, decision
            Committed predecessor and compiler-selected Task. A request event
            does not change either input to this operation.

        Returns
        -------
        tuple of WorkflowInlinePayload
            All declared inputs, in descriptor order.
        """

    @abc.abstractmethod
    def lookup_admission(
        self,
        *,
        run_id: identities.WorkflowRunIdentity,
        pending_request: firing.TaskRequested,
    ) -> AdmissionLookup:
        """Observe prior admission before repeating a verified request.

        Parameters
        ----------
        run_id, pending_request
            Key by run and occurrence, not by result. Compare the whole request.

        Returns
        -------
        AdmissionLookup
            A receipt, definitive absence, uncertainty or a lookup error.
            Lost retention continuity or outstanding writes imply uncertainty.
        """

    @abc.abstractmethod
    def admit_success_idempotently(
        self,
        *,
        state: state.RunState,
        decision: records.WorkflowPureTaskDecision,
        request: sdk.WorkflowFiringRequest,
        result: sdk.WorkflowFiringSucceeded,
    ) -> references.AdmittedTaskOutputs:
        """Atomically retain or compare the first admission before returning.

        Parameters
        ----------
        state, decision
            Committed predecessor and selected compiler binding.
        request, result
            Checked invocation and correlated success. Bind their compact
            projections and the full admission under the run and occurrence.

        Returns
        -------
        AdmittedTaskOutputs
            Original references, locators and projection, never replacements.

        Raises
        ------
        AdmissionRefused
            No current or prior success or possible delayed commit.
        AdmissionConflict
            The proposal differs from a retained admission.
        AdmissionUnconfirmed
            The write is uncertain, including lost acknowledgement.
        """

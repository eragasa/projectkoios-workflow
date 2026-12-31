"""Admission observations are closed, immutable and never partial."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from projectkoios.workflow.execution.pure.durable import events, firing, runtime

if TYPE_CHECKING:
    from tests.projectkoios.workflow.execution.pure.durable import conftest


class TestAdmissionLookup:
    """Only FOUND carries a receipt."""

    def test__constructor__found__requires_exact_receipt(self) -> None:
        """Do not turn an incomplete positive lookup into absence."""
        with pytest.raises(expected_exception=ValueError, match="FOUND"):
            runtime.AdmissionLookup(
                outcome=runtime.AdmissionLookupOutcome.FOUND
            )

    @pytest.mark.parametrize(
        argnames="outcome",
        argvalues=[
            pytest.param(
                runtime.AdmissionLookupOutcome.ABSENT, id="definitive-absence"
            ),
            pytest.param(
                runtime.AdmissionLookupOutcome.INDETERMINATE,
                id="uncertain-write",
            ),
            pytest.param(
                runtime.AdmissionLookupOutcome.ERROR, id="invalid-lookup"
            ),
        ],
    )
    def test__constructor__nonpositive__prohibits_receipt(
        self,
        *,
        replay_examples: conftest.ReplayExamples,
        outcome: runtime.AdmissionLookupOutcome,
    ) -> None:
        """Reject even a consistent receipt with a nonpositive outcome.

        Parameters
        ----------
        replay_examples, outcome
            Correlated success and one outcome prohibiting it.
        """
        pending: conftest.ReplayExample = replay_examples.start().request()
        request: events.EventPayload = pending.head.payload
        commit: events.EventPayload = pending.commit().head.payload
        assert type(request) is firing.TaskRequested
        assert type(commit) is events.TaskCommitted
        receipt: runtime.AdmissionReceipt = runtime.AdmissionReceipt(
            run_id=pending.head.run_id,
            request=request,
            result=commit.firing_result,
            admitted_outputs=commit.admitted_outputs,
        )
        with pytest.raises(expected_exception=ValueError, match="FOUND"):
            runtime.AdmissionLookup(outcome=outcome, receipt=receipt)

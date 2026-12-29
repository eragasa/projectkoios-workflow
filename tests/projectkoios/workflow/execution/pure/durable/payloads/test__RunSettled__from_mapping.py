"""Software verification of RunSettled classification and failure evidence.

These mappings make no claim about CPN execution, storage or scientific use.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import typed_values
from projectkoios.workflow.execution.pure import records
from projectkoios.workflow.execution.pure.durable import evidence, payloads


class TestRunSettled:
    """Check the public result vocabulary without running a scheduler."""

    def _exhaustion(self) -> dict[str, typed_values.SerializableValue]:
        """Create explicit limit evidence for each settlement test.

        Returns
        -------
        dict
            A synthetic final marking with no pending request or owner.
        """
        return {
            "result_kind": "step_limit_reached",
            "final_marking_identifier": "end",
            "failure_code": "transition_limit_reached",
            "failure_witness": {
                "phase": "limit",
                "code": "transition_limit_reached",
                "request_event_identity": None,
                "implementation_binding_identity": None,
                "occurrence_identity": None,
                "attempt_identity": None,
                "owner_result": None,
                "enablement_identity": None,
                "selection_identity": None,
                "firing_identity": None,
                "admission": None,
            },
        }

    def test__from_mapping__exhaustion__retains_distinct_kind(self) -> None:
        """Require the executor's explicit limit kind rather than FAILED.

        Reconstruct literal evidence and check the nominal phase, public code
        and final marking. This cannot prove how many transitions fired.
        """
        result: payloads.RunSettled = payloads.RunSettled.from_mapping(
            values=self._exhaustion()
        )
        assert (
            result.result_kind
            is records.WorkflowPureResultKind.STEP_LIMIT_REACHED
        )
        assert result.failure_code == "transition_limit_reached"
        assert result.failure_witness is not None
        assert result.failure_witness.phase is evidence.FailurePhase.LIMIT
        assert result.final_marking_identifier.value == "end"

    @pytest.mark.parametrize(
        argnames=("field", "substitute"),
        argvalues=[
            pytest.param("result_kind", "failed", id="collapsed-limit"),
            pytest.param("result_kind", "completed", id="failure-on-success"),
            pytest.param("result_kind", "conflict", id="repository-outcome"),
            pytest.param("failure_code", "owner_failed", id="foreign-code"),
            pytest.param("failure_code", None, id="missing-code"),
            pytest.param("failure_witness", None, id="missing-witness"),
        ],
    )
    def test__from_mapping__inconsistent_limit__rejects_claim(
        self, *, field: str, substitute: str | None
    ) -> None:
        """Require ValueError for a conflicting claim about limit settlement.

        Parameters
        ----------
        field, substitute
            One change to the literal limit example, leaving every other
            assertion intact. No digest check can mask this semantic failure.
        """
        with pytest.raises(expected_exception=ValueError):
            payloads.RunSettled.from_mapping(
                values={**self._exhaustion(), field: substitute}
            )

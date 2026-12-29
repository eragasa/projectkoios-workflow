"""Software verification of WorkflowDurablePureFailureWitness limit state.

These bytes exercise neither scheduling nor scientific or live run outcomes.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import evidence

# Hand-authored typed JSON: phase-inapplicable evidence is explicitly absent,
# never an omitted field. The final newline is part of the canonical bytes.
_LIMIT: bytes = b"""{
  "admission": null,
  "attempt_identity": null,
  "code": "transition_limit_reached",
  "enablement_identity": null,
  "firing_identity": null,
  "implementation_binding_identity": null,
  "occurrence_identity": null,
  "owner_result": null,
  "phase": "limit",
  "request_event_identity": null,
  "selection_identity": null
}
"""


class TestWorkflowDurablePureFailureWitness:
    """Admit only the public limit code and its exact compact evidence."""

    def _limit(self) -> dict[str, typed_values.SerializableValue]:
        """Decode a fresh limit mapping for one reconstruction or mutation.

        Returns
        -------
        dict
            Standalone witness fields, without run or settlement metadata.
        """
        return dict(
            mapping_json.TypedJsonMappingDeserializer().deserialize(wire=_LIMIT)
        )

    def test__from_mapping__limit__preserves_canonical_bytes(self) -> None:
        """Recover a limit witness without inferring a pending Task.

        The fixed JSON pins exact field names, nulls and discriminant. Require
        the nominal phase and byte equality, not proof that a limit was hit.
        """
        witness: evidence.WorkflowDurablePureFailureWitness = (
            evidence.WorkflowDurablePureFailureWitness.from_mapping(
                values=self._limit()
            )
        )
        assert witness.phase is evidence.FailurePhase.LIMIT
        assert witness.request_event_identity is None
        assert (
            mapping_json.TypedJsonMappingSerializer().serialize(
                record=witness.to_dict()
            )
            == _LIMIT
        )

    @pytest.mark.parametrize(
        argnames=("field", "value"),
        argvalues=[
            pytest.param("phase", "timeout", id="unknown-phase"),
            pytest.param("code", "owner_failed", id="foreign-phase-code"),
            pytest.param("request_event_identity", "d" * 64, id="pending-task"),
            pytest.param("exception", "detail", id="unknown-diagnostic"),
        ],
    )
    def test__from_mapping__limit__rejects_inconsistent_state(
        self, *, field: str, value: str
    ) -> None:
        """Require ValueError for one invalid assertion in the limit schema.

        Parameters
        ----------
        field
            Field contradicting the exact inventory or limit semantics.
        value
            String substitution, not a type error or a live exception.
        """
        with pytest.raises(expected_exception=ValueError):
            evidence.WorkflowDurablePureFailureWitness.from_mapping(
                values={**self._limit(), field: value}
            )

    def test__from_mapping__omitted_null__rejects_default(self) -> None:
        """Require explicit absence despite the constructor's null default.

        Delete only the null admission from the fixed mapping and require
        ValueError; byte-level duplicate keys are a separate codec concern.
        """
        values: dict[str, typed_values.SerializableValue] = self._limit()
        del values["admission"]
        with pytest.raises(expected_exception=ValueError):
            evidence.WorkflowDurablePureFailureWitness.from_mapping(
                values=values
            )

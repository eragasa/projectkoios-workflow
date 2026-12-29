"""Software verification of WorkflowDurablePureAdmittedSuccess bindings.

No owner admission, live firing or scientific validity is demonstrated.
"""

from __future__ import annotations

import pytest
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import evidence


class TestWorkflowDurablePureAdmittedSuccess:
    """Reconstruct a nominal external binding without invoking a Task."""

    def _admission(
        self, *, kind: str, value: int | bool
    ) -> dict[str, typed_values.SerializableValue]:
        """Supply one fresh represented assignment for the binding tests.

        Parameters
        ----------
        kind
            Declared CPN discriminant.
        value
            Active typed value, intentionally independent of the tag.

        Returns
        -------
        dict
            Admission with empty reference groups to isolate binding checks.
        """
        return {
            "output_references": (),
            "evidence_references": (),
            "external_output_binding": {
                "transition": "fire",
                "assignments": (
                    {"variable": "n", "kind": kind, "value": value},
                ),
            },
        }

    def test__from_mapping__integer_binding__preserves_typed_state(
        self,
    ) -> None:
        """Recover the exact integer assignment through a nominal binding.

        Typed bytes of the literal mapping distinguish one from true. Require
        identical bytes after reconstruction, not CPN enablement.
        """
        state: dict[str, typed_values.SerializableValue] = self._admission(
            kind="integer", value=1
        )
        codec: mapping_json.TypedJsonMappingSerializer = (
            mapping_json.TypedJsonMappingSerializer()
        )
        expected: bytes = codec.serialize(record=state)
        admitted: evidence.WorkflowDurablePureAdmittedSuccess = (
            evidence.WorkflowDurablePureAdmittedSuccess.from_mapping(
                values=state
            )
        )
        assert codec.serialize(record=admitted.to_dict()) == expected

    @pytest.mark.parametrize(
        argnames=("kind", "value"),
        argvalues=[
            pytest.param("integer", True, id="boolean-as-counter"),
            pytest.param("boolean", 1, id="counter-as-boolean"),
        ],
    )
    def test__from_mapping__binding__rejects_equal_wrong_type(
        self, *, kind: str, value: int | bool
    ) -> None:
        """Require TypeError for equal but differently tagged Python values.

        Parameters
        ----------
        kind
            Valid CPN type required by the represented assignment.
        value
            Numerically equal lookalike that must not be coerced.
        """
        with pytest.raises(expected_exception=TypeError):
            evidence.WorkflowDurablePureAdmittedSuccess.from_mapping(
                values=self._admission(kind=kind, value=value)
            )

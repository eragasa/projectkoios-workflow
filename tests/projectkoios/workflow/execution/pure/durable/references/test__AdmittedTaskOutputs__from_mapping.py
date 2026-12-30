"""Software verification of AdmittedTaskOutputs bindings.

No owner admission, live firing or scientific validity is demonstrated.
"""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.binding import state as binding
from projectkoios.petrinet.cpn.transition import name
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import references


class TestAdmittedTaskOutputs:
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
        admitted: references.AdmittedTaskOutputs = (
            references.AdmittedTaskOutputs.from_mapping(values=state)
        )
        assert codec.serialize(record=admitted.to_dict()) == expected

    def test__from_mapping__derived_assignment__rejects_before_append(
        self,
    ) -> None:
        """Reject an external assignment whose runtime type cannot survive JSON.

        Pass an already constructed binding. A raw mapping would reconstruct
        the base assignment and never exercise the nominal input boundary.
        """

        class DerivedAssignment(binding.BindingVariableState):
            """Model an otherwise identical assignment with a distinct type."""

            __slots__ = ()

        external: binding.BindingState = binding.BindingState(
            transition_name=name.CpnTransitionName(value="fire"),
            variables=(
                DerivedAssignment.from_mapping(
                    values={"variable": "n", "kind": "integer", "value": 1}
                ),
            ),
        )
        with pytest.raises(expected_exception=TypeError, match="assignment"):
            references.AdmittedTaskOutputs.from_mapping(
                values={
                    "output_references": (),
                    "evidence_references": (),
                    "external_output_binding": external,
                }
            )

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
            references.AdmittedTaskOutputs.from_mapping(
                values=self._admission(kind=kind, value=value)
            )

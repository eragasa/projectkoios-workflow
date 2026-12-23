"""Verify ``BindingState`` canonical representation and intrinsic invariants.

The owner is the public ``BindingState`` DataObject. These ordinary software
tests exercise deterministic construction, serialization, compatibility, and
rejection behavior. They do not establish persistence durability, external
engine compatibility, or scientific correctness.
"""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.binding.state import BindingState, binding_state
from projectkoios.petrinet.cpn.binding.variable.name import CpnBindingVariableName
from projectkoios.petrinet.cpn.markings import CpnBinding, CpnBindingVariable
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnValue, CpnValueKind


class TestBindingState:
    """Own tests for the public canonical CPN binding-state record.

    The tests use literal mappings as independent wire-shape oracles and direct
    construction for intrinsic invariant failures. Passing does not claim a
    durable external format or validate a concrete CPN engine.
    """

    def test__serialization__canonical_round_trip(self) -> None:
        """Preserve one binding through the declared canonical representation.

        A caller converts an immutable ``CpnBinding`` into ``BindingState`` for
        deterministic identity and serialization use. The independent oracle is
        the literal concise mapping required by the contract. Acceptance
        requires exact reconstruction, exact JSON round-trip, and compatibility
        output equality; no external persistence behavior is exercised.
        """
        binding: CpnBinding = CpnBinding(
            transition_name=CpnTransitionName("effect"),
            variables=(
                CpnBindingVariable(
                    name=CpnBindingVariableName("document"),
                    value=CpnValue(CpnValueKind.STRING, "doc-1"),
                ),
            ),
        )

        state: BindingState = BindingState.from_binding(binding=binding)

        # The literal assignment tuple locks definition order into the wire
        # oracle; sorting would pass value equality but alter identity bytes.
        assert state.to_binding() == binding
        assert BindingState.from_json(state.to_json()) == state
        assert state.to_dict() == {
            "transition": "effect",
            "assignments": (
                {
                    "variable": "document",
                    "kind": "string",
                    "value": "doc-1",
                },
            ),
        }
        assert binding_state(binding) == state.to_dict()

    def test__construction__duplicate_variable_names_rejected(self) -> None:
        """Reject two assignments for the same binding variable.

        The setup constructs two independently valid assignments sharing one
        literal variable name. Acceptance requires the owning DataObject to
        reject the duplicate intrinsic state with its specific diagnostic.
        This does not test transition enablement or selection policy.
        """
        variable: CpnBindingVariableName = CpnBindingVariableName("document")
        first: BindingState = BindingState.from_binding(
            binding=CpnBinding(
                transition_name=CpnTransitionName("effect"),
                variables=(
                    CpnBindingVariable(
                        name=variable,
                        value=CpnValue(CpnValueKind.STRING, "doc-1"),
                    ),
                ),
            )
        )
        second: BindingState = BindingState.from_binding(
            binding=CpnBinding(
                transition_name=CpnTransitionName("effect"),
                variables=(
                    CpnBindingVariable(
                        name=variable,
                        value=CpnValue(CpnValueKind.STRING, "doc-2"),
                    ),
                ),
            )
        )

        with pytest.raises(ValueError, match="binding variable names must be unique"):
            BindingState(
                transition_name=CpnTransitionName("effect"),
                variables=(first.variables[0], second.variables[0]),
            )

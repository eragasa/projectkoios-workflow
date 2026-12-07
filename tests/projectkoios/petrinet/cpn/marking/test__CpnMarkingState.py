"""Verify ``CpnMarkingState`` standard typed serialization.

The class-owned tests cover software behavior for current-vocabulary marking
state, exact Project Koios JSON, and closed reconstruction. They establish no
production persistence, scientific, release, or legacy-compatibility claim.
"""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.color.identifier import CpnColorIdentifier
from projectkoios.petrinet.cpn.definition.identifier import (
    CpnDefinitionIdentifier,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.marking.state import CpnMarkingState
from projectkoios.petrinet.cpn.markings import CpnMarking, CpnPlaceMarking
from projectkoios.petrinet.cpn.place.identifier import CpnPlaceIdentifier
from projectkoios.petrinet.cpn.token.identifier import CpnTokenIdentifier
from projectkoios.petrinet.cpn.values import CpnToken, CpnValue, CpnValueKind


class TestCpnMarkingState:
    """Own verification of the generic CPN marking serialization boundary."""

    @staticmethod
    def _marking() -> CpnMarking:
        """Return one immutable marking with anonymous and identified tokens.

        Returns
        -------
        CpnMarking
            A small canonical marking covering scalar and tuple-backed values.

        Notes
        -----
        This synthetic value is local setup and supplies no independent evidence
        beyond the assertions in the owning tests.
        """
        color: CpnColorIdentifier = CpnColorIdentifier("task-state")
        return CpnMarking(
            identifier=CpnMarkingIdentifier("development-run-001"),
            definition_identifier=CpnDefinitionIdentifier(
                "development-task-cycle"
            ),
            places=(
                CpnPlaceMarking(
                    place_identifier=CpnPlaceIdentifier("implementation-ready"),
                    tokens=(
                        CpnToken(
                            color_identifier=color,
                            value=CpnValue(CpnValueKind.INTEGER, 2),
                        ),
                        CpnToken(
                            color_identifier=color,
                            value=CpnValue(
                                CpnValueKind.STRING_SEQUENCE,
                                ("implementation", "review"),
                            ),
                            token_identifier=CpnTokenIdentifier(
                                "task-token-001"
                            ),
                        ),
                    ),
                ),
            ),
        )

    def test__to_json__uses_current_vocabulary_and_standard_typed_json(
        self,
    ) -> None:
        """Serialize exact current-vocabulary fields through Project Koios JSON.

        The representative marking includes an integer and a tuple-backed string
        sequence. The independently written byte literal is accepted only when
        field names, tuple metadata, ordering, indentation, and terminal newline
        exactly match the standard serialization contract. This does not claim
        compatibility with the retired experimental v0 mapping.
        """
        state: CpnMarkingState = CpnMarkingState(marking=self._marking())
        expected: bytes = b"""{
  "definition_identifier": "development-task-cycle",
  "identifier": "development-run-001",
  "places": [
    {
      "place_identifier": "implementation-ready",
      "tokens": [
        {
          "color_identifier": "task-state",
          "token_identifier": null,
          "value": {
            "kind": "integer",
            "value": 2
          }
        },
        {
          "color_identifier": "task-state",
          "token_identifier": "task-token-001",
          "value": {
            "kind": "string_sequence",
            "value": {
              "__projectkoios_type__": "tuple",
              "items": [
                "implementation",
                "review"
              ]
            }
          }
        }
      ]
    }
  ]
}
"""

        assert state.to_json() == expected

    def test__from_json__reconstructs_exact_marking(self) -> None:
        """Reconstruct every represented marking field from standard JSON.

        The public ``from_json`` boundary decodes independently specified typed
        JSON and must return the same immutable nominal marking. Exact equality
        is required; successful parsing alone is insufficient. The test does not
        establish definition compatibility or runtime enablement.
        """
        marking: CpnMarking = self._marking()
        encoded: bytes = CpnMarkingState(marking=marking).to_json()

        decoded: CpnMarkingState = CpnMarkingState.from_json(encoded)

        assert decoded.marking == marking
        assert decoded.to_json() == encoded

    def test__from_dict__rejects_retired_identity_field_names(self) -> None:
        """Reject the retired identity vocabulary rather than aliasing it.

        A mapping shaped with the former ``identity`` and
        ``definition_identity`` names is supplied directly to the public typed
        mapping boundary. Closed-schema rejection is the required outcome because
        this unreleased profile has no retained consumer requiring compatibility.
        """
        with pytest.raises(ValueError, match="fields do not match"):
            CpnMarkingState.from_dict(
                {
                    "identity": "development-run-001",
                    "definition_identity": "development-task-cycle",
                    "places": [],
                }
            )

    def test__from_dict__rejects_unknown_token_fields(self) -> None:
        """Reject token state outside the closed generic marking schema.

        One unknown token member is inserted while every surrounding field is
        valid. Reconstruction must fail before producing a marking, demonstrating
        closed field ownership without claiming protection against external
        storage corruption beyond this decoder boundary.
        """
        with pytest.raises(ValueError, match="token state fields"):
            CpnMarkingState.from_dict(
                {
                    "identifier": "development-run-001",
                    "definition_identifier": "development-task-cycle",
                    "places": [
                        {
                            "place_identifier": "implementation-ready",
                            "tokens": [
                                {
                                    "color_identifier": "task-state",
                                    "token_identifier": None,
                                    "value": {"kind": "integer", "value": 2},
                                    "unknown": True,
                                }
                            ],
                        }
                    ],
                }
            )

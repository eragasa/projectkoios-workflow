"""Software verification for canonical CPN definition serialization."""

import pytest

from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
)
from projectkoios.petrinet.cpn.transition.name import (
    CpnTransitionName,
)
from projectkoios.serialization.records import BaseTypedRecord

pytestmark = pytest.mark.software_verification

_EXPECTED_JSON = b"""{
  "arcs": {
    "__projectkoios_type__": "tuple",
    "items": []
  },
  "colors": {
    "__projectkoios_type__": "tuple",
    "items": []
  },
  "name": {
    "value": "definition"
  },
  "places": {
    "__projectkoios_type__": "tuple",
    "items": []
  },
  "selection_policy": "deterministic_only",
  "transition_priority": {
    "__projectkoios_type__": "tuple",
    "items": [
      {
        "value": "transition"
      }
    ]
  },
  "transitions": {
    "__projectkoios_type__": "tuple",
    "items": [
      {
        "external_output_variable_names": {
          "__projectkoios_type__": "tuple",
          "items": []
        },
        "guard": {
          "left": null,
          "operands": {
            "__projectkoios_type__": "tuple",
            "items": []
          },
          "operator": "true",
          "right": null
        },
        "input_variable_names": {
          "__projectkoios_type__": "tuple",
          "items": []
        },
        "name": {
          "value": "transition"
        }
      }
    ]
  }
}
"""


class TestCpnDefinitionTypedRecord:
    """Own typed-record tests for ``CpnDefinition``."""

    @staticmethod
    def _definition() -> CpnDefinition:
        """Return one independently specified minimal definition."""
        transition_name = CpnTransitionName("transition")
        transition = CpnTransitionDefinition(
            transition_name,
            (),
            (),
            CpnGuardExpression(CpnGuardOperator.TRUE),
        )
        return CpnDefinition(
            CpnDefinitionName("definition"),
            (),
            (),
            (transition,),
            (),
            (transition_name,),
        )

    def test_to_json__complete_definition__matches_canonical_bytes(self) -> None:
        """Canonical serialization matches an independent exact byte oracle."""
        definition = self._definition()

        assert definition.to_json() == _EXPECTED_JSON

    def test_from_json__canonical_bytes__reconstructs_nominal_records(self) -> None:
        """Canonical bytes reconstruct the exact nested nominal record graph."""
        definition = CpnDefinition.from_json(_EXPECTED_JSON)

        assert definition == self._definition()
        assert isinstance(definition, BaseTypedRecord)
        assert isinstance(definition.name, BaseTypedRecord)
        assert isinstance(definition.transitions[0], BaseTypedRecord)
        assert isinstance(definition.transitions[0].guard, BaseTypedRecord)

    def test_from_dict__extra_field__rejects_closed_schema(self) -> None:
        """Wire reconstruction rejects fields outside the closed contract."""
        values = dict(self._definition().to_dict())
        values["unexpected"] = "value"

        with pytest.raises(ValueError, match="closed schema"):
            CpnDefinition.from_dict(values)

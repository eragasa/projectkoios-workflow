"""Software verification for the immutable Task-local CPN fragment."""

import pytest
from projectkoios.serialization.mapping_json import TypedJsonMappingDeserializer

from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import (
    CpnDefinitionName,
)
from projectkoios.petrinet.cpn.definitions import (
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort

pytestmark = pytest.mark.software_verification

_EXPECTED_IDENTITY = (
    "projectkoios.workflow.cpn-fragment:1:"
    "a6cb8d3e4bd97ac036186d570aab5d74d52d55758981ba5c3fcac9ab0cb81e97"
)


class TestCpnFragment:
    """Own contract tests for ``CpnFragment``."""

    @staticmethod
    def _definition() -> CpnDefinition:
        """Return one independently specified valid fragment definition."""
        color_name = CpnColorName("request")
        place_name = CpnPlaceName("entry")
        return CpnDefinition(
            CpnDefinitionName("task-fragment"),
            (CpnColorDefinition(color_name, (CpnValueKind.NONE,)),),
            (CpnPlaceDefinition(place_name, (color_name,)),),
            (),
            (),
            (),
        )

    @classmethod
    def _fragment(cls) -> CpnFragment:
        """Return one valid fragment with one canonical entry port."""
        definition = cls._definition()
        color_name = definition.colors[0].name
        place_name = definition.places[0].name
        return CpnFragment(
            definition=definition,
            entry_ports=(
                CpnFragmentPort(
                    name=CpnFragmentPortName("request"),
                    place_name=place_name,
                    color_name=color_name,
                ),
            ),
            exit_ports=(),
            contract_version="0.2.0a1",
        )

    def test_constructor__valid_fragment__derives_expected_identity(self) -> None:
        """The content identity closes over exact canonical fragment state."""
        fragment = self._fragment()

        assert fragment.identity.value == _EXPECTED_IDENTITY

    def test_json__valid_fragment__round_trips_exact_record(self) -> None:
        """Standard typed JSON reconstructs the exact immutable fragment."""
        fragment = self._fragment()

        assert CpnFragment.from_json(fragment.to_json()) == fragment

    def test_from_dict__changed_identity__rejects_content_mismatch(self) -> None:
        """Wire reconstruction rejects an identity not derived from content."""
        fragment = self._fragment()
        values = dict(TypedJsonMappingDeserializer().deserialize(fragment.to_json()))
        values["identity"] = {
            "value": "projectkoios.workflow.cpn-fragment:1:" + "0" * 64
        }

        with pytest.raises(ValueError, match="differs from its content"):
            CpnFragment.from_dict(values)

    def test_constructor__unknown_port_place__rejects_reference(self) -> None:
        """A fragment port cannot reference a place absent from its definition."""
        definition = self._definition()
        port = CpnFragmentPort(
            name=CpnFragmentPortName("request"),
            place_name=CpnPlaceName("missing"),
            color_name=definition.colors[0].name,
        )

        with pytest.raises(ValueError, match="unknown place"):
            CpnFragment(
                definition=definition,
                entry_ports=(port,),
                exit_ports=(),
                contract_version="0.2.0a1",
            )

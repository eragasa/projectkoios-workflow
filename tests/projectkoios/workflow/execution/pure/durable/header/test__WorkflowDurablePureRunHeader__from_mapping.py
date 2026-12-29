"""Software verification of WorkflowDurablePureRunHeader reconstruction.

Synthetic plan digests do not establish compiler provenance, operational
recovery or scientific correctness. The marking and header bytes are fixed
independently of the durable record implementation.
"""

from __future__ import annotations

import pathlib
from collections.abc import Mapping

import pytest
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import _fields, header


class TestWorkflowDurablePureRunHeader:
    """Check the identity and canonical admission of a two-terminal run."""

    def _admission(
        self, *, repository_root: pathlib.Path
    ) -> dict[str, typed_values.SerializableValue]:
        """Read an independent, fresh header mapping for each test.

        Parameters
        ----------
        repository_root
            Active checkout containing the maintained start vector.

        Returns
        -------
        dict
            Typed payload only; no envelope checks occur in setup.
        """
        path: pathlib.Path = repository_root / (
            "tests/projectkoios/workflow/execution/pure/durable/"
            "resources/run_started.json"
        )
        payload: typed_values.SerializableValue = (
            mapping_json.TypedJsonMappingDeserializer().deserialize(
                wire=path.read_bytes()
            )["payload"]
        )
        assert isinstance(payload, Mapping)
        return dict(payload)

    def test__from_mapping__admission__preserves_ordered_commitment(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Verify the fixed digest and the exact, unsorted terminal policy.

        Parameters
        ----------
        repository_root
            Checkout with the independently authored typed JSON.

        Notes
        -----
        The vector hashes the run-header domain and sorted typed admission
        fields with the initial document represented by identifier and digest,
        excluding the document and derived header identity. The two orders
        differ intentionally: a marking is canonical, a policy is ordered.
        """
        expected: dict[str, typed_values.SerializableValue] = self._admission(
            repository_root=repository_root
        )
        value: header.WorkflowDurablePureRunHeader = (
            header.WorkflowDurablePureRunHeader.from_mapping(values=expected)
        )
        assert value.identity.value == expected["identity"]
        assert tuple(p.value for p in value.terminal_place_names) == ("z", "a")
        assert value.to_dict() == expected

    @pytest.mark.parametrize(
        argnames=("key", "substitute"),
        argvalues=[
            pytest.param("run_identity", "different", id="changed-run"),
            pytest.param("terminal_place_names", ("a", "z"), id="reordering"),
            pytest.param("maximum_transition_count", 3, id="changed-budget"),
            pytest.param("initial_marking_identifier", "other", id="wrong-id"),
            pytest.param("initial_marking_sha256", "0" * 64, id="wrong-hash"),
            pytest.param("identity", "9" * 64, id="wrong-header"),
        ],
    )
    def test__from_mapping__changed_admission__rejects_stale_digest(
        self,
        *,
        repository_root: pathlib.Path,
        key: str,
        substitute: str | int | tuple[str, ...],
    ) -> None:
        """Require a commitment mismatch for a single well-shaped change.

        Parameters
        ----------
        repository_root
            Checkout with the fixed admission vector.
        key, substitute
            Representable change without an updated commitment.
        """
        values: dict[str, typed_values.SerializableValue] = self._admission(
            repository_root=repository_root
        )
        values[key] = substitute
        with pytest.raises(expected_exception=ValueError, match="commitment"):
            header.WorkflowDurablePureRunHeader.from_mapping(values=values)

    @pytest.mark.parametrize(
        argnames=("key", "substitute"),
        argvalues=[
            pytest.param("contract_version", 2, id="future-version"),
            pytest.param("marking_profile_identity", "future", id="marking"),
            pytest.param(
                "execution_profile_identity",
                "projectkoios.workflow.cpn-execution-profile:1:" + "a" * 64,
                id="uninstalled-semantics",
            ),
        ],
    )
    def test__from_mapping__unsupported_profile__signals_incompatibility(
        self, *, repository_root: pathlib.Path, key: str, substitute: str | int
    ) -> None:
        """Distinguish unsupported versions from a generic digest failure.

        Parameters
        ----------
        repository_root
            Checkout with the fixed admission vector.
        key, substitute
            Future contract or profile, never silently upgraded.
        """
        values: dict[str, typed_values.SerializableValue] = self._admission(
            repository_root=repository_root
        )
        values[key] = substitute
        with pytest.raises(expected_exception=_fields.IncompatibleProfile):
            header.WorkflowDurablePureRunHeader.from_mapping(values=values)

    @pytest.mark.parametrize(
        argnames=("key", "value", "reason"),
        argvalues=[
            pytest.param(
                "maximum_transition_count", 0, "bound", id="empty-budget"
            ),
            pytest.param(
                "maximum_transition_count",
                100_001,
                "bound",
                id="oversize-budget",
            ),
            pytest.param(
                "terminal_place_names", (), "terminal", id="no-terminals"
            ),
            pytest.param(
                "terminal_place_names",
                ("a", "a"),
                "terminal",
                id="duplicate-terminal",
            ),
            pytest.param(
                "terminal_place_names",
                ("missing",),
                "terminal",
                id="unknown-place",
            ),
            pytest.param(
                "root_identity",
                "projectkoios.workflow.execution-plan:1:" + "7" * 64,
                "root",
                id="wrong-root",
            ),
        ],
    )
    def test__from_mapping__invalid_admission__rejects_before_hash(
        self,
        *,
        repository_root: pathlib.Path,
        key: str,
        value: int | tuple[str, ...] | str,
        reason: str,
    ) -> None:
        """Reject an impossible plan or budget independently of digest checks.

        Parameters
        ----------
        repository_root
            Checkout with the two-terminal example.
        key, value
            Single field whose value contradicts the admission contract.
        reason
            Required local rejection, not merely a stale commitment.
        """
        values: dict[str, typed_values.SerializableValue] = self._admission(
            repository_root=repository_root
        )
        values[key] = value
        with pytest.raises(expected_exception=ValueError, match=reason):
            header.WorkflowDurablePureRunHeader.from_mapping(values=values)

    def test__from_mapping__extra_whitespace__rejects_marking(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Require the exact canonical document, not equivalent JSON state.

        Parameters
        ----------
        repository_root
            Checkout containing a valid marking with one final newline.

        Notes
        -----
        A second newline preserves all semantic values. A decoder silently
        normalizing it would incorrectly recover the original commitment.
        """
        values: dict[str, typed_values.SerializableValue] = self._admission(
            repository_root=repository_root
        )
        marking: typed_values.SerializableValue = values["initial_marking_json"]
        assert isinstance(marking, str)
        values["initial_marking_json"] = marking + "\n"
        with pytest.raises(expected_exception=ValueError, match="canonical"):
            header.WorkflowDurablePureRunHeader.from_mapping(values=values)

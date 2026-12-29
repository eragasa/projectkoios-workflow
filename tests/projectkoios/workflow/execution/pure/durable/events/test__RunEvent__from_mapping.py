"""Software verification of RunEvent envelope admission.

The five synthetic typed JSON documents pin positions, payloads and identities.
They do not establish a replayable CPN, owner operation or scientific validity.
"""

from __future__ import annotations

import pathlib

import pytest
from projectkoios.serialization import mapping_json, typed_values
from projectkoios.workflow.execution.pure.durable import (
    errors,
    events,
    firing,
    header,
)

_RESOURCES: pathlib.Path = pathlib.Path(
    "tests/projectkoios/workflow/execution/pure/durable/resources"
)


class TestRunEvent:
    """Admit one exact variant at its own revision-domain position."""

    def _state(
        self, *, repository_root: pathlib.Path, variant: str
    ) -> dict[str, typed_values.SerializableValue]:
        """Decode a fresh vector for one mutation without loading an event.

        Parameters
        ----------
        repository_root
            Active pytest checkout.
        variant
            Maintained vector label, not supplied by production dispatch.

        Returns
        -------
        dict
            Independent typed state for one negative case.
        """
        path: pathlib.Path = repository_root / _RESOURCES / f"{variant}.json"
        return dict(
            mapping_json.TypedJsonMappingDeserializer().deserialize(
                wire=path.read_bytes()
            )
        )

    @pytest.mark.parametrize(
        argnames=("variant", "owner"),
        argvalues=[
            pytest.param(
                "run_started",
                header.RunHeader,
                id="zero-revision-admission",
            ),
            pytest.param(
                "routing_committed",
                events.RoutingCommitted,
                id="marking-only",
            ),
            pytest.param(
                "task_requested", firing.TaskRequested, id="pending-request"
            ),
            pytest.param(
                "task_committed", events.TaskCommitted, id="both-revisions"
            ),
            pytest.param(
                "run_settled", events.RunSettled, id="terminal-observation"
            ),
        ],
    )
    def test__from_mapping__known_vector__preserves_exact_wire(
        self,
        *,
        repository_root: pathlib.Path,
        variant: str,
        owner: type[events.EventPayload],
    ) -> None:
        """Check nominal dispatch and independently fixed event digests.

        Parameters
        ----------
        repository_root
            Active checkout containing the maintained golden bytes.
        variant, owner
            Expected wire label and its sole permitted nominal class.

        Notes
        -----
        Golden SHA-256 values were computed outside Workflow from literal
        typed JSON under the durable-pure.event domain, excluding only the
        outer identity. Nested SDK digests use compact SDK JSON instead.
        Byte equality thus covers both resolved identities and typed fields.
        """
        wire: bytes = (
            repository_root / _RESOURCES / f"{variant}.json"
        ).read_bytes()
        event: events.RunEvent = events.RunEvent.from_mapping(
            values=mapping_json.TypedJsonMappingDeserializer().deserialize(
                wire=wire
            )
        )
        assert event.kind.value == variant
        assert type(event.payload) is owner
        assert event.to_json() == wire

    @pytest.mark.parametrize(
        argnames=("variant", "field", "value", "reason"),
        argvalues=[
            pytest.param(
                "run_started",
                "run_identity",
                "other",
                "start",
                id="foreign-run",
            ),
            pytest.param(
                "run_started",
                "run_header_identity",
                "0" * 64,
                "start",
                id="foreign-header",
            ),
            pytest.param(
                "run_started",
                "predecessor_event_identity",
                "1" * 64,
                "start",
                id="predecessor-at-start",
            ),
            pytest.param(
                "routing_committed",
                "committed_task_count",
                1,
                "routing",
                id="route-counts-task",
            ),
            pytest.param(
                "task_requested",
                "marking_revision",
                2,
                "request",
                id="request-advances-marking",
            ),
            pytest.param(
                "task_committed",
                "predecessor_event_identity",
                "f" * 64,
                "request",
                id="unrelated-request",
            ),
            pytest.param(
                "run_settled",
                "predecessor_event_identity",
                None,
                "predecessor",
                id="no-predecessor",
            ),
            pytest.param(
                "run_settled",
                "event_ordinal",
                5,
                "ordinal",
                id="skipped-position",
            ),
            pytest.param(
                "run_settled",
                "event_ordinal",
                200_002,
                "bounds",
                id="above-hard-cap",
            ),
        ],
    )
    def test__from_mapping__impossible_position__rejects_before_digest(
        self,
        *,
        repository_root: pathlib.Path,
        variant: str,
        field: str,
        value: str | int | None,
        reason: str,
    ) -> None:
        """Reject locally impossible states even if a digest could be issued.

        Parameters
        ----------
        repository_root
            Checkout with one valid example of each variant.
        variant, field, value
            A single position or correlation change to a fixed vector.
        reason
            Local invariant that must fail rather than a stale digest alone.
        """
        values: dict[str, typed_values.SerializableValue] = self._state(
            repository_root=repository_root, variant=variant
        )
        values[field] = value
        with pytest.raises(expected_exception=ValueError, match=reason):
            events.RunEvent.from_mapping(values=values)

    @pytest.mark.parametrize(
        argnames="field",
        argvalues=[
            pytest.param("identity", id="forged-event"),
            pytest.param("run_header_identity", id="substituted-admission"),
            pytest.param("predecessor_event_identity", id="changed-history"),
        ],
    )
    def test__from_mapping__stale_commitment__rejects_substitution(
        self, *, repository_root: pathlib.Path, field: str
    ) -> None:
        """Reject a different valid digest in an otherwise legal settlement.

        Parameters
        ----------
        repository_root
            Checkout containing the final vector.
        field
            Commitment with no independent local shape violation.
        """
        values: dict[str, typed_values.SerializableValue] = self._state(
            repository_root=repository_root, variant="run_settled"
        )
        values[field] = "f" * 64
        with pytest.raises(expected_exception=ValueError, match="event digest"):
            events.RunEvent.from_mapping(values=values)

    @pytest.mark.parametrize(
        argnames="field",
        argvalues=[
            pytest.param("contract_version", id="boolean-version"),
            pytest.param("marking_revision", id="boolean-revision"),
            pytest.param("event_ordinal", id="boolean-position"),
            pytest.param("committed_task_count", id="boolean-task-count"),
        ],
    )
    def test__from_mapping__boolean_counter__rejects_equal_lookalike(
        self, *, repository_root: pathlib.Path, field: str
    ) -> None:
        """Require TypeError when a Boolean replaces an equal integer.

        Parameters
        ----------
        repository_root
            Checkout containing the first route, with only zero/one counters.
        field
            Numeric field whose exact typed representation must be preserved.
        """
        values: dict[str, typed_values.SerializableValue] = self._state(
            repository_root=repository_root, variant="routing_committed"
        )
        values[field] = bool(values[field])
        with pytest.raises(expected_exception=TypeError, match=field):
            events.RunEvent.from_mapping(values=values)

    def test__from_mapping__future_version__signals_incompatibility(
        self, *, repository_root: pathlib.Path
    ) -> None:
        """Distinguish future envelopes from corrupted commitments.

        Parameters
        ----------
        repository_root
            Checkout with a valid settlement to relabel, not a repository.
        """
        values: dict[str, typed_values.SerializableValue] = self._state(
            repository_root=repository_root, variant="run_settled"
        )
        values["contract_version"] = 2
        with pytest.raises(expected_exception=errors.IncompatibleProfile):
            events.RunEvent.from_mapping(values=values)

    def _at_cap(
        self, *, phase: str, code: str, digest: str
    ) -> dict[str, typed_values.SerializableValue]:
        """Supply a settlement after 100,000 routing commits, without replay.

        Parameters
        ----------
        phase, code
            Matching failure phase and public executor code.
        digest
            Precomputed event digest for this exact typed example.

        Returns
        -------
        dict
            Fresh envelope with only the evidence applicable to its phase.
        """
        details: dict[str, typed_values.SerializableValue] = {
            "phase": phase,
            "code": code,
            "request_event_identity": None,
            "implementation_binding_identity": None,
            "occurrence_identity": None,
            "attempt_identity": None,
            "owner_result": None,
            "enablement_identity": None,
            "selection_identity": None,
            "firing_identity": None,
            "admission": None,
        }
        if phase == "selection":
            details["selection_identity"] = "a" * 64
        elif phase == "routing":
            details["firing_identity"] = "a" * 64
        elif phase == "input":
            details["implementation_binding_identity"] = (
                "projectkoios.workflow.task-implementation-binding:1:"
                + "a" * 64
            )
            details["occurrence_identity"] = "occ"
            details["attempt_identity"] = "attempt"
        return {
            "contract_version": 1,
            "identity": digest,
            "kind": "run_settled",
            "run_identity": "run",
            "run_header_identity": "a" * 64,
            "predecessor_event_identity": "b" * 64,
            "event_ordinal": 100_001,
            "marking_revision": 100_000,
            "committed_task_count": 0,
            "payload": {
                "result_kind": "step_limit_reached"
                if phase == "limit"
                else "failed",
                "failure_code": code,
                "failure_witness": details,
                "final_marking_identifier": "end",
            },
        }

    @pytest.mark.parametrize(
        argnames=("phase", "code", "digest"),
        argvalues=[
            pytest.param(
                "routing",
                "routing_firing:output_evaluation_failed",
                "6697e0608b4efc3323c327b02ad13b95cbf59073d8776963b0d3afd1442e298f",
                id="route-after-cap",
            ),
            pytest.param(
                "selection",
                "unsupported_scheduling_decision",
                "6267c5bbd1a15975bd3c106fc0c2746cf7c49ca398b646133f3db4c642fc2a83",
                id="executor-fallback-after-cap",
            ),
            pytest.param(
                "input",
                "input_materialization_error",
                "b48b545142e34c493d2653d327c827ca4e7715312bd3f380f57da934d60fe6e7",
                id="materialization-after-cap",
            ),
        ],
    )
    def test__from_mapping__exhausted_budget__rejects_further_work(
        self, *, phase: str, code: str, digest: str
    ) -> None:
        """Reject work the executor checks its hard limit before attempting.

        Parameters
        ----------
        phase, code
            Failure reachable only after the executor's budget check.
        digest
            SHA-256 of the literal event preimage, calculated independently
            with sorted, indented JSON so no stale digest causes rejection.
        """
        values: dict[str, typed_values.SerializableValue] = self._at_cap(
            phase=phase, code=code, digest=digest
        )
        with pytest.raises(
            expected_exception=ValueError, match="transition limit"
        ):
            events.RunEvent.from_mapping(values=values)

    def test__from_mapping__exhausted_budget__allows_limit_observation(
        self,
    ) -> None:
        """Permit the final observation at the cap without another firing.

        The fixed typed preimage has one extra event but no new revision.
        This tests the absolute cap, not a smaller run-specific budget.
        """
        values: dict[str, typed_values.SerializableValue] = self._at_cap(
            phase="limit",
            code="transition_limit_reached",
            digest="a8af85120e8b9a385da5eab5e265bba3d42161e522e777292a4e259638ce864d",
        )
        event: events.RunEvent = events.RunEvent.from_mapping(values=values)
        assert event.event_ordinal == 100_001
        assert event.marking_revision == 100_000
        assert event.kind is events.EventKind.RUN_SETTLED

    @pytest.mark.parametrize(
        argnames=("label", "reason"),
        argvalues=[
            pytest.param("run_paused", "EventKind", id="unknown-kind"),
            pytest.param("task_requested", "fields", id="wrong-variant"),
        ],
    )
    def test__from_mapping__closed_dispatch__rejects_mislabelled_payload(
        self, *, repository_root: pathlib.Path, label: str, reason: str
    ) -> None:
        """Reject a mislabelled route at dispatch, not only digest comparison.

        Parameters
        ----------
        repository_root
            Checkout containing the fixed routing payload.
        label, reason
            Invalid substitution and expected schema rejection.
        """
        values: dict[str, typed_values.SerializableValue] = self._state(
            repository_root=repository_root, variant="routing_committed"
        )
        values["kind"] = label
        with pytest.raises(expected_exception=ValueError, match=reason):
            events.RunEvent.from_mapping(values=values)

"""Verify the deterministic effectful runtime-key contract.

The owner is the cross-object runtime-key artifact implemented by the semantic
key DataObjects. These ordinary software tests use literal preimage oracles and
nominal-type checks. They do not authorize owner effects, prove persistence
durability, or establish production identity stability beyond this checkpoint.
"""

from __future__ import annotations

import hashlib

import projectkoios.workflow.execution.effectful as effectful
from projectkoios.petrinet.cpn.binding.state import BindingState
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import CpnBinding
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.serialization.mapping_json import TypedJsonMappingSerializer
from projectkoios.serialization.typed_values import SerializableValue
from projectkoios.workflow.execution.effectful import (
    AuthorizationReference,
    BindingKey,
    EventKey,
    HistoryKey,
    InputWitness,
    RequestCommitment,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowAttemptIdentity,
    WorkflowOccurrenceIdentity,
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.payloads import WorkflowInlinePayload
from projectkoios.workflow.sdk.workflow.identities import (
    WorkflowCanonicalCpnDefinitionIdentity,
    WorkflowExecutionPlanIdentity,
    WorkflowRunIdentity,
)


class TestRuntimeKeyContract:
    """Own tests for deterministic semantic runtime-key derivation.

    Literal canonical preimages provide the independent expected digests. The
    private setup methods only construct immutable representative values and do
    not reproduce the production key operations under test.
    """

    def _digest(self, *, values: dict[str, SerializableValue]) -> str:
        """Return the test oracle digest for one literal canonical preimage.

        Parameters
        ----------
        values
            Independently assembled semantic preimage owned by the calling
            test.

        Returns
        -------
        str
            Lowercase SHA-256 digest of core canonical typed JSON.

        Notes
        -----
        This helper supplies expected values only; it does not call a runtime
        key constructor or claim an independent serialization implementation.
        """
        serializer: TypedJsonMappingSerializer = TypedJsonMappingSerializer()
        return hashlib.sha256(serializer.serialize(record=values)).hexdigest()

    def _fixture(
        self,
    ) -> tuple[
        WorkflowRunIdentity,
        WorkflowExecutionPlanIdentity,
        WorkflowCanonicalCpnDefinitionIdentity,
        CpnTransitionName,
        CpnMarkingIdentifier,
        BindingState,
        InputWitness,
    ]:
        """Return immutable representative values for this test owner.

        Returns
        -------
        tuple
            Run, plan, CPN, transition, marking, binding state, and compact
            payload witness used by the contained key tests.

        Notes
        -----
        The values are synthetic and exercise only deterministic software
        contracts; they do not represent an admitted owner operation.
        """
        payload_bytes: bytes = b'[{"document":"doc-1"}]'
        payload: WorkflowInlinePayload = WorkflowInlinePayload(
            role="document",
            owner_identity=WorkflowPayloadOwnerIdentity("references"),
            payload_type_identity=WorkflowPayloadTypeIdentity("document"),
            schema_identity=WorkflowPayloadSchemaIdentity("document:1"),
            codec_identity=WorkflowPayloadCodecIdentity("json"),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                "canonical-json"
            ),
            media_type="application/json",
            payload=payload_bytes,
            byte_length=len(payload_bytes),
            payload_sha256=hashlib.sha256(payload_bytes).hexdigest(),
        )
        return (
            WorkflowRunIdentity("run-1"),
            WorkflowExecutionPlanIdentity(
                "projectkoios.workflow.execution-plan:1:" + "1" * 64
            ),
            WorkflowCanonicalCpnDefinitionIdentity(
                "projectkoios.workflow.canonical-cpn-definition:1:" + "2" * 64
            ),
            CpnTransitionName("effect"),
            CpnMarkingIdentifier("marking-0"),
            BindingState.from_binding(
                binding=CpnBinding(
                    transition_name=CpnTransitionName("effect"),
                    variables=(),
                )
            ),
            InputWitness.from_payload(payload=payload),
        )

    def test__derivation__literal_preimages_are_exact_and_acyclic(self) -> None:
        """Derive every runtime key from its exact independent preimage.

        The public semantic constructors and instance operations are exercised
        in dependency order. Literal mappings independently state every field,
        ordering choice, version, and prefix. Acceptance requires exact nominal
        values and demonstrates that request commitment precedes attempt
        identity. This does not prove durable external compatibility.
        """
        run, plan, cpn, transition, marking, state, witness = self._fixture()
        authorization: AuthorizationReference = AuthorizationReference(
            value="authorization-1"
        )
        implementation: str = "effectful-binding-1"

        history: HistoryKey = HistoryKey.from_run(run=run)
        binding: BindingKey = BindingKey.from_state(state=state)
        occurrence: WorkflowOccurrenceIdentity = binding.occurrence(
            run=run,
            plan=plan,
            cpn=cpn,
            transition=transition,
            marking=marking,
            marking_revision=0,
            ordinal=0,
        )
        commitment: RequestCommitment = RequestCommitment.from_request(
            implementation=implementation,
            occurrence=occurrence,
            ordinal=0,
            authorization=authorization,
            inputs=(witness,),
        )
        attempt: WorkflowAttemptIdentity = commitment.attempt(
            occurrence=occurrence,
            implementation=implementation,
            ordinal=0,
            authorization=authorization,
        )

        # Rebuild every expected digest from literal mappings rather than
        # calling the semantic derivation methods under test as an oracle.
        expected_history: str = self._digest(
            values={
                "run": "run-1",
                "history_contract_version": (
                    "projectkoios.workflow.effectful-history:1"
                ),
            }
        )
        event: EventKey = history.event(
            sequence=0,
            predecessor=None,
            kind="RUN_ADMITTED",
            body={"run": "run-1"},
        )
        expected_event: str = self._digest(
            values={
                "history": expected_history,
                "sequence": 0,
                "predecessor": None,
                "kind": "RUN_ADMITTED",
                "body": {"run": "run-1"},
                "history_contract_version": (
                    "projectkoios.workflow.effectful-history:1"
                ),
            }
        )
        expected_binding: str = self._digest(
            values={
                "binding": state.to_dict(),
                "runtime_key_version": (
                    "projectkoios.workflow.effectful-runtime-key:1"
                ),
            }
        )
        expected_occurrence: str = self._digest(
            values={
                "run": "run-1",
                "plan": plan.value,
                "cpn": cpn.value,
                "transition": "effect",
                "binding": expected_binding,
                "marking": "marking-0",
                "marking_revision": 0,
                "ordinal": 0,
                "runtime_key_version": (
                    "projectkoios.workflow.effectful-runtime-key:1"
                ),
            }
        )
        expected_commitment: str = self._digest(
            values={
                "implementation": implementation,
                "occurrence": (
                    "projectkoios.workflow.effectful-occurrence:1:"
                    + expected_occurrence
                ),
                "ordinal": 0,
                "authorization": "authorization-1",
                "inputs": (witness.to_dict(),),
                "runtime_key_version": (
                    "projectkoios.workflow.effectful-runtime-key:1"
                ),
            }
        )
        expected_attempt: str = self._digest(
            values={
                "occurrence": (
                    "projectkoios.workflow.effectful-occurrence:1:"
                    + expected_occurrence
                ),
                "implementation": implementation,
                "ordinal": 0,
                "authorization": "authorization-1",
                "commitment": expected_commitment,
                "runtime_key_version": (
                    "projectkoios.workflow.effectful-runtime-key:1"
                ),
            }
        )

        assert history == HistoryKey(value=expected_history)
        assert event == EventKey(value=expected_event)
        assert binding == BindingKey(value=expected_binding)
        assert occurrence == WorkflowOccurrenceIdentity(
            "projectkoios.workflow.effectful-occurrence:1:"
            + expected_occurrence
        )
        assert commitment == RequestCommitment(value=expected_commitment)
        assert attempt == WorkflowAttemptIdentity(
            "projectkoios.workflow.effectful-attempt:1:" + expected_attempt
        )

    def test__occurrence__later_marking_produces_new_identity(self) -> None:
        """Distinguish a repeated transition selected at a later marking.

        Two calls retain the same run, plan, CPN, transition, and binding while
        changing the predecessor marking, revision, and occurrence ordinal.
        Acceptance requires unequal occurrence identities. This does not
        exercise scheduling or CPN firing.
        """
        run, plan, cpn, transition, marking, state, _ = self._fixture()
        binding: BindingKey = BindingKey.from_state(state=state)

        first: WorkflowOccurrenceIdentity = binding.occurrence(
            run=run,
            plan=plan,
            cpn=cpn,
            transition=transition,
            marking=marking,
            marking_revision=0,
            ordinal=0,
        )
        repeated: WorkflowOccurrenceIdentity = binding.occurrence(
            run=run,
            plan=plan,
            cpn=cpn,
            transition=transition,
            marking=CpnMarkingIdentifier("marking-2"),
            marking_revision=2,
            ordinal=1,
        )

        assert first != repeated

    def test__input_witness__owner_payload_bytes_excluded(self) -> None:
        """Serialize compact payload semantics without owner payload bytes.

        The witness is built from one inline payload containing a distinctive
        byte sequence. Acceptance requires the canonical witness to retain the
        payload digest while excluding both raw content and Base64 payload
        fields. This does not validate owner storage or payload admission.
        """
        *_, witness = self._fixture()

        encoded: bytes = witness.to_json()

        assert b"doc-1" not in encoded
        assert b"payload_base64" not in encoded
        assert b"payload_sha256" in encoded

    def test__ownership__keys_are_nominal_without_factory_service(self) -> None:
        """Expose nominal key values without an empty factory service object.

        Direct key construction demonstrates nominal separation, while the
        package facade is checked for absence of the rejected ``RuntimeKeys``
        service. Acceptance is structural and does not claim behavior beyond
        the concrete derivation tests above.
        """
        history: HistoryKey = HistoryKey(value="0" * 64)
        event: EventKey = EventKey(value="0" * 64)

        assert type(history) is HistoryKey
        assert type(event) is EventKey
        assert "RuntimeKeys" not in effectful.__dict__

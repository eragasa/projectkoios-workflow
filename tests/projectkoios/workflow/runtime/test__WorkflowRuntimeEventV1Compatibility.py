"""Freeze payload-free runtime-event v1 bytes across the v2 extension."""

from projectkoios.workflow.core.identities import (
    WorkflowRunIdentity,
    WorkflowStateIdentity,
)
from projectkoios.workflow.runtime.records import (
    WorkflowRuntimeEvent,
    WorkflowRuntimeEventKind,
    WorkflowRuntimeEvidenceReference,
)
from projectkoios.workflow.runtime.serialization import (
    WorkflowRuntimeEventSerializer,
)


class TestWorkflowRuntimeEventV1Compatibility:
    """Own the independent pre-v2 compatibility oracle."""

    _IDENTITY = (
        "dbb79b58ee63fdc21252b7632786c988e7a27522eebefe65e49a53ad5cc1f104"
    )
    _PAYLOAD = (
        b'{"contract_version":"0.1.0","core_revision":0,'
        b'"core_state_identity":"state-v1-golden",'
        b'"evidence_references":[{"identity":"definition-v1-golden",'
        b'"kind":"workflow-definition"}],'
        b'"identity":"dbb79b58ee63fdc21252b7632786c988'
        b'e7a27522eebefe65e49a53ad5cc1f104","kind":"run_started",'
        b'"occurrence_identity":null,"operation_identity":null,'
        b'"ordinal":0,"predecessor_event_identity":null,'
        b'"producer_implementation":"projectkoios-workflow.local-runtime:'
        b'0.1.0","reason_codes":["golden"],"request_identity":null,'
        b'"run_identity":"runtime-v1-golden",'
        b'"schema":"projectkoios.workflow.runtime-event:1"}'
    )

    @staticmethod
    def _event() -> WorkflowRuntimeEvent:
        """Return the event whose bytes were captured from the v1 base."""
        return WorkflowRuntimeEvent.create(
            kind=WorkflowRuntimeEventKind.RUN_STARTED,
            run_identity=WorkflowRunIdentity("runtime-v1-golden"),
            ordinal=0,
            predecessor_event_identity=None,
            core_revision=0,
            core_state_identity=WorkflowStateIdentity("state-v1-golden"),
            evidence_references=(
                WorkflowRuntimeEvidenceReference(
                    "workflow-definition",
                    "definition-v1-golden",
                ),
            ),
            reason_codes=("golden",),
        )

    def test__v1__preserves_identity_and_exact_base_bytes(self) -> None:
        """Match the literal oracle captured from base revision ``54eb86a``."""
        event = self._event()
        serializer = WorkflowRuntimeEventSerializer()

        assert event.identity.value == self._IDENTITY
        assert serializer.encode(event) == self._PAYLOAD
        assert serializer.decode(self._PAYLOAD) == event
        assert serializer.encode(serializer.decode(self._PAYLOAD)) == (
            self._PAYLOAD
        )

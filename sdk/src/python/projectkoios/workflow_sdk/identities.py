"""Nominal identities for the Workflow SDK pure-firing boundary."""

from __future__ import annotations

from dataclasses import dataclass

from ._candidate_no_pickle import CandidateNoPickle
from ._task_contract_validation import validate_candidate_content_identity
from ._validation import validate_identity, validate_sha256


@dataclass(frozen=True, slots=True)
class _LexicalIdentity:
    value: str

    def __post_init__(self) -> None:
        validate_identity(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class _ContentIdentity:
    value: str

    def __post_init__(self) -> None:
        validate_sha256(self.value, type(self).__name__)


@dataclass(frozen=True, slots=True)
class WorkflowFirerIdentity(_LexicalIdentity):
    """Identify one stable Workflow integration operation."""


@dataclass(frozen=True, slots=True)
class WorkflowFirerImplementationIdentity(_LexicalIdentity):
    """Identify one exact firer implementation revision."""


@dataclass(frozen=True, slots=True)
class WorkflowTransitionBindingIdentity(_ContentIdentity):
    """Identify one exact immutable transition-to-firer binding."""


@dataclass(frozen=True, slots=True)
class WorkflowDefinitionIdentity(_LexicalIdentity):
    """Identify one immutable Workflow definition."""


@dataclass(frozen=True, slots=True)
class WorkflowNetInstanceIdentity(_LexicalIdentity):
    """Identify one Workflow CPN instance."""


@dataclass(frozen=True, slots=True)
class WorkflowTransitionIdentity(_LexicalIdentity):
    """Identify one transition in an immutable Workflow definition."""


@dataclass(frozen=True, slots=True)
class WorkflowMarkingIdentity(_LexicalIdentity):
    """Identify one exact predecessor marking."""


@dataclass(frozen=True, slots=True)
class WorkflowOccurrenceIdentity(_LexicalIdentity):
    """Identify one logical occurrence of one selected binding."""


@dataclass(frozen=True, slots=True)
class WorkflowAttemptIdentity(_LexicalIdentity):
    """Identify one attempt under a logical occurrence."""


@dataclass(frozen=True, slots=True)
class WorkflowFiringRequestIdentity(_ContentIdentity):
    """Identify one exact SDK firing request."""


@dataclass(frozen=True, slots=True)
class WorkflowFiringResultIdentity(_ContentIdentity):
    """Identify one exact SDK firing result."""


@dataclass(frozen=True, slots=True)
class WorkflowIntegrationIdentity(_LexicalIdentity):
    """Identify one owner integration contract."""


@dataclass(frozen=True, slots=True)
class WorkflowIntegrationManifestIdentity(_ContentIdentity):
    """Identify one exact integration manifest."""


@dataclass(frozen=True, slots=True)
class WorkflowPayloadOwnerIdentity(_LexicalIdentity):
    """Reference the owner of one encoded payload contract."""


@dataclass(frozen=True, slots=True)
class WorkflowPayloadTypeIdentity(_LexicalIdentity):
    """Reference one owner-defined payload type."""


@dataclass(frozen=True, slots=True)
class WorkflowPayloadSchemaIdentity(_LexicalIdentity):
    """Reference one owner-defined payload schema."""


@dataclass(frozen=True, slots=True)
class WorkflowPayloadCodecIdentity(_LexicalIdentity):
    """Reference one owner-defined canonical payload codec."""


@dataclass(frozen=True, slots=True)
class WorkflowPayloadRepresentationIdentity(_LexicalIdentity):
    """Reference one owner-defined payload representation."""


@dataclass(frozen=True, slots=True)
class WorkflowTaskPayloadContractIdentity(CandidateNoPickle):
    """Identify one exact role-free Task payload contract candidate."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-payload-contract:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowDomainPayloadReferenceIdentity(CandidateNoPickle):
    """Identify one exact six-field domain payload reference candidate."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.payload-reference:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskDefinitionIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one stable Task definition candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowTaskActionContractIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one pure Task action contract candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowEffectLifecycleContractIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one effect lifecycle contract candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowTaskDefinitionRevisionIdentity(CandidateNoPickle):
    """Identify one exact immutable Task definition revision."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-definition-revision:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskInstanceIdentity(CandidateNoPickle):
    """Identify one definition-scoped Task instance."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-instance:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskConnectionIdentity(CandidateNoPickle):
    """Identify one exact Task-to-Task connection."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-connection:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowInputMappingIdentity(CandidateNoPickle):
    """Identify one exact Workflow-input mapping."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.input-mapping:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowExportMappingIdentity(CandidateNoPickle):
    """Identify one exact Workflow-output mapping."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.export-mapping:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskPortDeclarationIdentity(CandidateNoPickle):
    """Identify one exact Task port declaration."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-port-declaration:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskRouteIdentity(CandidateNoPickle):
    """Identify one exact atomic Task route."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-route:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowDefinitionClosureIdentity(CandidateNoPickle):
    """Identify one exact immutable definition closure."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.definition-closure:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowCompilerIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one plan compiler candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowCpnProfileComponentIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one exact CPN profile component candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowDeploymentIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one opaque deployment candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowWorkerEnvironmentIdentity(CandidateNoPickle, _LexicalIdentity):
    """Identify one opaque worker environment candidate."""


@dataclass(frozen=True, slots=True)
class WorkflowCompilerDescriptorIdentity(CandidateNoPickle):
    """Identify one exact compiler descriptor."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.compiler-descriptor:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowCpnExecutionProfileIdentity(CandidateNoPickle):
    """Identify one exact CPN execution profile."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.cpn-execution-profile:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowCpnPlaceIdentity(CandidateNoPickle):
    """Identify one exact definition-scoped CPN place."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.cpn-place:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowCpnTransitionIdentity(CandidateNoPickle):
    """Identify one exact definition-scoped CPN transition."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.cpn-transition:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowCanonicalCpnDefinitionIdentity(CandidateNoPickle):
    """Identify one exact canonical flat CPN definition."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.canonical-cpn-definition:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowInitialMarkingContractIdentity(CandidateNoPickle):
    """Identify one exact initial-marking admission contract."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.initial-marking-contract:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowPayloadColorBindingIdentity(CandidateNoPickle):
    """Identify one exact Task-payload CPN color binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.payload-color-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskSourceMappingIdentity(CandidateNoPickle):
    """Identify one exact compiled Task input source mapping."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-source-mapping:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskResultMappingIdentity(CandidateNoPickle):
    """Identify one exact compiled Task result mapping."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-result-mapping:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskImplementationBindingIdentity(CandidateNoPickle):
    """Identify one exact pure Task semantic implementation binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-implementation-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildPlanBindingIdentity(CandidateNoPickle):
    """Identify one exact Workflow-backed Task child-plan binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-plan-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowExecutionPlanIdentity(CandidateNoPickle):
    """Identify one exact compiled Workflow execution plan."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.execution-plan:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowExecutionPlanClosureIdentity(CandidateNoPickle):
    """Identify one exact transitive execution-plan closure."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.execution-plan-closure:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowPureTaskDeploymentBindingIdentity(CandidateNoPickle):
    """Identify one exact pure Task deployment binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.pure-task-deployment-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildPlanDeploymentBindingIdentity(CandidateNoPickle):
    """Identify one exact child-plan deployment binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-plan-deployment-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowExecutionBindingsIdentity(CandidateNoPickle):
    """Identify one exact execution deployment-link artifact."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.execution-bindings:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowExecutionBindingsClosureIdentity(CandidateNoPickle):
    """Identify one exact transitive execution-bindings closure."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.execution-bindings-closure:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowRunIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate one owner-issued Workflow run."""


@dataclass(frozen=True, slots=True)
class WorkflowSubjectIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate one owner-issued Workflow subject."""


@dataclass(frozen=True, slots=True)
class WorkflowChildCreatorAuthorityIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate externally issued authority for one child creation dispatch."""


@dataclass(frozen=True, slots=True)
class WorkflowChildCreatorImplementationIdentity(CandidateNoPickle, _LexicalIdentity):
    """Select one exact owner child-creator implementation."""


@dataclass(frozen=True, slots=True)
class WorkflowChildRegistryObserverAuthorityIdentity(
    CandidateNoPickle, _LexicalIdentity
):
    """Correlate externally issued query-only child-registry authority."""


@dataclass(frozen=True, slots=True)
class WorkflowChildRegistrySourceIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate one exact child-registry source."""


@dataclass(frozen=True, slots=True)
class WorkflowChildRegistrySnapshotIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate one exact child-registry read snapshot."""


@dataclass(frozen=True, slots=True)
class WorkflowRetainedObservationReferenceIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate one externally retained observation."""


@dataclass(frozen=True, slots=True)
class WorkflowAdmissionProvenanceIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate owner-issued admission provenance."""


@dataclass(frozen=True, slots=True)
class WorkflowAdmissionEvidenceIdentity(CandidateNoPickle, _LexicalIdentity):
    """Correlate owner-issued admission evidence."""


@dataclass(frozen=True, slots=True)
class WorkflowTaskInvocationIdentity(CandidateNoPickle):
    """Identify one exact Task invocation."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-invocation:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowTaskOccurrenceIdentity(CandidateNoPickle):
    """Identify one exact Task occurrence."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.task-occurrence:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunTargetIdentity(CandidateNoPickle):
    """Identify one exact preallocated child-run target."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-target:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunCreationRequestIdentity(CandidateNoPickle):
    """Identify one exact child-run creation request."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-creation-request:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunCreationDispatchIdentity(CandidateNoPickle):
    """Identify one exact child-run creation dispatch."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-creation-dispatch:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildInputAdmissionIdentity(CandidateNoPickle):
    """Identify one exact admitted child input."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-input-admission:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildCreatorDeploymentBindingIdentity(CandidateNoPickle):
    """Identify one exact child-creator deployment binding."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-creator-deployment-binding:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunExportDeclarationIdentity(CandidateNoPickle):
    """Identify one exact child-run export declaration."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-export-declaration:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunRuntimeRelationIdentity(CandidateNoPickle):
    """Identify one exact child-run runtime relation."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-runtime-relation:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunConflictObservationIdentity(CandidateNoPickle):
    """Identify one exact child-run conflict observation."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-conflict-observation:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunCreateCommandIdentity(CandidateNoPickle):
    """Identify one exact child-run create command."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-create-command:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunCreateResultIdentity(CandidateNoPickle):
    """Identify one exact child-run create result."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-create-result:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunObserveQueryIdentity(CandidateNoPickle):
    """Identify one exact child-run observation query."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-observe-query:1:",
            label=type(self).__name__,
        )


@dataclass(frozen=True, slots=True)
class WorkflowChildRunObserveResultIdentity(CandidateNoPickle):
    """Identify one exact child-run observation result."""

    value: str

    def __post_init__(self) -> None:
        validate_candidate_content_identity(
            self.value,
            prefix="projectkoios.workflow.child-run-observe-result:1:",
            label=type(self).__name__,
        )


__all__ = [
    "WorkflowAttemptIdentity",
    "WorkflowDefinitionIdentity",
    "WorkflowFirerIdentity",
    "WorkflowFirerImplementationIdentity",
    "WorkflowFiringRequestIdentity",
    "WorkflowFiringResultIdentity",
    "WorkflowIntegrationIdentity",
    "WorkflowIntegrationManifestIdentity",
    "WorkflowMarkingIdentity",
    "WorkflowNetInstanceIdentity",
    "WorkflowOccurrenceIdentity",
    "WorkflowPayloadCodecIdentity",
    "WorkflowPayloadOwnerIdentity",
    "WorkflowPayloadRepresentationIdentity",
    "WorkflowPayloadSchemaIdentity",
    "WorkflowPayloadTypeIdentity",
    "WorkflowTransitionBindingIdentity",
    "WorkflowTransitionIdentity",
]

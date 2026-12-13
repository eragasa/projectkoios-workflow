"""Verify compiler-to-runtime continuity for References PDF provision.

The artifact owner is the exact immutable descriptor-and-manifest capture from
References merge ``ecfffa59``.  These routine software-verification tests prove
only Workflow compilation, correlation, admission, replay, and generic
redispatch policy.  They do not execute ``ProvideReferencePdf.provide()``,
validate the References owner-state matrix, or establish production adoption.
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Self

import pytest
from _source_fixture import (  # type: ignore[import-not-found]
    compiler_descriptor,
    profile,
)
from projectkoios.petrinet.cpn.arc.name import CpnArcName
from projectkoios.petrinet.cpn.binding.variable.name import (
    CpnBindingVariableName,
)
from projectkoios.petrinet.cpn.color.name import CpnColorName
from projectkoios.petrinet.cpn.definition.name import CpnDefinitionName
from projectkoios.petrinet.cpn.definitions import (
    CpnArcDefinition,
    CpnColorDefinition,
    CpnDefinition,
    CpnPlaceDefinition,
    CpnTransitionDefinition,
)
from projectkoios.petrinet.cpn.expressions import (
    CpnGuardExpression,
    CpnGuardOperator,
    CpnInputInscription,
    CpnInputMode,
    CpnTokenPattern,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnValueKind
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowEffectfulTaskMethodImplementationBinding,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowEffectfulTaskMethodImplementationSelection,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.runtime.effectful_task_methods import (
    admit_effectful_task_method_success,
    construct_effectful_task_method_intent,
    validate_effectful_task_method_outcome,
)
from projectkoios.workflow.sdk import WORKFLOW_SDK_VERSION
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.names import CpnFragmentPortName
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.lifecycle.effectful import (
    EffectfulTaskMethodIntent,
    EffectfulTaskMethodOutcome,
    EffectfulTaskMethodOutcomeKind,
    effectful_task_method_outcome_blocks_automatic_redispatch,
)
from projectkoios.workflow.sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskErrorContract,
    TaskPayloadResultContract,
)
from projectkoios.workflow.sdk.task.boundary.identities import (
    TaskMethodBoundaryIdentity,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskArgumentPort,
    TaskConstructorBoundary,
    TaskErrorPort,
    TaskMethodBoundary,
    TaskMethodRouteKind,
    TaskResultPort,
)
from projectkoios.workflow.sdk.task.effectful import (
    EffectfulTaskMethodErrorContract,
    EffectfulTaskMethodImplementationDescriptor,
    EffectfulTaskMethodImplementationManifest,
)
from projectkoios.workflow.sdk.task.identities import TaskContentIdentity
from projectkoios.workflow.sdk.task.payloads import WorkflowTaskPayloadContract
from projectkoios.workflow.sdk.task.source import Workflow

pytestmark = pytest.mark.software_verification

_ORACLE_PATH: Path = Path(
    "tests/projectkoios/workflow/compilation/resources/"
    "references_pdf_provision_oracle.json"
)
_REFERENCES_REVISION: str = "ecfffa59d67b0c3d390bac4faba106ef43390373"
_REFERENCES_TREE: str = "8c71adce85d772797330fd81bfd466c90dc9ceae"
_TASK_CONTEXT: str = (
    "task-context:sha256:"
    "321d5867936be4d151fa3cf7fbfc918dc458400bd346814b8d396c3d86b2e2d2"
)
_SOURCE_BUNDLE_SHA256: str = (
    "0fe2248838bea45cccaf2de974bfc737c815be433814eb1207889b4da61ca335"
)
_DESCRIPTOR_SOURCE_SHA256: str = (
    "bd850e4a3fd1c750927d1533039a890c968282e711bc7d65a314e5bffe46224c"
)
_DESCRIPTOR_IDENTITY: str = (
    "projectkoios.workflow.effectful-task-method-implementation-descriptor:1:"
    "bcaa42d61180ce2d7a8377eb0bfb57009d1468dedbd30c619fe38b43cde5fd9b"
)
_MANIFEST_IDENTITY: str = (
    "projectkoios.workflow.effectful-task-method-implementation-manifest:1:"
    "8532f0d67100390afbca32dce1a3b408ebf66472d997819b902ab8cfe4b118a1"
)
_SYNTHETIC_TASK_IDENTITY: str = (
    "projectkoios.workflow.task:1:"
    "f0f7a5028e996997d3838537fa3069fb13e64f81b09fa0d5f1ebba7202bc09d4"
)
_SYNTHETIC_METHOD_IDENTITY: str = (
    "projectkoios.workflow.task-method-boundary:1:"
    "9bf057452df055034428c34d8a2fb879821c60f0cb23a35e3d42e7b5aaab2372"
)
_MANUAL_BINDING_IDENTITY: str = (
    "projectkoios.workflow.effectful-task-method-implementation-binding:1:"
    "e525c980bd72fe7576230027714d0b253fcac3e38ced5e56efed9f5508803d07"
)


@dataclass(frozen=True, slots=True)
class ReferencesPdfProvisionOracle:
    """Retain the exact external descriptor capture used as the oracle.

    Parameters
    ----------
    references_revision
        Immutable References merge containing the owner fixture.
    references_tree
        Git tree for the immutable merge.
    task_context
        Verified owner task-context pointer.
    descriptor_source_sha256
        Digest of the owner descriptor source module.
    source_bundle_sha256
        Digest supplied to the captured implementation manifest.
    descriptor
        Exact descriptor reconstructed from owner-captured canonical bytes.
    manifest
        Exact manifest reconstructed from owner-captured canonical bytes.
    synthetic_task_identity
        References fixture's manually derived Task identity.
    synthetic_method_identity
        References fixture's manually derived method-boundary identity.
    manual_binding_identity
        Content identity of the fixture's compiled-plan-like binding.
    manual_task_path
        Parent-local path retained by the fixture binding.
    manual_transition_name
        Transition retained by the fixture binding.
    """

    references_revision: str
    references_tree: str
    task_context: str
    descriptor_source_sha256: str
    source_bundle_sha256: str
    descriptor: EffectfulTaskMethodImplementationDescriptor
    manifest: EffectfulTaskMethodImplementationManifest
    synthetic_task_identity: TaskContentIdentity
    synthetic_method_identity: TaskMethodBoundaryIdentity
    manual_binding_identity: str
    manual_task_path: tuple[str, ...]
    manual_transition_name: str

    @classmethod
    def from_path(cls, *, path: Path) -> Self:
        """Reconstruct and validate one closed external oracle resource.

        Parameters
        ----------
        path
            Repository-relative JSON resource captured from the exact owner
            revision without invoking an owner effect.

        Returns
        -------
        ReferencesPdfProvisionOracle
            Validated immutable external descriptor and manifest evidence.

        Raises
        ------
        TypeError
            The resource contains a value of the wrong JSON type.
        ValueError
            The resource shape, canonical bytes, digest, or represented content
            identity differs from the reviewed capture contract.
        """
        loaded: object = json.loads(path.read_text(encoding="utf-8"))
        values: dict[str, object] = cls._require_mapping(
            value=loaded,
            label="owner oracle",
        )
        expected: set[str] = {
            "descriptor_content_identity",
            "descriptor_json",
            "descriptor_source_path",
            "descriptor_source_sha256",
            "manifest_content_identity",
            "manifest_json",
            "manual_binding",
            "references_revision",
            "references_tree",
            "source_bundle_sha256",
            "source_files",
            "synthetic_selection",
            "task_context",
        }
        if set(values) != expected:
            raise ValueError("owner oracle fields differ from the capture")
        descriptor_wire: bytes = cls._wire(
            value=values["descriptor_json"],
            label="descriptor_json",
        )
        manifest_wire: bytes = cls._wire(
            value=values["manifest_json"],
            label="manifest_json",
        )
        descriptor: EffectfulTaskMethodImplementationDescriptor = (
            EffectfulTaskMethodImplementationDescriptor.from_json(
                descriptor_wire
            )
        )
        manifest: EffectfulTaskMethodImplementationManifest = (
            EffectfulTaskMethodImplementationManifest.from_json(manifest_wire)
        )
        descriptor_identity: str = cls._require_string(
            value=values["descriptor_content_identity"],
            label="descriptor_content_identity",
        )
        manifest_identity: str = cls._require_string(
            value=values["manifest_content_identity"],
            label="manifest_content_identity",
        )
        if descriptor.content_identity != descriptor_identity:
            raise ValueError("descriptor identity differs from captured bytes")
        if manifest.content_identity != manifest_identity:
            raise ValueError("manifest identity differs from captured bytes")
        if descriptor_wire != descriptor.to_json():
            raise ValueError("descriptor bytes are not canonical")
        if manifest_wire != manifest.to_json():
            raise ValueError("manifest bytes are not canonical")
        synthetic: dict[str, object] = cls._require_mapping(
            value=values["synthetic_selection"],
            label="synthetic_selection",
        )
        manual: dict[str, object] = cls._require_mapping(
            value=values["manual_binding"],
            label="manual_binding",
        )
        manual_path_value: object = manual.get("task_path")
        if not isinstance(manual_path_value, list) or any(
            type(item) is not str for item in manual_path_value
        ):
            raise TypeError("manual task_path must be a string list")
        manual_task_path: tuple[str, ...] = tuple(manual_path_value)
        return cls(
            references_revision=cls._require_string(
                value=values["references_revision"],
                label="references_revision",
            ),
            references_tree=cls._require_string(
                value=values["references_tree"],
                label="references_tree",
            ),
            task_context=cls._require_string(
                value=values["task_context"],
                label="task_context",
            ),
            descriptor_source_sha256=cls._require_string(
                value=values["descriptor_source_sha256"],
                label="descriptor_source_sha256",
            ),
            source_bundle_sha256=cls._require_string(
                value=values["source_bundle_sha256"],
                label="source_bundle_sha256",
            ),
            descriptor=descriptor,
            manifest=manifest,
            synthetic_task_identity=TaskContentIdentity(
                cls._require_string(
                    value=synthetic.get("task_identity"),
                    label="synthetic task identity",
                )
            ),
            synthetic_method_identity=TaskMethodBoundaryIdentity(
                cls._require_string(
                    value=synthetic.get("method_boundary_identity"),
                    label="synthetic method identity",
                )
            ),
            manual_binding_identity=cls._require_string(
                value=manual.get("content_identity"),
                label="manual binding identity",
            ),
            manual_task_path=manual_task_path,
            manual_transition_name=cls._require_string(
                value=manual.get("transition_name"),
                label="manual transition name",
            ),
        )

    @classmethod
    def _wire(cls, *, value: object, label: str) -> bytes:
        """Return one digest-checked canonical byte capture.

        Parameters
        ----------
        value
            JSON mapping containing Base64 bytes, byte count, and SHA-256.
        label
            Semantic field name used in diagnostics.

        Returns
        -------
        bytes
            Decoded bytes matching the recorded length and digest.

        Raises
        ------
        TypeError
            The capture fields use unsupported JSON types.
        ValueError
            Base64, length, or SHA-256 evidence differs from the bytes.
        """
        capture: dict[str, object] = cls._require_mapping(
            value=value,
            label=label,
        )
        if set(capture) != {"base64", "byte_count", "sha256"}:
            raise ValueError(f"{label} fields differ from the capture")
        encoded: str = cls._require_string(
            value=capture["base64"],
            label=f"{label}.base64",
        )
        byte_count_value: object = capture["byte_count"]
        if type(byte_count_value) is not int:
            raise TypeError(f"{label}.byte_count must be an integer")
        byte_count: int = byte_count_value
        digest: str = cls._require_string(
            value=capture["sha256"],
            label=f"{label}.sha256",
        )
        wire: bytes = base64.b64decode(encoded, validate=True)
        if len(wire) != byte_count:
            raise ValueError(f"{label} byte count differs from the bytes")
        if hashlib.sha256(wire).hexdigest() != digest:
            raise ValueError(f"{label} digest differs from the bytes")
        return wire

    @classmethod
    def _require_mapping(
        cls,
        *,
        value: object,
        label: str,
    ) -> dict[str, object]:
        """Return one exact string-keyed JSON object.

        Parameters
        ----------
        value
            Decoded JSON value.
        label
            Semantic field name used in diagnostics.

        Returns
        -------
        dict[str, object]
            String-keyed copy of the JSON object.

        Raises
        ------
        TypeError
            The value is not a JSON object with built-in string keys.
        """
        if not isinstance(value, dict) or any(
            type(key) is not str for key in value
        ):
            raise TypeError(f"{label} must be a string-keyed object")
        return {key: item for key, item in value.items() if type(key) is str}

    @classmethod
    def _require_string(
        cls,
        *,
        value: object,
        label: str,
    ) -> str:
        """Return one exact built-in string.

        Parameters
        ----------
        value
            Decoded JSON value.
        label
            Semantic field name used in diagnostics.

        Returns
        -------
        str
            Exact built-in string value.

        Raises
        ------
        TypeError
            The value is not a built-in string.
        """
        if type(value) is not str:
            raise TypeError(f"{label} must be a string")
        return value


class TestReferencesPdfProvisionCompiledBindingAcceptance:
    """Own the References descriptor compiler/runtime acceptance.

    The owner exercises the public ``WorkflowCompiler`` and effectful runtime
    coordination functions with one immutable external descriptor capture.
    Its tests demonstrate compiler-only binding construction, exact correlation,
    closed-outcome handling, and fail-closed compatibility without presenting
    the synthetic fixture as production documentation or invoking its effect.
    """

    def test__owner_oracle__matches_exact_references_capture(
        self,
        repository_root: Path,
    ) -> None:
        """Verify immutable owner provenance and canonical descriptor bytes.

        The test reads the maintained resource through ``repository_root`` and
        compares it with independently reviewed revision, tree, task-context,
        source, bundle, descriptor, manifest, and manual-binding identities.
        Exact equality is required.  Passing proves only that the Workflow
        acceptance consumes the reviewed non-production owner capture.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )

        assert oracle.references_revision == _REFERENCES_REVISION
        assert oracle.references_tree == _REFERENCES_TREE
        assert oracle.task_context == _TASK_CONTEXT
        assert oracle.source_bundle_sha256 == _SOURCE_BUNDLE_SHA256
        assert oracle.descriptor_source_sha256 == _DESCRIPTOR_SOURCE_SHA256
        assert oracle.descriptor.content_identity == _DESCRIPTOR_IDENTITY
        assert oracle.manifest.content_identity == _MANIFEST_IDENTITY
        assert oracle.synthetic_task_identity.value == _SYNTHETIC_TASK_IDENTITY
        assert (
            oracle.synthetic_method_identity.value == _SYNTHETIC_METHOD_IDENTITY
        )
        assert oracle.manual_binding_identity == _MANUAL_BINDING_IDENTITY
        assert oracle.manual_task_path == (
            "projectkoios",
            "references",
            "workflows",
            "documents",
            "pdf",
            "provision",
        )
        assert oracle.manual_transition_name == "provision-reference-pdf"
        assert oracle.manifest.distribution_sha256 == _SOURCE_BUNDLE_SHA256
        assert oracle.manifest.descriptors == (oracle.descriptor,)

    def test__compile__emits_exact_owner_semantic_binding(
        self,
        repository_root: Path,
    ) -> None:
        """Compile the external descriptor into one exact plan binding.

        A canonical Workflow source declares roles compatible with the captured
        owner descriptor.  ``WorkflowCompiler`` is the sole binding producer.
        The independent expectations cover the complete path, transition,
        descriptor, manifest, and source identities.  No owner host or effect
        is imported or invoked.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        selection: WorkflowEffectfulTaskMethodImplementationSelection = (
            self._selection(
                workflow=workflow,
                descriptor=oracle.descriptor,
                manifest=oracle.manifest,
            )
        )
        closure: WorkflowExecutionPlanClosure = self._compile(
            workflow=workflow,
            selection=selection,
        )
        assert len(closure.plans) == 1
        plan: WorkflowExecutionPlan = closure.plans[0]
        assert closure.root_execution_plan_identity == plan.identity
        assert plan.workflow_identity == workflow.identity
        assert plan.compiler_descriptor == compiler_descriptor()
        assert plan.cpn_execution_profile == profile()
        assert len(plan.effectful_task_method_bindings) == 1
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            plan.effectful_task_method_bindings[0]
        )

        assert binding.task_identity == workflow.identity
        assert binding.method_boundary_identity == (
            workflow.method_boundaries[0].identity
        )
        assert binding.task_path == (
            "references-pdf-provision-compiled-binding",
        )
        assert binding.transition_name.value == (
            "references-pdf-provision-compiled-binding/provide"
        )
        assert binding.descriptor == oracle.descriptor
        assert binding.manifest == oracle.manifest
        assert binding.contract_version == WORKFLOW_SDK_VERSION
        assert binding.content_identity != oracle.manual_binding_identity

    def test__compile__rejects_synthetic_selection_without_identity_rewrite(
        self,
        repository_root: Path,
    ) -> None:
        """Reproduce the owner selection's canonical-identity incompatibility.

        The References fixture identities hash two literal strings, whereas a
        canonical SDK ``Workflow`` and method boundary hash their complete
        authoring mappings.  The exact synthetic selection is passed unchanged
        and compilation must fail as missing rather than regenerating an
        identity, adding an alias, or weakening selection validation.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        synthetic: WorkflowEffectfulTaskMethodImplementationSelection = (
            WorkflowEffectfulTaskMethodImplementationSelection(
                task_identity=oracle.synthetic_task_identity,
                method_boundary_identity=oracle.synthetic_method_identity,
                descriptor=oracle.descriptor,
                manifest=oracle.manifest,
            )
        )

        assert workflow.identity != oracle.synthetic_task_identity
        assert (
            workflow.method_boundaries[0].identity
            != oracle.synthetic_method_identity
        )
        with pytest.raises(
            ValueError,
            match="no effectful implementation selection",
        ):
            self._compile(workflow=workflow, selection=synthetic)

    def test__compile__rejects_substituted_descriptor_contract(
        self,
        repository_root: Path,
    ) -> None:
        """Reject an implementation whose input role differs from the source.

        The substituted descriptor changes one owner role while retaining the
        same canonical Task identity.  The compiler's public compatibility
        check is the system under test, and the independently chosen wrong role
        is the negative oracle.  This does not exercise owner behavior.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        original_input: WorkflowPayloadContract = (
            oracle.descriptor.input_contracts[0]
        )
        substituted_input: WorkflowPayloadContract = replace(
            original_input,
            role="substituted-reference-document-intent",
        )
        substituted_descriptor: EffectfulTaskMethodImplementationDescriptor = (
            replace(
                oracle.descriptor,
                input_contracts=(substituted_input,),
            )
        )
        substituted_manifest: EffectfulTaskMethodImplementationManifest = (
            replace(
                oracle.manifest,
                descriptors=(substituted_descriptor,),
            )
        )
        selection: WorkflowEffectfulTaskMethodImplementationSelection = (
            self._selection(
                workflow=workflow,
                descriptor=substituted_descriptor,
                manifest=substituted_manifest,
            )
        )

        with pytest.raises(ValueError, match="input role order differs"):
            self._compile(workflow=workflow, selection=selection)

    def test__runtime__correlates_compiler_bindings_and_rejects_other_plan(
        self,
        repository_root: Path,
    ) -> None:
        """Reject an outcome validated through another compiler-emitted plan.

        Two canonical Workflow sources compile the same owner semantics into
        distinct bindings.  An intent from the reviewed plan validates against
        its own binding and fails against the second compiler-emitted binding.
        This proves substitution rejection without directly constructing a
        binding in the acceptance path.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        first_workflow: Workflow = self._workflow(
            descriptor=oracle.descriptor,
            task_id="references-pdf-provision-compiled-binding",
        )
        second_workflow: Workflow = self._workflow(
            descriptor=oracle.descriptor,
            task_id="references-pdf-provision-substituted-plan",
        )
        first_binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._compiled_binding(
                workflow=first_workflow,
                selection=self._selection(
                    workflow=first_workflow,
                    descriptor=oracle.descriptor,
                    manifest=oracle.manifest,
                ),
            )
        )
        second_binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._compiled_binding(
                workflow=second_workflow,
                selection=self._selection(
                    workflow=second_workflow,
                    descriptor=oracle.descriptor,
                    manifest=oracle.manifest,
                ),
            )
        )
        intent: EffectfulTaskMethodIntent = self._intent(
            binding=first_binding,
        )
        outcome: EffectfulTaskMethodOutcome = self._outcome(
            descriptor=oracle.descriptor,
            intent=intent,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
        )

        validate_effectful_task_method_outcome(
            binding=first_binding,
            intent=intent,
            outcome=outcome,
        )
        with pytest.raises(ValueError, match="binding correlation"):
            validate_effectful_task_method_outcome(
                binding=second_binding,
                intent=intent,
                outcome=outcome,
            )

    @pytest.mark.parametrize(
        ("kind", "blocks_automatic_redispatch"),
        (
            pytest.param(
                EffectfulTaskMethodOutcomeKind.REJECTED_BEFORE_EFFECT,
                False,
                id="rejected-before-effect-allows-separate-authorized-attempt",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED,
                False,
                id="known-not-applied-allows-separate-authorized-attempt",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.SUCCEEDED,
                True,
                id="succeeded-blocks-replacement-dispatch",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY,
                True,
                id="failed-after-apply-blocks-replacement-dispatch",
            ),
            pytest.param(
                EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
                True,
                id="ambiguous-blocks-replacement-dispatch",
            ),
        ),
    )
    def test__closed_outcomes__validate_and_enforce_generic_policy(
        self,
        repository_root: Path,
        kind: EffectfulTaskMethodOutcomeKind,
        blocks_automatic_redispatch: bool,
    ) -> None:
        """Validate every closed outcome and its literal redispatch decision.

        Each semantic parameter has the same public construction, validation,
        and policy oracle.  The expected Boolean values are literal policy
        expectations independent of the production predicate.  Only success
        may produce the declared CPN result; the other variants must fail
        admission without invoking an owner host.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        kind
            One member of the complete closed effectful outcome taxonomy.
        blocks_automatic_redispatch
            Independently declared replacement-dispatch expectation.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._compiled_binding(
                workflow=workflow,
                selection=self._selection(
                    workflow=workflow,
                    descriptor=oracle.descriptor,
                    manifest=oracle.manifest,
                ),
            )
        )
        intent: EffectfulTaskMethodIntent = self._intent(binding=binding)
        outcome: EffectfulTaskMethodOutcome = self._outcome(
            descriptor=oracle.descriptor,
            intent=intent,
            kind=kind,
        )

        validate_effectful_task_method_outcome(
            binding=binding,
            intent=intent,
            outcome=outcome,
        )
        assert (
            effectful_task_method_outcome_blocks_automatic_redispatch(outcome)
            is blocks_automatic_redispatch
        )
        if kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED:
            assert admit_effectful_task_method_success(
                binding=binding,
                intent=intent,
                outcome=outcome,
            ) == self._payload(
                contract=oracle.descriptor.output_contracts[0],
                payload=b'{"status":"bound"}',
            )
        else:
            with pytest.raises(ValueError, match="only SUCCEEDED"):
                admit_effectful_task_method_success(
                    binding=binding,
                    intent=intent,
                    outcome=outcome,
                )

    def test__success__replays_retained_result_without_owner_invocation(
        self,
        repository_root: Path,
    ) -> None:
        """Replay one retained success entirely through immutable records.

        The test invokes the pure admission function twice with one correlated
        compiler-derived binding, intent, and retained outcome.  Exact payload
        equality is the oracle.  No References host, backend, provider, stream,
        path, or capability is imported, so the result is limited to record
        replay and does not claim durable host recovery.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._compiled_binding(
                workflow=workflow,
                selection=self._selection(
                    workflow=workflow,
                    descriptor=oracle.descriptor,
                    manifest=oracle.manifest,
                ),
            )
        )
        intent: EffectfulTaskMethodIntent = self._intent(binding=binding)
        outcome: EffectfulTaskMethodOutcome = self._outcome(
            descriptor=oracle.descriptor,
            intent=intent,
            kind=EffectfulTaskMethodOutcomeKind.SUCCEEDED,
        )

        first: WorkflowInlinePayload | None = (
            admit_effectful_task_method_success(
                binding=binding,
                intent=intent,
                outcome=outcome,
            )
        )
        replayed: WorkflowInlinePayload | None = (
            admit_effectful_task_method_success(
                binding=binding,
                intent=intent,
                outcome=outcome,
            )
        )

        assert first is not None
        assert replayed == first
        assert replayed.payload == b'{"status":"bound"}'

    def test__outcome__rejects_occurrence_and_attempt_substitution(
        self,
        repository_root: Path,
    ) -> None:
        """Reject outcomes attributed to another occurrence or attempt.

        The valid outcome is derived from a compiler-bound intent.
        Independently changed occurrence and attempt identifiers form distinct
        negative partitions and both must fail the public correlation
        validator.  The test does not interpret owner evidence or execute an
        effect.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.
        """
        oracle: ReferencesPdfProvisionOracle = self._oracle(
            repository_root=repository_root
        )
        workflow: Workflow = self._workflow(descriptor=oracle.descriptor)
        binding: WorkflowEffectfulTaskMethodImplementationBinding = (
            self._compiled_binding(
                workflow=workflow,
                selection=self._selection(
                    workflow=workflow,
                    descriptor=oracle.descriptor,
                    manifest=oracle.manifest,
                ),
            )
        )
        intent: EffectfulTaskMethodIntent = self._intent(binding=binding)
        valid: EffectfulTaskMethodOutcome = self._outcome(
            descriptor=oracle.descriptor,
            intent=intent,
            kind=EffectfulTaskMethodOutcomeKind.AMBIGUOUS,
        )
        changed_occurrence: EffectfulTaskMethodOutcome = replace(
            valid,
            occurrence_identifier="run-1:other-occurrence",
        )
        changed_attempt: EffectfulTaskMethodOutcome = replace(
            valid,
            attempt_identifier="run-1:other-attempt",
        )

        with pytest.raises(ValueError, match="occurrence correlation"):
            validate_effectful_task_method_outcome(
                binding=binding,
                intent=intent,
                outcome=changed_occurrence,
            )
        with pytest.raises(ValueError, match="attempt correlation"):
            validate_effectful_task_method_outcome(
                binding=binding,
                intent=intent,
                outcome=changed_attempt,
            )

    def _oracle(self, *, repository_root: Path) -> ReferencesPdfProvisionOracle:
        """Load the exact owner capture for this test owner.

        Parameters
        ----------
        repository_root
            Active Workflow checkout root supplied by pytest configuration.

        Returns
        -------
        ReferencesPdfProvisionOracle
            Validated immutable owner capture.
        """
        return ReferencesPdfProvisionOracle.from_path(
            path=repository_root / _ORACLE_PATH
        )

    def _workflow(
        self,
        *,
        descriptor: EffectfulTaskMethodImplementationDescriptor,
        task_id: str = "references-pdf-provision-compiled-binding",
    ) -> Workflow:
        """Construct one canonical effectful Workflow source fixture.

        Parameters
        ----------
        descriptor
            Exact external implementation descriptor whose semantic contracts
            define the Task method boundary.
        task_id
            Canonical source identity seed for one independent plan.

        Returns
        -------
        Workflow
            Complete immutable source value with one EFFECTFUL method.
        """
        control_color: CpnColorName = CpnColorName("control")
        payload_color: CpnColorName = CpnColorName("payload")
        intent_place: CpnPlaceName = CpnPlaceName("intent-reference")
        partial_place: CpnPlaceName = CpnPlaceName("partial-effect")
        ready_place: CpnPlaceName = CpnPlaceName("ready")
        receipt_place: CpnPlaceName = CpnPlaceName("receipt")
        unbound_place: CpnPlaceName = CpnPlaceName("received-unbound")
        request_place: CpnPlaceName = CpnPlaceName("request")
        transition_name: CpnTransitionName = CpnTransitionName("provide")
        intent_variable: CpnBindingVariableName = CpnBindingVariableName(
            "intent"
        )
        request_variable: CpnBindingVariableName = CpnBindingVariableName(
            "request"
        )
        definition: CpnDefinition = CpnDefinition(
            name=CpnDefinitionName("references-pdf-provision-acceptance"),
            colors=(
                CpnColorDefinition(
                    name=control_color,
                    allowed_value_kinds=(CpnValueKind.NONE,),
                ),
                CpnColorDefinition(
                    name=payload_color,
                    allowed_value_kinds=(CpnValueKind.STRING,),
                ),
            ),
            places=(
                CpnPlaceDefinition(
                    name=intent_place,
                    allowed_color_names=(payload_color,),
                ),
                CpnPlaceDefinition(
                    name=partial_place,
                    allowed_color_names=(payload_color,),
                ),
                CpnPlaceDefinition(
                    name=ready_place,
                    allowed_color_names=(control_color,),
                ),
                CpnPlaceDefinition(
                    name=receipt_place,
                    allowed_color_names=(payload_color,),
                ),
                CpnPlaceDefinition(
                    name=unbound_place,
                    allowed_color_names=(payload_color,),
                ),
                CpnPlaceDefinition(
                    name=request_place,
                    allowed_color_names=(control_color,),
                ),
            ),
            transitions=(
                CpnTransitionDefinition(
                    name=transition_name,
                    input_variable_names=(intent_variable, request_variable),
                    external_output_variable_names=(),
                    guard=CpnGuardExpression(CpnGuardOperator.TRUE),
                ),
            ),
            arcs=(
                CpnArcDefinition(
                    name=CpnArcName("consume-intent"),
                    place_name=intent_place,
                    transition_name=transition_name,
                    input_inscription=CpnInputInscription(
                        mode=CpnInputMode.CONSUME,
                        patterns=(
                            CpnTokenPattern(
                                variable_name=intent_variable,
                                allowed_color_names=(payload_color,),
                            ),
                        ),
                    ),
                ),
                CpnArcDefinition(
                    name=CpnArcName("consume-request"),
                    place_name=request_place,
                    transition_name=transition_name,
                    input_inscription=CpnInputInscription(
                        mode=CpnInputMode.CONSUME,
                        patterns=(
                            CpnTokenPattern(
                                variable_name=request_variable,
                                allowed_color_names=(control_color,),
                            ),
                        ),
                    ),
                ),
            ),
            transition_priority=(transition_name,),
        )
        fragment: CpnFragment = CpnFragment(
            definition=definition,
            entry_ports=(
                CpnFragmentPort(
                    name=CpnFragmentPortName("intent-reference"),
                    place_name=intent_place,
                    color_name=payload_color,
                ),
                CpnFragmentPort(
                    name=CpnFragmentPortName("request"),
                    place_name=request_place,
                    color_name=control_color,
                ),
            ),
            exit_ports=(
                CpnFragmentPort(
                    name=CpnFragmentPortName("partial-effect"),
                    place_name=partial_place,
                    color_name=payload_color,
                ),
                CpnFragmentPort(
                    name=CpnFragmentPortName("ready"),
                    place_name=ready_place,
                    color_name=control_color,
                ),
                CpnFragmentPort(
                    name=CpnFragmentPortName("receipt"),
                    place_name=receipt_place,
                    color_name=payload_color,
                ),
                CpnFragmentPort(
                    name=CpnFragmentPortName("received-unbound"),
                    place_name=unbound_place,
                    color_name=payload_color,
                ),
            ),
            contract_version=WORKFLOW_SDK_VERSION,
        )
        input_contract: WorkflowTaskPayloadContract = (
            self._task_payload_contract(contract=descriptor.input_contracts[0])
        )
        output_contract: WorkflowTaskPayloadContract = (
            self._task_payload_contract(contract=descriptor.output_contracts[0])
        )
        error_ports: tuple[TaskErrorPort, ...] = tuple(
            TaskErrorPort(
                contract=TaskErrorContract(
                    error_code=error.error_code,
                    payload_contract=self._task_payload_contract(
                        contract=error.payload_contract
                    ),
                    contract_version=WORKFLOW_SDK_VERSION,
                ),
                port_name=CpnFragmentPortName(
                    error.error_code.removeprefix("reference-document-")
                ),
            )
            for error in descriptor.error_contracts
        )
        method: TaskMethodBoundary = TaskMethodBoundary(
            method_name="provide",
            arguments=(
                TaskArgumentPort(
                    role=descriptor.input_contracts[0].role,
                    ordinal=0,
                    payload_contract=input_contract,
                    port_name=CpnFragmentPortName("intent-reference"),
                ),
            ),
            request_port_name=CpnFragmentPortName("request"),
            transition_name=transition_name,
            result=TaskResultPort(
                contract=TaskPayloadResultContract(
                    payload_contract=output_contract
                ),
                port_name=CpnFragmentPortName("receipt"),
            ),
            errors=error_ports,
            route_kind=TaskMethodRouteKind.EFFECTFUL,
            contract_version=WORKFLOW_SDK_VERSION,
        )
        return Workflow(
            task_id=task_id,
            title="Validate References PDF provision compiled binding",
            objective=(
                "Compile exact References descriptor semantics into the "
                "existing plan-bound effectful runtime."
            ),
            inputs=("Exact owner descriptor and manifest capture.",),
            outputs=("Compiler-emitted effectful plan binding evidence.",),
            acceptance=(
                "Compiler and runtime correlation remain exact and pure.",
            ),
            non_goals=("Do not execute or adopt the References owner effect.",),
            fragment=fragment,
            constructor_boundary=TaskConstructorBoundary(
                arguments=(),
                initial_control_port_name=CpnFragmentPortName("ready"),
                admission_errors=(),
                contract_version=WORKFLOW_SDK_VERSION,
            ),
            method_boundaries=(method,),
            tasks={},
        )

    def _task_payload_contract(
        self,
        *,
        contract: WorkflowPayloadContract,
    ) -> WorkflowTaskPayloadContract:
        """Project one inline implementation contract into Task authoring.

        Parameters
        ----------
        contract
            Exact external implementation payload contract.

        Returns
        -------
        WorkflowTaskPayloadContract
            Role-free Task contract with identical semantic identities and
            owner byte limit.
        """
        return WorkflowTaskPayloadContract(
            owner_identity=contract.owner_identity,
            payload_type_identity=contract.payload_type_identity,
            schema_identity=contract.schema_identity,
            codec_identity=contract.codec_identity,
            representation_identity=contract.representation_identity,
            media_type=contract.media_type,
            maximum_owner_byte_length=contract.maximum_byte_length,
            contract_version=WORKFLOW_SDK_VERSION,
        )

    def _selection(
        self,
        *,
        workflow: Workflow,
        descriptor: EffectfulTaskMethodImplementationDescriptor,
        manifest: EffectfulTaskMethodImplementationManifest,
    ) -> WorkflowEffectfulTaskMethodImplementationSelection:
        """Select exact semantics for the canonical Workflow method.

        Parameters
        ----------
        workflow
            Canonical source fixture whose first method is EFFECTFUL.
        descriptor
            Selected exact external descriptor semantics.
        manifest
            Exact external implementation manifest.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationSelection
            Post-authoring selection correlated to canonical source identities.
        """
        return WorkflowEffectfulTaskMethodImplementationSelection(
            task_identity=workflow.identity,
            method_boundary_identity=workflow.method_boundaries[0].identity,
            descriptor=descriptor,
            manifest=manifest,
        )

    def _compile(
        self,
        *,
        workflow: Workflow,
        selection: WorkflowEffectfulTaskMethodImplementationSelection,
    ) -> WorkflowExecutionPlanClosure:
        """Compile one canonical source and one effectful selection.

        Parameters
        ----------
        workflow
            Complete canonical source fixture.
        selection
            Exact implementation selection to consume.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Closed plan graph produced by ``WorkflowCompiler``.
        """
        return WorkflowCompiler.compile(
            workflow=workflow,
            pure_implementation_selections=(),
            effectful_implementation_selections=(selection,),
            cpn_execution_profile=profile(),
            compiler_descriptor=compiler_descriptor(),
        )

    def _compiled_binding(
        self,
        *,
        workflow: Workflow,
        selection: WorkflowEffectfulTaskMethodImplementationSelection,
    ) -> WorkflowEffectfulTaskMethodImplementationBinding:
        """Return the sole binding emitted by ``WorkflowCompiler``.

        Parameters
        ----------
        workflow
            Complete canonical source fixture.
        selection
            Exact implementation selection to consume.

        Returns
        -------
        WorkflowEffectfulTaskMethodImplementationBinding
            Sole compiler-emitted binding in the root execution plan.

        Raises
        ------
        AssertionError
            The compiler does not emit exactly one root plan and one effectful
            binding for the fixture.
        """
        closure: WorkflowExecutionPlanClosure = self._compile(
            workflow=workflow,
            selection=selection,
        )
        root: WorkflowExecutionPlan = next(
            plan
            for plan in closure.plans
            if plan.identity == closure.root_execution_plan_identity
        )
        assert len(root.effectful_task_method_bindings) == 1
        return root.effectful_task_method_bindings[0]

    def _intent(
        self,
        *,
        binding: WorkflowEffectfulTaskMethodImplementationBinding,
    ) -> EffectfulTaskMethodIntent:
        """Construct one plan-bound intent from bounded path-free JSON.

        Parameters
        ----------
        binding
            Sole compiler-emitted effectful binding.

        Returns
        -------
        EffectfulTaskMethodIntent
            Immutable occurrence- and attempt-correlated intent.
        """
        input_payload: WorkflowInlinePayload = self._payload(
            contract=binding.descriptor.input_contracts[0],
            payload=b'{"request_id":"fixture"}',
        )
        return construct_effectful_task_method_intent(
            binding=binding,
            occurrence_identifier="run-1:occurrence-1",
            attempt_identifier="run-1:attempt-1",
            attempt_ordinal=0,
            inputs=(input_payload,),
        )

    def _outcome(
        self,
        *,
        descriptor: EffectfulTaskMethodImplementationDescriptor,
        intent: EffectfulTaskMethodIntent,
        kind: EffectfulTaskMethodOutcomeKind,
    ) -> EffectfulTaskMethodOutcome:
        """Construct one valid closed outcome with literal owner evidence.

        Parameters
        ----------
        descriptor
            Exact external descriptor declaring payload alternatives.
        intent
            Correlated plan-bound immutable intent.
        kind
            Closed outcome variant to construct.

        Returns
        -------
        EffectfulTaskMethodOutcome
            Structurally valid outcome for generic Workflow validation.
        """
        evidence: WorkflowInlinePayload = self._payload(
            contract=descriptor.evidence_contracts[0],
            payload=b'{"owner_state":"exact"}',
        )
        outputs: tuple[WorkflowInlinePayload, ...] = ()
        error_code: str | None = None
        error_payload: WorkflowInlinePayload | None = None
        reason_codes: tuple[str, ...] = ()
        if kind is EffectfulTaskMethodOutcomeKind.SUCCEEDED:
            outputs = (
                self._payload(
                    contract=descriptor.output_contracts[0],
                    payload=b'{"status":"bound"}',
                ),
            )
        elif kind is EffectfulTaskMethodOutcomeKind.FAILED_AFTER_APPLY:
            error_contract: EffectfulTaskMethodErrorContract = (
                descriptor.error_contracts[0]
            )
            error_code = error_contract.error_code
            error_payload = self._payload(
                contract=error_contract.payload_contract,
                payload=b'{"error":"partial"}',
            )
        elif kind is EffectfulTaskMethodOutcomeKind.REJECTED_BEFORE_EFFECT:
            reason_codes = ("authority-rejected",)
        elif kind is EffectfulTaskMethodOutcomeKind.KNOWN_NOT_APPLIED:
            reason_codes = ("owner-state-absent",)
        else:
            reason_codes = ("owner-state-ambiguous",)
        return EffectfulTaskMethodOutcome(
            intent_content_identity=intent.content_identity,
            occurrence_identifier=intent.occurrence_identifier,
            attempt_identifier=intent.attempt_identifier,
            kind=kind,
            outputs=outputs,
            error_code=error_code,
            error_payload=error_payload,
            reason_codes=reason_codes,
            evidence=(evidence,),
        )

    def _payload(
        self,
        *,
        contract: WorkflowPayloadContract,
        payload: bytes,
    ) -> WorkflowInlinePayload:
        """Construct one exact bounded inline payload for a declared role.

        Parameters
        ----------
        contract
            Exact descriptor payload contract.
        payload
            Small canonical synthetic JSON bytes without paths or capabilities.

        Returns
        -------
        WorkflowInlinePayload
            Digest-checked payload matching the declared semantic contract.
        """
        return WorkflowInlinePayload(
            role=contract.role,
            owner_identity=contract.owner_identity,
            payload_type_identity=contract.payload_type_identity,
            schema_identity=contract.schema_identity,
            codec_identity=contract.codec_identity,
            representation_identity=contract.representation_identity,
            media_type=contract.media_type,
            payload=payload,
            byte_length=len(payload),
            payload_sha256=hashlib.sha256(payload).hexdigest(),
        )

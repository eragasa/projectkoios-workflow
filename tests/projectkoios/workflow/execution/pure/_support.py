"""Shared synthetic support for pure Workflow software-verification tests.

The support constructs immutable compiler inputs, markings, and owner-boundary
fixtures. It performs no live owner effect, durable persistence, deployment,
release, or production-adoption verification.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from types import ModuleType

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
    CpnOutputInscription,
    CpnTokenPattern,
    CpnTokenTemplate,
    CpnValueExpression,
    CpnValueExpressionKind,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import (
    CpnBinding,
    CpnMarking,
    CpnPlaceMarking,
)
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.transition.name import CpnTransitionName
from projectkoios.petrinet.cpn.values import CpnToken, CpnValue, CpnValueKind
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.execution_plan_bindings import (
    WorkflowTaskImplementationBinding,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowPureTaskImplementationSelection,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.execution.pure import (
    WorkflowPureAdmittedOutputs,
    WorkflowPureExecutionState,
    WorkflowPurePlan,
    WorkflowPureTaskDecision,
    WorkflowPureTaskRuntime,
)
from projectkoios.workflow.sdk.cpn.fragment import CpnFragment
from projectkoios.workflow.sdk.cpn.port import CpnFragmentPort
from projectkoios.workflow.sdk.firing import (
    Firer,
    WorkflowFirerDescriptor,
    WorkflowFiringFailed,
    WorkflowFiringRejected,
    WorkflowFiringRequest,
    WorkflowFiringResult,
    WorkflowFiringSucceeded,
)
from projectkoios.workflow.sdk.identities import (
    WorkflowPayloadCodecIdentity,
    WorkflowPayloadOwnerIdentity,
    WorkflowPayloadRepresentationIdentity,
    WorkflowPayloadSchemaIdentity,
    WorkflowPayloadTypeIdentity,
)
from projectkoios.workflow.sdk.payloads import (
    WorkflowInlinePayload,
    WorkflowPayloadContract,
)
from projectkoios.workflow.sdk.task.boundary.contracts import (
    TaskPayloadResultContract,
)
from projectkoios.workflow.sdk.task.boundary.records import (
    TaskMethodBoundary,
    TaskResultPort,
)
from projectkoios.workflow.sdk.task.payloads import (
    WorkflowDomainPayloadReference,
    WorkflowTaskPayloadContract,
)
from projectkoios.workflow.sdk.task.source import Task, Workflow


class _FixtureFirer(Firer):
    """Represent an isolated owner Firer for the pure execution tests.

    The fixture returns a selected closed SDK result correlated to the supplied
    request. It records requests only for local assertions and does not
    establish external-owner acceptance or live integration behavior.
    """

    _descriptor: WorkflowFirerDescriptor
    _outcome: str
    _outputs: tuple[WorkflowInlinePayload, ...]
    requests: list[WorkflowFiringRequest]

    __slots__: tuple[str, ...] = (
        "_descriptor",
        "_outcome",
        "_outputs",
        "requests",
    )

    def __init__(
        self,
        *,
        descriptor: WorkflowFirerDescriptor,
        outcome: str = "succeeded",
        outputs: tuple[WorkflowInlinePayload, ...] = (),
    ) -> None:
        """Initialize the isolated owner boundary.

        Parameters
        ----------
        descriptor
            Exact descriptor emitted into the compiler binding.
        outcome
            Nominal owner outcome or the requested success digest fault.
        outputs
            Exact successful inline outputs returned by the fixture.
        """
        if type(outputs) is not tuple or any(
            type(item) is not WorkflowInlinePayload for item in outputs
        ):
            raise TypeError("outputs must be a tuple of WorkflowInlinePayload")
        self._descriptor = descriptor
        self._outcome = outcome
        self._outputs = outputs
        self.requests: list[WorkflowFiringRequest] = []

    @property
    def descriptor(self) -> WorkflowFirerDescriptor:
        """Return the exact compiler-selected descriptor.

        Returns
        -------
        WorkflowFirerDescriptor
            Descriptor used by the SDK template method for request validation.
        """
        return self._descriptor

    def _fire(self, *, request: WorkflowFiringRequest) -> WorkflowFiringResult:
        """Return one exact result correlated to the request.

        Parameters
        ----------
        request
            SDK-validated pure firing request under test.

        Returns
        -------
        WorkflowFiringResult
            Correlated synthetic success, rejection or known failure. A
            success can carry a deliberately missing or substituted digest.
        """
        self.requests.append(request)
        if self._outcome == "rejected":
            return WorkflowFiringRejected(
                request_identity=request.identity,
                occurrence_identity=request.context.occurrence_identity,
                attempt_identity=request.context.attempt_identity,
                firer_identity=request.firer_identity,
                reason_codes=("fixture_rejected",),
                evidence=(),
            )
        if self._outcome == "failed":
            return WorkflowFiringFailed(
                request_identity=request.identity,
                occurrence_identity=request.context.occurrence_identity,
                attempt_identity=request.context.attempt_identity,
                firer_identity=request.firer_identity,
                failure_codes=("fixture_failed",),
                evidence=(),
            )
        success: WorkflowFiringSucceeded = WorkflowFiringSucceeded(
            request_identity=request.identity,
            occurrence_identity=request.context.occurrence_identity,
            attempt_identity=request.context.attempt_identity,
            firer_identity=request.firer_identity,
            outputs=self._outputs,
            evidence=(),
        )
        if self._outcome == "missing-digest":
            object.__delattr__(success, "identity")
        elif self._outcome == "wrong-digest":
            object.__setattr__(
                success, "identity", type(success.identity)(value="f" * 64)
            )
        return success


class PureExecutionFixtureRuntime(WorkflowPureTaskRuntime):
    """Represent one isolated compiler-bound Task runtime.

    The adapter exercises the real SDK `Firer` template method and the public
    pure execution boundary with empty or one-output synthetic payload
    contracts. It does not prove external owner storage or durable retention.
    """

    _binding: WorkflowTaskImplementationBinding
    _fail_admission: bool
    _fail_input: bool
    _firer: _FixtureFirer
    _payload_references: tuple[WorkflowDomainPayloadReference, ...]
    admission_count: int

    __slots__: tuple[str, ...] = (
        "_binding",
        "_fail_admission",
        "_fail_input",
        "_firer",
        "_payload_references",
        "admission_count",
    )

    def __init__(
        self,
        *,
        binding: WorkflowTaskImplementationBinding,
        outcome: str = "succeeded",
        fail_input: bool = False,
        fail_admission: bool = False,
        outputs: tuple[WorkflowInlinePayload, ...] = (),
        payload_references: tuple[WorkflowDomainPayloadReference, ...] = (),
    ) -> None:
        """Initialize one exact binding adapter.

        Parameters
        ----------
        binding
            Exact compiler-emitted pure Task implementation binding.
        outcome
            Synthetic owner result selected by the owning test.
        fail_input
            Whether input materialization raises before owner invocation.
        fail_admission
            Whether output admission raises after owner success.
        outputs
            Exact successful owner outputs returned by the fixture Firer.
        payload_references
            Exact retained references corresponding to `outputs`.
        """
        if type(binding) is not WorkflowTaskImplementationBinding:
            raise TypeError("binding must be WorkflowTaskImplementationBinding")
        if type(fail_input) is not bool:
            raise TypeError("fail_input must be bool")
        if type(fail_admission) is not bool:
            raise TypeError("fail_admission must be bool")
        if type(payload_references) is not tuple or any(
            type(item) is not WorkflowDomainPayloadReference
            for item in payload_references
        ):
            raise TypeError(
                "payload_references must be a tuple of "
                "WorkflowDomainPayloadReference"
            )
        if len(outputs) != len(payload_references):
            raise ValueError(
                "outputs and payload_references must have equal length"
            )
        self._binding = binding
        self._fail_input = fail_input
        self._fail_admission = fail_admission
        self._firer = _FixtureFirer(
            descriptor=binding.firer_descriptor,
            outcome=outcome,
            outputs=outputs,
        )
        self._payload_references = payload_references
        self.admission_count = 0

    @property
    def implementation_binding(self) -> WorkflowTaskImplementationBinding:
        """Return the exact compiler binding.

        Returns
        -------
        WorkflowTaskImplementationBinding
            Binding served by this isolated runtime.
        """
        return self._binding

    @property
    def firer(self) -> Firer:
        """Return the exact isolated owner Firer.

        Returns
        -------
        Firer
            Runtime-enforced SDK owner boundary used by the executor.
        """
        return self._firer

    def materialize_inputs(
        self,
        *,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureTaskDecision,
    ) -> tuple[WorkflowInlinePayload, ...]:
        """Return the fixture's exact empty input contract.

        Parameters
        ----------
        state
            Current immutable execution state; unused because the descriptor has
            no input contracts.
        decision
            Exact scheduler decision; unused because no owner input is required.

        Returns
        -------
        tuple[WorkflowInlinePayload, ...]
            Empty tuple required by the compiler-selected descriptor.
        """
        del state, decision
        if self._fail_input:
            raise RuntimeError("synthetic input materialization failure")
        return ()

    def admit_outputs(
        self,
        *,
        state: WorkflowPureExecutionState,
        decision: WorkflowPureTaskDecision,
        request: WorkflowFiringRequest,
        result: WorkflowFiringSucceeded,
    ) -> WorkflowPureAdmittedOutputs:
        """Admit the exact owner result into retained references and the CPN.

        Parameters
        ----------
        state
            Immutable predecessor state; no payload authority mutation occurs.
        decision
            Exact selected Task transition and compiler binding.
        request
            Exact owner request correlated by the SDK template method.
        result
            Successful owner result admitted by this fixture.

        Returns
        -------
        WorkflowPureAdmittedOutputs
            Exact retained references and empty control-only CPN output binding.
        """
        del state, request
        if self._fail_admission:
            raise RuntimeError("synthetic output admission failure")
        if len(result.outputs) != len(self._payload_references):
            raise ValueError("fixture output count differs from references")
        self.admission_count += 1
        return WorkflowPureAdmittedOutputs(
            payload_references=self._payload_references,
            external_output_binding=CpnBinding(
                transition_name=decision.selected_binding.transition_name,
                variables=(),
            ),
        )

    @property
    def observed_requests(self) -> tuple[WorkflowFiringRequest, ...]:
        """Return requests observed by the isolated Firer.

        Returns
        -------
        tuple[WorkflowFiringRequest, ...]
            Immutable view used only by local software-verification assertions.
        """
        return tuple(self._firer.requests)


@dataclass(frozen=True, slots=True)
class PureExecutionFixture:
    """Own shared construction for pure Workflow execution tests.

    The fixture compiles immutable synthetic SDK source through
    `WorkflowCompiler`, constructs independent initial markings, and provides
    isolated owner adapters. It is test support, not an alternate compiler,
    scheduler, runtime, payload authority, or evidence oracle.
    """

    source_fixture: ModuleType

    def root_plan(
        self, *, closure: WorkflowExecutionPlanClosure
    ) -> WorkflowExecutionPlan:
        """Return the exact compiler-emitted root plan.

        Parameters
        ----------
        closure
            Public compiler closure containing the root and any child plans.

        Returns
        -------
        WorkflowExecutionPlan
            Plan whose identity equals the closure root identity.
        """
        return next(
            item
            for item in closure.plans
            if item.identity == closure.root_execution_plan_identity
        )

    def compile(
        self,
        *,
        workflow: Workflow | None = None,
        allow_reason_codes: bool = False,
        output_contract: WorkflowPayloadContract | None = None,
    ) -> tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan]:
        """Compile one synthetic Workflow through the public compiler.

        Parameters
        ----------
        workflow
            Optional source override. The maintained nested-Task fixture is used
            when omitted.
        allow_reason_codes
            Whether synthetic owner rejection and failure codes are admitted by
            the selected descriptor bounds.
        output_contract
            Optional exact nonempty successful owner-output contract.

        Returns
        -------
        tuple[WorkflowExecutionPlanClosure, WorkflowExecutionPlan]
            Exact compiler closure and its exact root plan.
        """
        source: Workflow = (
            self.source_fixture.workflow_with_task()
            if workflow is None
            else workflow
        )
        selections: tuple[WorkflowPureTaskImplementationSelection, ...] = (
            self.source_fixture.implementation_selection(task=source),
            *(
                self.source_fixture.implementation_selection(task=item)
                for item in source.tasks.values()
            ),
        )
        if allow_reason_codes:
            selections = tuple(
                self._with_reason_code_bound(selection=selection)
                for selection in selections
            )
        if output_contract is not None:
            if type(output_contract) is not WorkflowPayloadContract:
                raise TypeError(
                    "output_contract must be WorkflowPayloadContract or None"
                )
            selections = tuple(
                self._with_output_contract(
                    selection=selection,
                    output_contract=output_contract,
                )
                for selection in selections
            )
        closure: WorkflowExecutionPlanClosure = WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=tuple(
                sorted(
                    selections,
                    key=lambda item: (
                        item.task_identity.value,
                        item.method_boundary_identity.value,
                    ),
                )
            ),
            cpn_execution_profile=self.source_fixture.profile(),
            compiler_descriptor=self.source_fixture.compiler_descriptor(),
        )
        return closure, self.root_plan(closure=closure)

    def _with_reason_code_bound(
        self,
        *,
        selection: WorkflowPureTaskImplementationSelection,
    ) -> WorkflowPureTaskImplementationSelection:
        """Return one selection whose descriptor admits one reason code.

        Parameters
        ----------
        selection
            Exact compiler selection used by rejection and failure fixtures.

        Returns
        -------
        WorkflowPureTaskImplementationSelection
            Selection retaining a correlated descriptor and manifest update.

        Notes
        -----
        This helper owns synthetic fixture construction only. It does not alter
        production descriptor or compiler behavior.
        """
        descriptor: WorkflowFirerDescriptor = replace(
            selection.firer_descriptor,
            bounds=replace(
                selection.firer_descriptor.bounds,
                maximum_reason_count=1,
            ),
        )
        return replace(
            selection,
            firer_descriptor=descriptor,
            integration_manifest=replace(
                selection.integration_manifest,
                firer_descriptors=(descriptor,),
            ),
        )

    def _with_output_contract(
        self,
        *,
        selection: WorkflowPureTaskImplementationSelection,
        output_contract: WorkflowPayloadContract,
    ) -> WorkflowPureTaskImplementationSelection:
        """Return one selection admitting an exact nonempty owner output.

        Parameters
        ----------
        selection
            Exact compiler selection used by the output fixture.
        output_contract
            Exact successful output contract served by the fixture Firer.

        Returns
        -------
        WorkflowPureTaskImplementationSelection
            Selection retaining a correlated descriptor and manifest update.
        """
        descriptor: WorkflowFirerDescriptor = replace(
            selection.firer_descriptor,
            output_contracts=(output_contract,),
            bounds=replace(
                selection.firer_descriptor.bounds,
                maximum_output_count=1,
                maximum_output_bytes=output_contract.maximum_byte_length,
                maximum_total_bytes=max(
                    selection.firer_descriptor.bounds.maximum_total_bytes,
                    output_contract.maximum_byte_length,
                ),
            ),
        )
        return replace(
            selection,
            firer_descriptor=descriptor,
            integration_manifest=replace(
                selection.integration_manifest,
                firer_descriptors=(descriptor,),
            ),
        )

    def terminal_place(self, *, plan: WorkflowExecutionPlan) -> CpnPlaceName:
        """Return the independently expected compiled result place.

        Parameters
        ----------
        plan
            Exact compiler root plan under test.

        Returns
        -------
        CpnPlaceName
            Sole result place selected by the synthetic source contract.
        """
        return next(
            item.name
            for item in plan.compiled_cpn_definition.definition.places
            if item.name.value.endswith("/result")
        )

    def marking(
        self,
        *,
        plan: WorkflowExecutionPlan,
        token_place_suffix: str | None,
        identifier: str = "fixture-marking",
    ) -> CpnMarking:
        """Construct one complete marking with at most one control token.

        Parameters
        ----------
        plan
            Exact compiler plan whose CPN owns the marking.
        token_place_suffix
            Unique source-derived place suffix receiving one anonymous control
            token, or `None` for the empty marking.
        identifier
            Owner-local marking identifier used by the test.

        Returns
        -------
        CpnMarking
            Complete immutable marking containing every compiled place.
        """
        definition: CpnDefinition = plan.compiled_cpn_definition.definition
        token_place: CpnPlaceDefinition | None = (
            None
            if token_place_suffix is None
            else next(
                item
                for item in definition.places
                if item.name.value.endswith(token_place_suffix)
            )
        )
        return CpnMarking(
            identifier=CpnMarkingIdentifier(value=identifier),
            definition_name=definition.name,
            places=tuple(
                CpnPlaceMarking(
                    place_name=item.name,
                    tokens=(
                        (
                            CpnToken(
                                color_name=item.allowed_color_names[0],
                                value=CpnValue(
                                    kind=CpnValueKind.NONE,
                                    value=None,
                                ),
                            ),
                        )
                        if token_place is not None
                        and item.name == token_place.name
                        else ()
                    ),
                )
                for item in definition.places
            ),
        )

    def admitted_plan(
        self,
        *,
        closure: WorkflowExecutionPlanClosure,
    ) -> WorkflowPurePlan:
        """Admit one compiler closure with its independent terminal oracle.

        Parameters
        ----------
        closure
            Exact compiler closure whose declared root plan is under test.

        Returns
        -------
        WorkflowPurePlan
            Pure-only root plan admitted with the authored result place.
        """
        plan: WorkflowExecutionPlan = self.root_plan(closure=closure)
        return WorkflowPurePlan(
            execution_plan_closure=closure,
            terminal_place_names=(self.terminal_place(plan=plan),),
        )

    def output_payload(self) -> WorkflowInlinePayload:
        """Return one exact nonempty JSON output payload.

        Returns
        -------
        WorkflowInlinePayload
            Canonical two-byte JSON payload with independently computed digest.
        """
        del self
        payload: bytes = b"{}"
        return WorkflowInlinePayload(
            role="result",
            owner_identity=WorkflowPayloadOwnerIdentity(value="fixture-owner"),
            payload_type_identity=WorkflowPayloadTypeIdentity(
                value="fixture-output-type"
            ),
            schema_identity=WorkflowPayloadSchemaIdentity(
                value="fixture-output-schema"
            ),
            codec_identity=WorkflowPayloadCodecIdentity(
                value="fixture-json-codec"
            ),
            representation_identity=WorkflowPayloadRepresentationIdentity(
                value="fixture-json-representation"
            ),
            media_type="application/json",
            payload=payload,
            byte_length=len(payload),
            payload_sha256=hashlib.sha256(payload).hexdigest(),
        )

    def output_contract(
        self,
        *,
        output: WorkflowInlinePayload,
    ) -> WorkflowPayloadContract:
        """Return the exact SDK contract admitting one fixture output.

        Parameters
        ----------
        output
            Exact inline output represented by the contract.

        Returns
        -------
        WorkflowPayloadContract
            Descriptor contract matching every inline output field.
        """
        del self
        return WorkflowPayloadContract(
            role=output.role,
            owner_identity=output.owner_identity,
            payload_type_identity=output.payload_type_identity,
            schema_identity=output.schema_identity,
            codec_identity=output.codec_identity,
            representation_identity=output.representation_identity,
            media_type=output.media_type,
            maximum_byte_length=output.byte_length,
        )

    def payload_output_workflow(
        self,
        *,
        output: WorkflowInlinePayload,
    ) -> Workflow:
        """Return a root and nested Task with one exact payload result.

        Parameters
        ----------
        output
            Exact inline output defining both Task result contracts.

        Returns
        -------
        Workflow
            Immutable authored source whose root and child result ports share
            one exact payload contract.
        """
        task_contract: WorkflowTaskPayloadContract = (
            WorkflowTaskPayloadContract(
                owner_identity=output.owner_identity,
                payload_type_identity=output.payload_type_identity,
                schema_identity=output.schema_identity,
                codec_identity=output.codec_identity,
                representation_identity=output.representation_identity,
                media_type=output.media_type,
                maximum_owner_byte_length=output.byte_length,
                contract_version="0.2.0a1",
            )
        )
        result_contract: TaskPayloadResultContract = TaskPayloadResultContract(
            payload_contract=task_contract
        )
        source: Workflow = self.source_fixture.workflow_with_task()
        child: Task = next(iter(source.tasks.values()))
        child_boundary: TaskMethodBoundary = child.method_boundaries[0]
        payload_child: Task = replace(
            child,
            method_boundaries=(
                replace(
                    child_boundary,
                    result=TaskResultPort(
                        contract=result_contract,
                        port_name=child_boundary.result.port_name,
                    ),
                ),
            ),
        )
        root_boundary: TaskMethodBoundary = source.method_boundaries[0]
        return replace(
            source,
            method_boundaries=(
                replace(
                    root_boundary,
                    result=TaskResultPort(
                        contract=result_contract,
                        port_name=root_boundary.result.port_name,
                    ),
                ),
            ),
            tasks={"operation": payload_child},
        )

    def output_reference(
        self,
        *,
        output: WorkflowInlinePayload,
    ) -> WorkflowDomainPayloadReference:
        """Return the exact retained domain reference for one output.

        Parameters
        ----------
        output
            Inline output whose contract fields and content digest are retained.

        Returns
        -------
        WorkflowDomainPayloadReference
            Reference matching schema, media type, digest, and byte size.
        """
        del self
        return WorkflowDomainPayloadReference(
            payload_identity="fixture-output-payload",
            schema_identity=output.schema_identity,
            media_type=output.media_type,
            sha256=output.payload_sha256,
            byte_size=output.byte_length,
            artifact_identity="fixture-output-artifact",
        )

    def runtimes(
        self,
        *,
        plan: WorkflowExecutionPlan,
        outcome: str = "succeeded",
        fail_input: bool = False,
        fail_admission: bool = False,
        outputs: tuple[WorkflowInlinePayload, ...] = (),
        payload_references: tuple[WorkflowDomainPayloadReference, ...] = (),
    ) -> tuple[PureExecutionFixtureRuntime, ...]:
        """Return exact adapters for every compiler-emitted binding.

        Parameters
        ----------
        plan
            Exact compiler root plan under test.
        outcome
            Synthetic owner outcome, optionally with a damaged success digest.
        fail_input
            Whether each adapter raises during input materialization.
        fail_admission
            Whether each adapter raises during output admission.
        outputs
            Exact successful outputs returned by every fixture Firer.
        payload_references
            Exact references retained for `outputs` by every fixture adapter.

        Returns
        -------
        tuple[PureExecutionFixtureRuntime, ...]
            One adapter for every compiler-emitted pure binding.
        """
        return tuple(
            PureExecutionFixtureRuntime(
                binding=item,
                outcome=outcome,
                fail_input=fail_input,
                fail_admission=fail_admission,
                outputs=outputs,
                payload_references=payload_references,
            )
            for item in plan.task_implementation_bindings
        )

    def routing_workflow(self) -> Workflow:
        """Return a source with one internal route before its pure method.

        Returns
        -------
        Workflow
            Immutable synthetic source compiled through the public compiler.

        Notes
        -----
        The route consumes the request token and produces an intermediate token.
        The compiler-bound method then consumes that intermediate token and
        produces the result token. This is an independent source-level oracle
        for one routing revision followed by one Task revision.
        """
        control: CpnColorName = CpnColorName(value="control")
        ready: CpnPlaceName = CpnPlaceName(value="ready")
        request: CpnPlaceName = CpnPlaceName(value="request")
        intermediate: CpnPlaceName = CpnPlaceName(value="intermediate")
        result: CpnPlaceName = CpnPlaceName(value="result")
        route: CpnTransitionName = CpnTransitionName(value="route")
        run: CpnTransitionName = CpnTransitionName(value="run")
        variable: CpnBindingVariableName = CpnBindingVariableName(
            value="control"
        )
        value: CpnValueExpression = CpnValueExpression(
            kind=CpnValueExpressionKind.VARIABLE,
            variable_name=variable,
        )
        definition: CpnDefinition = CpnDefinition(
            name=CpnDefinitionName(value="routing-workflow"),
            colors=(
                CpnColorDefinition(
                    name=control,
                    allowed_value_kinds=(CpnValueKind.NONE,),
                ),
            ),
            places=tuple(
                CpnPlaceDefinition(
                    name=name,
                    allowed_color_names=(control,),
                )
                for name in (ready, request, intermediate, result)
            ),
            transitions=tuple(
                CpnTransitionDefinition(
                    name=name,
                    input_variable_names=(variable,),
                    external_output_variable_names=(),
                    guard=CpnGuardExpression(operator=CpnGuardOperator.TRUE),
                )
                for name in (route, run)
            ),
            arcs=(
                CpnArcDefinition(
                    name=CpnArcName(value="consume-request"),
                    place_name=request,
                    transition_name=route,
                    input_inscription=CpnInputInscription(
                        mode=CpnInputMode.CONSUME,
                        patterns=(
                            CpnTokenPattern(
                                variable_name=variable,
                                allowed_color_names=(control,),
                            ),
                        ),
                    ),
                ),
                CpnArcDefinition(
                    name=CpnArcName(value="produce-intermediate"),
                    place_name=intermediate,
                    transition_name=route,
                    output_inscription=CpnOutputInscription(
                        templates=(
                            CpnTokenTemplate(
                                color_name=control,
                                value_expression=value,
                            ),
                        )
                    ),
                ),
                CpnArcDefinition(
                    name=CpnArcName(value="consume-intermediate"),
                    place_name=intermediate,
                    transition_name=run,
                    input_inscription=CpnInputInscription(
                        mode=CpnInputMode.CONSUME,
                        patterns=(
                            CpnTokenPattern(
                                variable_name=variable,
                                allowed_color_names=(control,),
                            ),
                        ),
                    ),
                ),
                CpnArcDefinition(
                    name=CpnArcName(value="produce-result"),
                    place_name=result,
                    transition_name=run,
                    output_inscription=CpnOutputInscription(
                        templates=(
                            CpnTokenTemplate(
                                color_name=control,
                                value_expression=value,
                            ),
                        )
                    ),
                ),
            ),
            transition_priority=(route, run),
        )
        ports: tuple[CpnFragmentPort, ...] = self.source_fixture._ports()
        return Workflow(
            **self.source_fixture._metadata(task_id="routing-workflow"),
            fragment=CpnFragment(
                definition=definition,
                entry_ports=(ports[1],),
                exit_ports=(ports[0], ports[2]),
                contract_version="0.2.0a1",
            ),
            constructor_boundary=self.source_fixture._constructor(),
            method_boundaries=(self.source_fixture._method_boundary(),),
            tasks={},
        )

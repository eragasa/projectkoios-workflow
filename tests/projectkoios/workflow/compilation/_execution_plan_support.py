"""Compiler-backed immutable construction support for EEA-2 tests.

The support is jointly owned by the WorkflowExecutionPlan,
WorkflowEffectfulPlan, WorkflowEffectfulScheduler, and
WorkflowSequentialSchedulingKernel test modules. It uses only synthetic
compiler sources, creates values per call, retains no mutable state, and does
not prove owner integration, effect execution, or EEA-3 engine behavior.
"""

from __future__ import annotations

from dataclasses import dataclass

from projectkoios.petrinet.cpn.definitions import (
    CpnDefinition,
    CpnPlaceDefinition,
)
from projectkoios.petrinet.cpn.marking.identifier import CpnMarkingIdentifier
from projectkoios.petrinet.cpn.markings import CpnMarking, CpnPlaceMarking
from projectkoios.petrinet.cpn.place.name import CpnPlaceName
from projectkoios.petrinet.cpn.values import CpnToken, CpnValue, CpnValueKind
from projectkoios.workflow.compilation.compiler_descriptor import (
    WorkflowCompilerDescriptor,
)
from projectkoios.workflow.compilation.cpn_execution_profile import (
    WorkflowCpnExecutionProfile,
)
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.compilation.implementation_selections import (
    WorkflowEffectfulTaskMethodImplementationSelection,
    WorkflowPureTaskImplementationSelection,
)
from projectkoios.workflow.compilation.workflow_compiler import WorkflowCompiler
from projectkoios.workflow.execution.effectful import WorkflowEffectfulPlan
from projectkoios.workflow.sdk.task.boundary.records import TaskMethodRouteKind
from projectkoios.workflow.sdk.task.source import Task, Workflow

from tests.projectkoios.workflow.compilation import _source_fixture


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowExecutionPlanFixture:
    """Construct compiler plans and immutable markings for EEA-2 tests.

    Parameters
    ----------
    execution_profile
        Exact installed execution profile shared by all compiled fixture plans.
    compiler_descriptor
        Exact synthetic compiler provenance shared by fixture plans.

    Notes
    -----
    The four plan and scheduling test owners named by the module documentation
    share this process-lifetime frozen object. Every method returns fresh
    immutable synthetic values. It is not an independent semantic oracle.
    """

    execution_profile: WorkflowCpnExecutionProfile
    compiler_descriptor: WorkflowCompilerDescriptor

    def root_plan(
        self,
        *,
        closure: WorkflowExecutionPlanClosure,
    ) -> WorkflowExecutionPlan:
        """Return the exact compiler-emitted root plan.

        Parameters
        ----------
        closure
            Exact compiler closure under test.

        Returns
        -------
        WorkflowExecutionPlan
            Closure member named by the declared root identity.

        Notes
        -----
        Plan and scheduling test owners use this borrowed immutable member. Its
        lifetime is the supplied closure and it is not a provenance oracle.
        """
        return next(
            item
            for item in closure.plans
            if item.identity == closure.root_execution_plan_identity
        )

    def effectful_closure(self) -> WorkflowExecutionPlanClosure:
        """Compile one effectful-only root Workflow.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Exact public compiler result with one effectful binding.

        Notes
        -----
        Plan and scheduling test owners use the fresh synthetic closure. It
        performs no owner invocation and proves no EEA-3 behavior.
        """
        source: Workflow = _source_fixture.effectful_workflow()
        selection: WorkflowEffectfulTaskMethodImplementationSelection = (
            _source_fixture.effectful_implementation_selection(task=source)
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(),
            effectful_implementation_selections=(selection,),
            cpn_execution_profile=self.execution_profile,
            compiler_descriptor=self.compiler_descriptor,
        )

    def routing_closure(
        self,
        *,
        route_requires_external_output: bool = False,
    ) -> WorkflowExecutionPlanClosure:
        """Compile one internal route before an effectful Task method.

        Parameters
        ----------
        route_requires_external_output
            Whether the internal route declares an owner-supplied output.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Exact public compiler result with routing and effectful transitions.

        Notes
        -----
        The scheduler owner uses this fresh synthetic closure. It supplies
        classification setup only and does not prove routing advancement.
        """
        source: Workflow = _source_fixture.effectful_routing_workflow(
            route_requires_external_output=route_requires_external_output
        )
        selection: WorkflowEffectfulTaskMethodImplementationSelection = (
            _source_fixture.effectful_implementation_selection(task=source)
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(),
            effectful_implementation_selections=(selection,),
            cpn_execution_profile=self.execution_profile,
            compiler_descriptor=self.compiler_descriptor,
        )

    def mixed_closure(self) -> WorkflowExecutionPlanClosure:
        """Compile a root plan containing pure and effectful bindings.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Exact public compiler result rejected by effectful admission.

        Notes
        -----
        The plan owner uses this fresh mixed-route negative partition. Neither
        retained implementation is invoked.
        """
        child: Task = _source_fixture.pure_task(
            route_kind=TaskMethodRouteKind.EFFECTFUL
        )
        source: Workflow = _source_fixture.workflow_with_task(task=child)
        pure_selection: WorkflowPureTaskImplementationSelection = (
            _source_fixture.implementation_selection(task=source)
        )
        effectful_selection: WorkflowEffectfulTaskMethodImplementationSelection
        effectful_selection = (
            _source_fixture.effectful_implementation_selection(task=child)
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(pure_selection,),
            effectful_implementation_selections=(effectful_selection,),
            cpn_execution_profile=self.execution_profile,
            compiler_descriptor=self.compiler_descriptor,
        )

    def child_closure(self) -> WorkflowExecutionPlanClosure:
        """Compile an effectful root plan containing one child-plan binding.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Exact public compiler result rejected by effectful admission.

        Notes
        -----
        The plan owner uses this fresh hierarchical negative partition. It
        creates and executes no child run.
        """
        source: Workflow = _source_fixture.effectful_child_workflow_root()
        child: Task = next(iter(source.tasks.values()))
        pure_selection: WorkflowPureTaskImplementationSelection = (
            _source_fixture.implementation_selection(task=child)
        )
        effectful_selection: WorkflowEffectfulTaskMethodImplementationSelection
        effectful_selection = (
            _source_fixture.effectful_implementation_selection(task=source)
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=(pure_selection,),
            effectful_implementation_selections=(effectful_selection,),
            cpn_execution_profile=self.execution_profile,
            compiler_descriptor=self.compiler_descriptor,
        )

    def pure_closure(
        self,
        *,
        execution_profile: WorkflowCpnExecutionProfile | None = None,
    ) -> WorkflowExecutionPlanClosure:
        """Compile a pure-only root plan.

        Parameters
        ----------
        execution_profile
            Exact profile to retain, or ``None`` for the installed profile.

        Returns
        -------
        WorkflowExecutionPlanClosure
            Exact public compiler result lacking effectful bindings.

        Notes
        -----
        The plan owner uses this fresh pure negative partition. It does not
        invoke the pure executor.
        """
        source: Workflow = _source_fixture.workflow_with_task()
        selected_profile: WorkflowCpnExecutionProfile = (
            self.execution_profile
            if execution_profile is None
            else execution_profile
        )
        selections: tuple[WorkflowPureTaskImplementationSelection, ...] = tuple(
            sorted(
                (
                    _source_fixture.implementation_selection(task=source),
                    *(
                        _source_fixture.implementation_selection(task=item)
                        for item in source.tasks.values()
                    ),
                ),
                key=lambda item: (
                    item.task_identity.value,
                    item.method_boundary_identity.value,
                ),
            )
        )
        return WorkflowCompiler.compile(
            workflow=source,
            pure_implementation_selections=selections,
            effectful_implementation_selections=(),
            cpn_execution_profile=selected_profile,
            compiler_descriptor=self.compiler_descriptor,
        )

    def terminal_place(
        self,
        *,
        plan: WorkflowExecutionPlan,
    ) -> CpnPlaceName:
        """Return the authored root result place.

        Parameters
        ----------
        plan
            Exact root plan under test.

        Returns
        -------
        CpnPlaceName
            Unique compiled place ending in the authored result suffix.

        Notes
        -----
        Plan and scheduling test owners use this synthetic lookup. It is fixture
        setup rather than independent terminal-delivery evidence.
        """
        return next(
            item.name
            for item in plan.compiled_cpn_definition.definition.places
            if item.name.value.endswith("/result")
        )

    def admitted_plan(
        self,
        *,
        closure: WorkflowExecutionPlanClosure,
    ) -> WorkflowEffectfulPlan:
        """Admit one closure with its exact authored terminal place.

        Parameters
        ----------
        closure
            Exact effectful-only compiler closure.

        Returns
        -------
        WorkflowEffectfulPlan
            Immutable EEA-2 admitted plan.

        Notes
        -----
        The scheduler owner uses the fresh admitted view. Construction performs
        no marking observation, persistence, or owner operation.
        """
        plan: WorkflowExecutionPlan = self.root_plan(closure=closure)
        return WorkflowEffectfulPlan(
            execution_plan_closure=closure,
            terminal_place_names=(self.terminal_place(plan=plan),),
        )

    def marking(
        self,
        *,
        plan: WorkflowExecutionPlan,
        token_place_suffix: str | None,
        identifier: str = "effectful-scheduling-fixture",
    ) -> CpnMarking:
        """Construct one complete marking with at most one control token.

        Parameters
        ----------
        plan
            Exact compiler plan whose CPN owns the marking.
        token_place_suffix
            Unique compiled-place suffix receiving a token, or ``None``.
        identifier
            Exact owner-local marking identifier.

        Returns
        -------
        CpnMarking
            Complete immutable marking for every compiled place.

        Notes
        -----
        The scheduler owner uses each fresh synthetic marking. No runtime state,
        payload body, or external resource is retained.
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


# Immutable compiler provenance is safe to share without pytest lifecycle.
WORKFLOW_EXECUTION_PLAN_FIXTURE: WorkflowExecutionPlanFixture = (
    WorkflowExecutionPlanFixture(
        execution_profile=_source_fixture.profile(),
        compiler_descriptor=_source_fixture.compiler_descriptor(),
    )
)

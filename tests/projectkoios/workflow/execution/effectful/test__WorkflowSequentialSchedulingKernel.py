"""Software verification owned by shared scheduling failure ordering.

The test exercises the private EEA-2 kernel through compiler-backed immutable
plans and markings. It verifies only that failed enablement fences selection;
it does not fire a transition, invoke an owner, persist history, run an engine,
release, deploy, or establish external-owner acceptance.
"""

from __future__ import annotations

import pytest
from projectkoios.petrinet.cpn.enablement.result.record import (
    CpnEnablementResult,
)
from projectkoios.petrinet.cpn.markings import CpnMarking
from projectkoios.workflow.compilation.execution_plan import (
    WorkflowExecutionPlan,
    WorkflowExecutionPlanClosure,
)
from projectkoios.workflow.execution._scheduling import (
    WorkflowSequentialSchedulingKernel,
)
from projectkoios.workflow.execution.effectful import WorkflowEffectfulPlan

from tests.projectkoios.workflow.compilation._execution_plan_support import (
    WORKFLOW_EXECUTION_PLAN_FIXTURE,
)


class TestWorkflowSequentialSchedulingKernel:
    """Own failed-enablement ordering at the shared scheduling boundary.

    Notes
    -----
    The owner uses the kernel's exact typed methods with compiler-backed values.
    A passing test establishes the fail-closed software branch only; it does not
    establish public engine, owner, persistence, or effect behavior.
    """

    def test__select__rejects_failed_enablement_before_selection(
        self,
    ) -> None:
        """Reject selection from enablement for a foreign marking.

        Notes
        -----
        The plan and marking come from different public compiler results. The
        literal enablement failure and selection exception are independent
        acceptance oracles; no selector replacement or mock is used.
        """
        admitted_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.effectful_closure()
        )
        admitted: WorkflowEffectfulPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.admitted_plan(
                closure=admitted_closure
            )
        )
        foreign_closure: WorkflowExecutionPlanClosure = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.routing_closure()
        )
        foreign_root: WorkflowExecutionPlan = (
            WORKFLOW_EXECUTION_PLAN_FIXTURE.root_plan(closure=foreign_closure)
        )
        foreign_marking: CpnMarking = WORKFLOW_EXECUTION_PLAN_FIXTURE.marking(
            plan=foreign_root,
            token_place_suffix="/request",
        )
        kernel: WorkflowSequentialSchedulingKernel = (
            WorkflowSequentialSchedulingKernel()
        )
        enablement: CpnEnablementResult = kernel.enable(
            definition=admitted.definition,
            marking=foreign_marking,
        )

        assert not enablement.is_success
        assert enablement.failure is not None
        assert enablement.failure.code.value == "invalid_marking"
        with pytest.raises(
            ValueError,
            match="selection requires successful enablement",
        ):
            kernel.select(
                definition=admitted.definition,
                enablement=enablement,
            )

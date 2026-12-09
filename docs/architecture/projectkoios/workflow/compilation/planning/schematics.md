# `projectkoios.workflow.compilation.planning` schematic

## Responsibility

```mermaid
flowchart TD
    W[Root SDK Workflow]
    T[Ordinary nested Tasks]
    F[CpnFragments and boundaries]
    X[Connections and exports]
    S[Pure implementation selections]
    PC[WorkflowTaskPlanCompiler]
    P[Flat parent WorkflowExecutionPlan]
    CW[Opaque child Workflow boundaries]
    CP[Separate child WorkflowExecutionPlans]
    C[WorkflowExecutionPlanClosure]

    W --> PC
    T --> PC
    F --> PC
    X --> PC
    S --> PC
    CW --> PC
    PC --> P
    PC --> CP
    P --> C
    CP --> C
```

The parent plan retains exact source identities, occurrence paths, composition
evidence, and references to separately compiled child plans. It contains no
child marking, child history, live provider object, or deployment binding.

# `projectkoios.workflow.compilation.execution_plan` schematic

## Responsibility

```mermaid
flowchart TD
    W[Root SDK Workflow]
    G[Reachable ordinary Task methods]
    K{TaskMethodRouteKind}
    PS[Exact pure Firer selections]
    ES[Exact effectful method selections]
    PB[Pure method plan bindings]
    EB[Effectful method plan bindings]
    F[CpnFragments, connections, and exports]
    PC[WorkflowCompiler]
    P[Flat parent WorkflowExecutionPlan]
    CW[Opaque child Workflow boundaries]
    CP[Separate child WorkflowExecutionPlans]
    C[WorkflowExecutionPlanClosure]

    W --> G
    G --> K
    K -->|PURE| PS
    K -->|EFFECTFUL| ES
    PS --> PB
    ES --> EB
    PB --> PC
    EB --> PC
    F --> PC
    W --> PC
    CW --> PC
    PC --> P
    PC --> CP
    P --> C
    CP --> C
```

The compiler is exhaustive over the enum and exact over selection coverage. It
produces declarations only: no pure firer or effectful host operation executes
during compilation.

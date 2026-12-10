# `projectkoios.workflow.compilation` schematic

## Responsibility

```mermaid
flowchart TD
    W[Root SDK Workflow]
    T[Task fragments, boundaries, connections, exports]
    K{TaskMethodRouteKind}
    PS[Pure Firer selections]
    ES[Effectful method selections]
    CP[WorkflowCompiler]
    PB[Pure method bindings]
    EB[Effectful method bindings]
    PP[Parent WorkflowExecutionPlan: flat CPN]
    CW[Child Workflow boundaries]
    CC[Separately compiled child plans]
    CL[WorkflowExecutionPlanClosure]

    W --> CP
    T --> K
    K -->|PURE| PS
    K -->|EFFECTFUL| ES
    PS --> CP
    ES --> CP
    T --> CP
    CW --> CP
    CP --> PB
    CP --> EB
    PB --> PP
    EB --> PP
    CP --> CC
    PP --> CL
    CC --> CL
```

Compilation consumes explicit immutable selections and performs no owner code, effect execution, persistence, provider discovery, or child-Workflow graph inlining.

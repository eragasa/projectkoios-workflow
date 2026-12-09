# `projectkoios.workflow.compilation` schematic

## Responsibility

```mermaid
flowchart TD
    W[Root SDK Workflow]
    T[Task fragments, boundaries, connections, exports]
    S[Pure firer and manifest selections]
    CP[WorkflowTaskPlanCompiler]
    PP[Parent WorkflowExecutionPlan: flat CPN]
    CW[Child Workflow boundaries]
    CC[Separately compiled child plans]
    CL[WorkflowExecutionPlanClosure]
    PD[Deployment and environment descriptors]
    LK[Binding linker]
    EB[WorkflowExecutionBindingsClosure]
    RT[Runtime]

    W --> CP
    T --> CP
    S --> CP
    CW --> CP
    CP --> PP
    CP --> CC
    PP --> CL
    CC --> CL
    CL --> LK
    PD --> LK
    LK --> EB
    EB --> RT
```

Compilation consumes immutable authored values directly. Runtime receives exact
plan and deployment artifacts and performs no identity-only inference, provider
discovery, or child-Workflow graph inlining.

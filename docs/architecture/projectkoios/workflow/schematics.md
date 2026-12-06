# `projectkoios.workflow` schematics

> **Status: provisional architecture iteration 2.** The composition model is a
> target informed by owner evidence; implemented SDK alpha types remain narrower.

## Responsibility

These schematics separate Mothership Task authority, Workflow execution-role projection, compilation, deployment linking, and the three execution routes.

```mermaid
flowchart TD
    MT[Mothership immutable Task definitions]
    OT[Owner execution specializations]
    OW[Owner Workflow execution definition]
    TI[Ordered execution-role projections<br/>with exact Task references]
    SD[Immutable Workflow source projections]
    CP[Compiler and fragment composer]
    PP[Parent WorkflowExecutionPlan<br/>flat canonical CPN]
    LK[Deployment binding linker]
    DB[Exact execution bindings]
    RT[Workflow single-writer runtime]
    SN[projectkoios.petrinet.snakes<br/>restricted execution engine]
    DR[Iterative development route]
    PA[Pure atomic execution route<br/>SDK Firer]
    EF[Effectful atomic execution route<br/>lifecycle handler]
    CW[Workflow-backed execution route<br/>child Workflow run service]
    CR[Distinct child Workflow run]
    CC[Separately compiled child plan<br/>flat canonical CPN]
    CM[Atomic parent firing after<br/>admitted terminal delivery]

    MT --> TI
    OT --> TI
    OW --> TI
    TI --> SD
    SD --> CP
    CP --> PP
    PP --> LK
    LK --> DB
    DB --> RT
    RT --> SN
    SN --> RT
    RT --> DR
    RT --> PA
    RT --> EF
    RT --> CW
    CW --> CR
    CC --> CR
    PA --> CM
    EF --> CM
    CR --> CM
```

A parent composition sees Workflow execution-role projections that retain exact Mothership Task references where applicable. Mothership Task definitions remain immutable and non-executable; Workflow creates repeated run-scoped occurrences and never redefines Task objective, inputs, outputs, acceptance, or non-goals. `projectkoios.petrinet.cpn` supplies the canonical model, and `projectkoios.petrinet.snakes` executes only ephemeral nets reconstructed from canonical Workflow state. The workflow-backed route does not merge child topology or history into the parent. It retains a distinct child run and admits only an explicitly correlated terminal delivery before the parent's CPN firing.

Owner-specific implementations remain outside retained generic state. For
example, QE and VASP may specialize one Simulations Task role with different
resources and handlers while the parent SCF Workflow remains calculator-neutral.
The iterative development route applies the same occurrence and effect boundaries to architecture, exploratory implementation, technical review, production slices, and refactoring. Registry discovery precedes compilation and linking; runtime receives exact artifacts and performs no provider discovery.

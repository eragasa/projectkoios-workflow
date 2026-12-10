# `projectkoios.workflow.sdk.worker` schematic

## Responsibility

```mermaid
flowchart TD
    WP[WorkflowWorkerPlugin]
    MP[WorkflowPluginManifestProvider]
    PF[Pure Firer implementations]
    PH[Optional isolated pure worker host]
    PR[Exact pure firing requests]
    PO[Bounded pure results and evidence]
    EI[Effectful Task method intents]
    EH[Owner-controlled effect host]
    EO[Correlated immutable outcomes]
    EA[Workflow effectful outcome admission]

    WP --> MP
    WP --> PF
    MP --> PH
    PF --> PH
    PR --> PH
    PH --> PO

    EI -. outside SDK worker contract .-> EH
    EH --> EO
    EO --> EA
```

The SDK worker plugin remains a pure-integration compatibility surface. It does
not gain an `ExternalLifecycleProvider`, mutable marking access, effect
dispatch, persistence, scheduling, or authority merely because effectful method
records exist.

# `WorkflowWorkerPlugin` schematic

## Responsibility

```mermaid
flowchart TD
    EP[Configured entry point]
    WP[WorkflowWorkerPlugin]
    MP[Manifest provider]
    PF[Exact pure Firer inventory]
    HV[Pure host validation]
    PC[Optional active pure worker capability]
    EI[EffectfulTaskMethodIntent]
    EH[Owner-controlled effect host]

    EP --> WP
    WP --> MP
    WP --> PF
    MP --> HV
    PF --> HV
    HV --> PC
    EI -. not routed through this plugin .-> EH
```

The pure manifest and firers form one exact closed set. Effectful execution is
not inferred from plugin installation and remains outside this compatibility
surface.

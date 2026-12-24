# `TaskMethodPreparationResult` schematics

## Responsibility

```mermaid
flowchart TD
    INTENT[Exact SDK intent]
    OWNER[Owner prepare adapter]
    RETAINED[RetainedIntent]
    DISP[Closed preparation disposition]
    RESULT[TaskMethodPreparationResult]
    ENGINE[WorkflowEffectfulEngine]

    INTENT --> OWNER
    OWNER --> RETAINED
    OWNER --> DISP
    RETAINED --> RESULT
    DISP --> RESULT
    RESULT --> ENGINE
```

The result is owner evidence about durable registration state. It does not name
credentials, capabilities, payload bodies, provider resources, or application
grants. The engine still requires direct generic linkage and fresh application
authorization before any public start call.

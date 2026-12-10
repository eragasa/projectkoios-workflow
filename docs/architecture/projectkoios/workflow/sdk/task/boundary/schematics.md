# `projectkoios.workflow.sdk.task.boundary` schematics

## Responsibility

Boundaries declare how a Task API is represented by CPN fragment ports. Bindings, invocations, references, and connections remain separate concepts and are not stored inside boundary declarations.

```mermaid
flowchart LR
    CB[TaskConstructorBoundary]
    CA[Ordered argument ports]
    CI[Initial control port]
    CE[Declared admission-error ports]

    MB[TaskMethodBoundary]
    MR[Request port]
    MA[Ordered argument ports]
    MS[Success port]
    ME[Declared error ports]

    CB --> CA
    CB --> CI
    CB --> CE

    MB --> MR
    MB --> MA
    MB --> MS
    MB --> ME
```

The diagram is a declaration model. It does not describe runtime sequencing or imply one shared lifecycle for pure and effectful routes.

# `projectkoios.workflow.sdk.cpn.CpnFragment` schematic

## Responsibility

Show the immutable Task-local CPN fragment boundary and its relation to Task boundaries and child composition.

```text
Task
  ├── CpnFragment
  │     ├── colors
  │     ├── places
  │     ├── transitions
  │     ├── arcs
  │     ├── entry ports
  │     └── exit ports
  ├── TaskConstructorBoundary
  ├── TaskMethodBoundary[]
  └── tasks: Mapping[str, Task]
```

`CpnFragment` is immutable authoring state. Compilation produces the canonical runtime CPN definition; the fragment itself is never an executable engine or retained mutable marking.

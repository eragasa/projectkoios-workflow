# Architecture documentation implementation

## Responsibility

Architecture documents map the current source tree, invariants, exclusions,
maturity, and software-verification evidence. A repository test verifies that
every architecture directory contains `index.md`, `schematics.md`, and
`implementation.md`, that each document states responsibility, and that each
schematic is substantive.

```mermaid
flowchart TD
    CODE[Architecture-relevant code]
    DOCS[Package, module, and class architecture]
    TESTS[Mapped software-verification evidence]
    REVIEW[Independent technical review]
    GATE{Human decision or later effect gate required?}

    CODE --> DOCS
    DOCS --> TESTS
    TESTS --> REVIEW
    REVIEW --> GATE
    GATE -->|yes| HOLD[Remain implemented but unadopted]
    GATE -->|no separate gate| TREE[Current reviewed tree]
```

## Current evidence

- canonical CPN architecture is under `projectkoios/petrinet/cpn/`;
- Workflow compilation and SDK architecture is under
  `projectkoios/workflow/`;
- pure execution and effectful execution through EEA-4 admission are under
  `projectkoios/workflow/execution/`;
- `tests/test__ArchitectureDocumentation.py` checks repository-wide document
  structure; and
- `tests/projectkoios/workflow/architecture/` checks targeted dependency and
  boundary invariants.

Architecture documents do not authorize implementation adoption, repository
push, owner invocation, release, deployment, or publication. Those remain
separate operator-controlled actions.

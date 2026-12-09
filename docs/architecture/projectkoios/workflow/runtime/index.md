# `projectkoios.workflow.runtime` architecture

> **Status:** provisional library architecture. Existing experimental persistence
> and coordination code is bounded evidence, not a required Workflow-owned
> service deployment.

## Responsibility

Runtime owns deterministic in-memory transition rules over immutable Workflow
records: selected CPN bindings, Task method occurrences, attempts, pure results,
effectful intents and outcomes, child Workflow correlations, and admitted
successor evidence. It does not inherently own a database, scheduler, worker,
dispatch service, authority issuer, or effect executor.

Every ordinary Task method is classified by `TaskMethodRouteKind`:

- `PURE` may invoke an admitted pure `Firer` under the existing pure contract;
- `EFFECTFUL` constructs or admits immutable intent/outcome records but delegates
  execution to an owner-controlled host; and
- a child `Workflow` remains a separate plan and run boundary.

Runtime identifiers are fields owned by occurrence and attempt records. Content
identities are derived by the records whose complete semantic content they
cover. Runtime does not add generic identity wrappers solely to distinguish
same-shaped strings.

Replay consumes retained immutable records. It never repeats a completed effect,
never converts an ambiguous outcome into permission to redispatch, and never
repairs missing evidence by consulting current owner defaults. A storage host
may persist and reload these records, but persistence is an adapter concern
rather than a prerequisite for the reusable state machine.

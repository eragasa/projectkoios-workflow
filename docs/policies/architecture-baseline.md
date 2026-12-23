# Architecture Baseline

## Purpose

This document records the architecture observed in the current Git tree. It is
not a decision ledger, refactor plan, release claim, or authorization to invoke
an operation owner.

## Observed modules

| area | modules/files | current responsibility |
|---|---|---|
| Mothership Task boundary | pinned `projectkoios.tasks` dependency | Owns generic Task semantics and core typed-record serialization. |
| Workflow SDK | `python/src/projectkoios/workflow/sdk/` | Owns immutable Workflow declarations, Task boundaries, payload contracts, lifecycle records, and public identities. |
| Canonical CPN | `python/src/projectkoios/petrinet/cpn/` | Owns backend-independent CPN definitions, markings, bindings, selection, firing, and canonical binding state. |
| Compilation | `src/python/projectkoios/workflow/compilation/` | Compiles accepted Task and Workflow source into closed plans and exact pure/effectful implementation bindings. |
| Shared scheduling kernel | `src/python/projectkoios/workflow/execution/_scheduling.py` | Sole Workflow importer of canonical CPN enablement and selection services; observes one marking without firing. |
| Pure execution | `src/python/projectkoios/workflow/execution/pure/` | Owns pure-only plan, scheduling classification, execution, records, and replay over canonical CPN state. |
| Effectful execution | `src/python/projectkoios/workflow/execution/effectful/` | Owns deterministic keys, append-only generic history, exact effectful-only plan admission, one-observation scheduling classification, and nominal ports. It does not run an engine or invoke effects. |
| Optional SNAKES adapter | `src/python/projectkoios/petrinet/snakes/` | Experimental exact-revision adapter; production adoption remains separately gated. |
| Service persistence and runtime compatibility | `src/python/projectkoios/workflow/persistence/`, `src/python/projectkoios/workflow/runtime/` | Retains existing pure and child-run compatibility surfaces; it is not the generic effectful-history repository or an operation-owner journal. |
| Tests | `tests/`, `python/tests/` | Own software-verification, architecture-boundary, packaging, serialization, and regression evidence. |

## Observed dependency edges

| source | target | status |
|---|---|---|
| Workflow SDK | Mothership Task and serialization | required pinned dependency |
| Workflow compilation | Workflow SDK and canonical CPN | intended |
| Shared scheduling kernel | canonical CPN enabler and selector | sole intended observation authority |
| Pure execution | compiled plans, shared scheduling kernel, and canonical CPN | intended pure-only boundary |
| Effectful plan/scheduler | compiled effectful-only plans and shared scheduling kernel | intended EEA-2 boundary |
| Effectful keys/history | Workflow SDK identities/outcomes and canonical CPN state | intended validation boundary |
| Effectful ports | compiled plan bindings, generic history, and SDK lifecycle records | intended nominal boundary |
| Effectful execution | concrete persistence, run engine, worker fleet, owner payload store, CPN advancement, or owner effect | prohibited through EEA-2 and tested absent |
| Canonical CPN | Workflow runtime, application adapters, or external effects | prohibited and tested absent |
| Optional SNAKES adapter | canonical CPN and exact optional SNAKES runtime | experimental, fail closed |

## Current effectful execution boundary

The CPN marking remains the sole scheduling truth. `WorkflowCompiler` remains
the sole producer of plans and implementation bindings. EEA-2 admits only an
exact effectful root with no pure or child bindings, complete compiler route
coverage, and the complete installed execution profile, then delegates one
marking observation to the shared private scheduling kernel. Development
coordination also delegates canonical observation to that kernel. It adds no run engine or
concrete repository. Nominal adapters still belong to application composition
or the operation owner.

Generic Workflow history retains only compact identities, witnesses, outcome
kinds, and opaque references. Owner payload bytes, credentials, provider
resources, paths, capabilities, evidence bodies, and journals remain outside
Workflow history. Replay and retained-record loading do not invoke an owner.

## Known limitations and gates

| id | area | current condition | required next gate |
|---|---|---|---|
| EEA-GATE-1 | generic history persistence | Only the nominal repository contract exists. | Separately review and authorize a concrete application-composed adapter. |
| EEA-GATE-2 | live coordination | EEA-2 admits and classifies one observation but does not fire or loop. | Implement EEA-3 engine behavior over a non-effecting fake host. |
| EEA-GATE-3 | owner invocation | No production or synthetic owner effect is authorized. | Complete cross-owner review and prospective EEA-4 authorization. |
| CPN-GATE-1 | SNAKES adoption | Adapter remains experimental. | Complete restricted-profile, parity, dependency, and packaging gates. |

## Current target assumption

Reusable Workflow execution semantics remain independent of application paths,
credentials, provider clients, owner journals, and deployment topology. Any
change to those ownership boundaries requires explicit architecture review and
human decision.

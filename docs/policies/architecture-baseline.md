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
| Effectful execution | `src/python/projectkoios/workflow/execution/effectful/` | Owns deterministic keys, append-only generic history, exact effectful-only plan admission, scheduling classification, pure retained replay, bounded one-transition coordination, pre-start checks, and retained-outcome admission. No concrete owner effect is supplied or authorized. |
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
| Effectful plan/scheduler | compiled effectful-only plans and shared scheduling kernel | intended EEA-2 boundary consumed by EEA-3 |
| Effectful keys/history | Workflow SDK identities/outcomes and canonical CPN state | intended validation boundary |
| Effectful ports | compiled plan bindings, generic history, and SDK lifecycle records | intended nominal boundary |
| Effectful replay/engine | admitted plan, generic history, exact query-only owner records, shared scheduling kernel, and canonical CPN firer | bounded EEA-3 coordination and replay |
| Effectful engine and outcome admission | nominal preparation and authorization ports, exact retained records, and generic history repository | EEA-4 public-start checks and complete event admission |
| Effectful execution | concrete persistence, worker fleet, owner payload store, owner adapter, reconciliation, cancellation, or owner effect | excluded from the Workflow-owned EEA-4 boundary |
| Canonical CPN | Workflow runtime, application adapters, or external effects | prohibited and tested absent |
| Optional SNAKES adapter | canonical CPN and exact optional SNAKES runtime | experimental, fail closed |

## Current effectful execution boundary

The CPN marking remains the sole scheduling truth. `WorkflowCompiler` remains
the sole producer of plans and implementation bindings. Effectful execution
requires exact compiler route coverage, the installed execution profile, and no
pure or child bindings. Development coordination also delegates canonical
observation to the shared kernel.

The engine coordinates at most one transition per call. Public `start` requires
a direct intent-link `APPENDED`, `NEWLY_REGISTERED_PRISTINE` preparation, and
fresh, exactly correlated `ADMITTED` authorization. Application composition
supplies the concrete authorization and repository adapters. The owner rechecks
state and authority at entry. For outcomes already retained by the owner,
Workflow validates supplied evidence, builds the complete event, and handles
compare-and-append and exact-head readback without discovering owner state.

Generic Workflow history retains only compact identities, witnesses, outcome
kinds, and opaque references. Owner payload bytes, credentials, provider
resources, paths, capabilities, evidence bodies, and journals remain outside
Workflow history. Replay and retained-record loading do not invoke an owner.

## Known limitations and gates

| id | area | current condition | required next gate |
|---|---|---|---|
| EEA-GATE-1 | generic history persistence | Only the nominal repository contract exists. | Separately review and authorize a concrete application-composed adapter. |
| EEA-GATE-2 | live coordination | EEA-3 execution/replay and Workflow EEA-4 admission are merged. | Workflow scope complete; non-effecting tests do not establish host adoption. |
| EEA-GATE-3 | owner invocation | The [PDF-provision pilot](../tasks/integrations/effectful_integration_gate.md) is superseded. No production or synthetic owner effect is authorized. | No continuation of this pilot. A successor requires separately accepted References and Applications contracts, new composition and conformance reviews, and separate effect authorization. |
| CPN-GATE-1 | SNAKES adoption | Adapter remains experimental. | Complete restricted-profile, parity, dependency, and packaging gates. |

## Current target assumption

Reusable Workflow execution semantics remain independent of application paths,
credentials, provider clients, owner journals, and deployment topology. Any
change to those ownership boundaries requires explicit architecture review and
human decision.

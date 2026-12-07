# Define the canonical CPN and SNAKES sibling-package architecture

- **Task identity:** `20261206d-cpn-snakes-sibling-architecture`
- **Status:** architecture reviewed
- **Owner:** `projectkoios-workflow` during Petri-net package incubation
- **Source scope:** `projectkoios.petrinet`
- **Architecture base:** `8603a11fa13fdb060a91abf5536aa3f49f52b583`

## Objective

Replace the provisional Workflow-nested SNAKES adapter location with a reusable, source-mirrored Petri-net architecture:

- `projectkoios.petrinet.cpn` owns the backend-independent canonical closed CPN model;
- `projectkoios.petrinet.snakes` owns the restricted adapter to the general SNAKES runtime; and
- `projectkoios.workflow` consumes those packages while retaining durable orchestration authority.

This task documents architecture only. It authorizes no source migration, dependency change, compatibility removal, release, or deployment.

## Inspected SNAKES evidence

The maintained `projectkoios-snakes` fork at `c959528c3b35c12563b7ba291ca036e1ebb58f7e` was inspected before selecting the namespace.

- `snakes.nets` exposes one general `PetriNet` model with `Place`, `Transition`, `Marking`, and `StateGraph`.
- Low-level P/T and high-level colored nets use the same core classes rather than separate `snakes.petrinet` and `snakes.cpn` packages.
- Colored behavior is expressed through typed token values, `Value`, `Variable`, `Expression`, `Test`, `Inhibitor`, `MultiArc`, substitutions, guards, and arc annotations.
- `Evaluator` executes Python through `eval` and `exec`.
- Plugins dynamically extend or replace core classes.
- PNML loading discovers and imports modules and includes pickle handling.

This evidence makes `projectkoios.petrinet.snakes` a more accurate adapter namespace than `projectkoios.petrinet.cpn.snakes`: SNAKES is a general Petri-net runtime, while the first Project Koios profile happens to consume canonical CPN values.

## Architecture work

- [x] Add source-mirrored `projectkoios.petrinet` package architecture.
- [x] Add source-mirrored `projectkoios.petrinet.cpn` package and class architecture.
- [x] Add source-mirrored `projectkoios.petrinet.snakes` package and `SnakesExecutionEngine` architecture.
- [x] Use Mermaid package, class, translation, trust-boundary, firing, migration, and implementation diagrams.
- [x] Move the deferred SNAKES hardening pointer under the source-mirrored `projectkoios/petrinet/snakes` task path.
- [x] Update Workflow CPN and runtime documents so Workflow consumes, rather than owns, reusable Petri-net semantics.
- [x] Obtain independent technical architecture review.
- [x] Incorporate the initial required corrections before implementation.
- [x] Obtain independent re-review with no blocking findings for the original sibling-package revision.
- [x] Replace provisional `ColoredPetriNet*` target names with actual `Cpn*` declarations in focused modules.
- [x] Specify a minimal `projectkoios.petrinet.cpn.__init__` with no bulk re-exports or alias registry.
- [x] Obtain independent review of the post-review naming and module-boundary revision.

## Review evidence

The initial independent review returned `ReviewOutcome: CHANGES_REQUIRED` and `OperatorRequest: NONE`. It confirmed the SNAKES source characterization, optional dependency boundary, compatibility intent, and Workflow durable authority, then identified five deterministic corrections:

- normalize package-dependency arrows and validate the selected binding before firing reconstruction;
- remove place-capacity claims absent from the current canonical implementation;
- define the fail-closed occurrence, arc-merging, read/consume, inhibitor, guard, and output translation matrix;
- identify SNAKES `Expression` explicitly as generated-only rather than omitting it from the allowed surface; and
- describe marking and selection as reusable canonical values and pure policy evaluation while Workflow owns run authority, invocation, persistence, and replay evidence.

Those corrections are incorporated in the current architecture and experimental-spike task. The first re-review confirmed all five, then returned `ReviewOutcome: CHANGES_REQUIRED` for three remaining documentation contradictions: one package sequence omitted selected-binding validation, three canonical class diagrams did not match the migration baseline, and generated bound-variable outputs did not name the sole fixed adapter-owned constructor allowed in evaluator globals. The next re-review confirmed those corrections and found one remaining stale SNAKES class diagram that placed occurrence evidence on a binding instead of the firing audit. That final diagram correction is incorporated. The closing independent review returned `ReviewOutcome: NO_BLOCKING_FINDINGS`, `OperatorRequest: NONE`, and merge verdict `OK`.

After that review, the operator required a naming and module-boundary revision: canonical declarations use actual `Cpn*` class names, are imported from focused owning modules, are not aliases for `ColoredPetriNet*`, and are not aggregated through `projectkoios.petrinet.cpn.__init__`. Independent review of that documentation-only revision returned `FindingDisposition: NO_ACTION_REQUIRED`, `ReviewOutcome: NO_BLOCKING_FINDINGS`, `OperatorRequest: NONE`, and merge verdict `OK`.

## Required invariants

- `projectkoios.petrinet.cpn` has no SNAKES dependency.
- Canonical declarations use actual `Cpn*` class names in focused modules; they are not aliases for `ColoredPetriNet*` names.
- `projectkoios.petrinet.cpn.__init__` remains minimal and does not re-export the package class surface.
- `projectkoios.petrinet.snakes` depends inward on canonical CPN values and outward on one exact optional SNAKES revision.
- A live `snakes.nets.PetriNet`, `Marking`, `Substitution`, plugin class, expression environment, or PNML object never becomes canonical or durable Workflow state.
- Caller-controlled Python source, declarations, globals, plugins, PNML, pickle, imports, functions, and classes are outside the restricted profile.
- Workflow owns plan association, deterministic selection, marking revisions, durable commits, effects, restart, and replay.
- One run selects one firing backend and cannot silently fall back or switch after creation.
- The native CPN implementation remains a bounded conformance oracle until migration evidence permits retirement; it is not a second production engine.

## Implementation mapping under review

```mermaid
flowchart LR
    C[src/python/projectkoios/petrinet/cpn]
    A[src/python/projectkoios/petrinet/snakes]
    S[external snakes namespace]
    W[src/python/projectkoios/workflow]

    C --> A
    S --> A
    C --> W
    A --> W
```

## Completion gate

This architecture refinement is complete only after independent review confirms the sibling-package ownership, dependency direction, actual `Cpn*` naming, focused module ownership, minimal package initializer, restricted SNAKES trust boundary, migration behavior, and Workflow orchestration boundary. Passing documentation topology tests alone does not satisfy that gate.

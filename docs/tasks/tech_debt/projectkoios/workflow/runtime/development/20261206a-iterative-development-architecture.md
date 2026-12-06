# Iterative Task development architecture

- **Task identity:** `20261206a-iterative-development-architecture`
- **Status:** architecture phase complete; implementation gated
- **Owner:** `projectkoios-workflow`
- **Source scope:** `projectkoios.workflow.runtime.development`
- **Related execution scope:** `projectkoios.petrinet.cpn` and `projectkoios.petrinet.snakes`
- **Mothership task context:** immutable architecture, implementation, and review definitions remain owned by `projectkoios.tasks`

## Current debt

The integrated Task/Workflow candidate defines immutable Task composition and rejects definition cycles, but it does not yet provide a reviewed general cyclic runtime for iterative architecture, implementation, review, and refactoring. The repository also contains a native CPN kernel while Simulations already relies on SNAKES, creating a risk of two production firing engines and incompatible replay semantics.

The debt becomes actionable now because the operator selected SNAKES as the execution direction and supplied a concrete cyclic development process requiring durable restart and replay without repeated effects.

## Objective

Replace the implicit Task-first acyclic execution assumption with a reviewed general cyclic development runtime in which Mothership-owned Tasks are executed as repeated Workflow occurrences through a restricted `projectkoios-snakes` CPN engine.

The runtime must support architecture discovery, exploratory implementation, technical review, production-slice implementation, and refactoring loops without creating mutable Task state, cyclic Mothership Task dependencies, a second production firing engine, or replay that repeats external effects.

## Inputs

- Existing Task/Workflow composition and child-run foundations.
- Existing native colored-Petri-net definitions, enablement, selection, and pure-firing evidence.
- `projectkoios-snakes` maintained Python 3.14 baseline.
- Mothership Task-family ownership and non-executable acyclic graph semantics.
- Existing Workflow SQLite reservation, commit, and replay evidence.
- Pi SDK and extension boundaries for a later external-effect adapter.

## Architecture outputs

- [x] Original source-mirrored restricted SNAKES architecture reviewed at `8603a11fa13fdb060a91abf5536aa3f49f52b583`; the later package-location refinement is tracked separately by `20261206d-cpn-snakes-sibling-architecture` and requires its own review.
- [x] Restricted SNAKES class and firing data-flow diagrams.
- [x] Source-mirrored iterative development runtime architecture under `docs/architecture/projectkoios/workflow/runtime/development/`.
- [x] Development class, control-flow, effect data-flow, and restart boundaries.
- [x] Parent CPN, runtime, persistence, and Workflow architecture alignment.
- [x] Class-scoped architecture records for the central SNAKES engine, development coordinator, and externally issued human decision reference.
- [x] Independent technical architecture review by Mothership and Bootstrap owners.
- [x] Architecture corrections resulting from that review.

## Required invariants

- Mothership Tasks remain immutable, acyclic, and non-executable.
- Repetition creates Workflow occurrences or attempts, not Task mutation.
- The early implementation phase is an exploratory spike and is not production evidence by default.
- SNAKES owns ephemeral net semantics and firing only.
- Workflow owns canonical definitions, binding selection, scheduling, durable markings, effects, restart, and replay.
- Live SNAKES objects, pickle, arbitrary Python expressions, imports, plugins, callables, and untrusted PNML never cross retained boundaries.
- One event loop is the sole writer for one net instance.
- External effects are retained before result admission.
- Replay re-admits retained results and never repeats completed effects.
- Technical review does not imply human acceptance or protected-operation authorization.
- A required human gate consumes a separately issued and retained `HumanDecisionReference`; Workflow never issues or infers it.

## First implementation slice after architecture review

- [ ] Pin one reviewed production `projectkoios-snakes` revision after dependency hardening gates pass; an exact optional spike pin remains non-production evidence.
- [ ] Implement restricted canonical reconstruction and marking projection.
- [ ] Implement one cyclic development net using deterministic fake effects.
- [ ] Persist every selected binding, firing, marking, effect request, and retained result in SQLite.
- [ ] Stop and restart at every firing and external-result boundary.
- [ ] Replay to the same terminal marking without invoking an external adapter.
- [ ] Prove parity against one trusted Simulations SNAKES net before Pi integration.

## Later separately gated work

- [ ] Bootstrap Pi effect adapter.
- [ ] Real architecture, implementation, and review prompts with structured result admission.
- [ ] Owner adoption and production adapters.
- [ ] Release and deployment.

## Non-goals

- Add an ADR.
- Move Task semantics or mutable task status into Workflow.
- Encode runtime loops in Mothership Task decomposition or dependency graphs.
- Persist Pi transcripts in Workflow.
- Port SNAKES to TypeScript.
- Keep the native kernel as a competing production engine.
- Authorize commit, push, merge, release, deployment, or owner migration.

## Review evidence

- Mothership owner-boundary review initially required explicit reconciliation of legacy Workflow `TaskDefinition`/`AbstractTask` names with canonical `projectkoios.tasks` authority and a separate retained human decision reference.
- The corrected architecture defines Workflow records as execution-role projections with exact Mothership Task references and prohibits copied Task semantics.
- `HumanDecisionReference` now has a separate authority, persistence, admission, and replay path that technical review cannot satisfy.
- Mothership re-review returned `ReviewOutcome: NO_BLOCKING_FINDINGS` and `OperatorRequest: NONE`.
- Bootstrap adapter-boundary review returned `ReviewOutcome: NO_BLOCKING_FINDINGS` and `OperatorRequest: NONE`, with the exact later Pi observation/reconciliation outcome contract safely deferred until Pi adapter work begins.
- Workflow validation passed: 546 tests, focused Ruff, and `git diff --check`.

## Completion gate

The source-mirrored package and class diagrams received independent Mothership and Bootstrap technical review, all required architecture corrections were incorporated, and the first deterministic implementation slice has an exact reviewed boundary. Dependency adoption, implementation, commit, push, release, and deployment remain separately gated.

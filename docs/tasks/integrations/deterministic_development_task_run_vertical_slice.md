# Deterministic development Task-run vertical slice

- **Status:** implemented, independently review-corrected, locally validated, and committed locally; push, integration, promotion, release, and deployment remain separately gated
- **Owner:** `projectkoios-workflow`
- **Source scope:** `projectkoios.workflow.runtime.development` and the shared runtime event history
- **Architecture:** `docs/architecture/projectkoios/workflow/runtime/development/`

## Objective

Implement the first runnable task-management consumer of the canonical CPN and restricted SNAKES candidate without adding Pi, Git mutation, child-run terminal delivery, or protected operations.

The slice runs one immutable Mothership Task reference through:

1. implementation attempt one;
2. technical review returning `CHANGES_REQUIRED`;
3. implementation attempt two;
4. technical review returning `NO_BLOCKING_FINDINGS`; and
5. a terminal-for-this-slice human-decision-required marking.

## Required boundary

- Mothership Task state remains immutable and non-executable.
- Workflow owns the development-run occurrence, CPN marking, effect requests and results, firing history, restart, and replay.
- The slice extends `WorkflowRuntimeRepository` state-bearing events rather than creating a development-specific repository or state store.
- `SnakesExecutionEngine` performs ephemeral enablement and firing from canonical values.
- Every dispatch transition is committed before invoking the deterministic external-effect port.
- A retained effect result is committed without changing the marking.
- A later admission transition advances the marking.
- Every shared runtime event retains the complete canonical development state needed at that boundary.
- Restart reconstructs standard Project Koios JSON retained by the authoritative shared runtime event chain.
- Every operational load validates the canonical route prefix and semantically re-fires retained history before any pending effect observation or dispatch.
- Explicit replay validates every retained firing without invoking the external-effect port.
- Technical review never satisfies the separate human-decision gate.

## Initial exclusions

- No Pi SDK adapter or transcript persistence.
- No Git inspection or mutation.
- No child Workflow terminal-result or cancellation contract.
- No human-decision admission implementation.
- No parallel effects, scheduler, worker queue, daemon, release, or deployment.
- No production SNAKES dependency claim.

## Acceptance

- The deterministic route reaches the human-decision-required marking with exactly two implementation effects and two technical-review effects.
- A fresh coordinator can resume after every committed firing and every retained result.
- Repeated settlement after a retained result performs no second external invocation.
- Replay reaches the exact retained marking and performs zero external observations or dispatches.
- Conflicting runtime-event appends, mismatched effect outcomes, unavailable admission evidence, contradictory route histories, and forged retained markings fail closed.
- Full Workflow, SDK, static-analysis, architecture, packaging, clean-install, and restricted real-SNAKES checks pass before commit authorization.

## Deferred architecture question

The candidate retains explicit `__post_init__` validation where required. Validation-boilerplate reduction is deferred because no clean Project Koios architectural mechanism currently owns automatic nominal and cross-field validation. This slice must not introduce a local reflection framework, validator registry, metaclass, or new validation dependency. Revisit only through a separately reviewed shared-record architecture.

## Local commit evidence

- `c2ff75d70e9e1de9a312fea26d7665fa1d546161` — integrate deterministic development runs with shared runtime history.
- `2208d37c5eca6a3df395ec50543d78446947ee5a` — align development runtime architecture with the implemented slice.
- `737819da25da78561638fd84b17f67b3780fff54` — update task priorities for the first task-automation consumer.
- `28e9a4eabfbc3de10acd63b30c0d707e9ffd5781` — validate deterministic development history before replay.

All four commits remain local to `work/experimental-cpn-snakes-adapter-v2`.

## Independent review evidence

A first fresh-context implementation review returned `CHANGES_REQUIRED` because retained requests, results, and firings were not fully correlated and payload-free runtime-event v1 lacked an independent byte oracle. The correction added exact route-prefix correlation and a literal identity/byte fixture captured from base `54eb86a339300d9914d37b5d60dc213ff0bd6413`.

A second fresh-context correction review returned `CHANGES_REQUIRED` because structurally plausible forged markings could still bypass the intended route and the negative partitions were not independently exercised. The correction then added canonical initial-marking validation, exact successor phase/attempt/place/token validation, semantic replay before operational effect recovery, single-coordinate negative partitions, and forged persisted-snapshot tests.

A third fresh-context review inspected the final correction diff and returned `NO_BLOCKING_FINDINGS`. This technical result establishes no human acceptance, release, deployment, production effect, or SNAKES-adoption authority.

## Solo-maintainer review deferral

A separate GitHub human review is deferred because this repository currently has one human maintainer; requesting self-review would add no independent evidence. Fresh-context technical reviews and CI remain technical evidence only, while merge authorization remains a separate maintainer decision.

Revisit independent human review when another maintainer or appropriate collaborator is available, or when a later promotion, owner-adoption, release, or deployment gate explicitly requires it. This deferral does not satisfy or alter the product-level `human_decision_required` gate implemented by the development run.

## Local validation evidence

- Workflow suite: 619 passed.
- Frozen SDK suite: 176 passed.
- Focused correction suite: 17 passed.
- Ruff lint passed repository-wide; formatting checks passed for every changed Python file.
- Mypy passed for Workflow and SDK sources plus the changed test modules.
- Compileall and `git diff --check` passed.
- Workflow and SDK wheels and source distributions built successfully.
- The built Workflow wheel contains the development package and no development-specific state-store module.
- A clean wheel environment with the pinned Project Koios and restricted SNAKES revisions completed the full two-attempt route and effect-free replay.
- A clean wheel environment without SNAKES imported the shared runtime and development declarations without loading SNAKES.

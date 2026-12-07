# Define deterministic iterative-development acceptance vectors

- **Task identity:** `20261206c-deterministic-development-cycle-vectors`
- **Status:** architecture refinement; full 31-firing implementation remains deferred
- **Owner:** `projectkoios-workflow`
- **Source scope:** `projectkoios.workflow.runtime.development`
- **Architecture base:** `8603a11fa13fdb060a91abf5536aa3f49f52b583`

## Objective

Freeze the first deterministic cyclic-development acceptance vectors before adopting `projectkoios-snakes` or implementing the production adapter. The vectors must prove the reviewed ownership, effect, persistence, restart, replay, technical-review, and human-decision boundaries without treating passing documentation tests as runtime evidence.

This task does not authorize production SNAKES dependency adoption. An exact experimental adapter spike may proceed under the reviewed `projectkoios.petrinet.snakes` boundary, while the production fork-hardening gate remains recorded separately in [`20261206b-projectkoios-fork-hardening`](../../../petrinet/snakes/20261206b-projectkoios-fork-hardening.md).

The implemented deterministic development Task-run vertical slice is a bounded precursor, not completion of this vector. It proves only the two-attempt implementation/review loop and stops at a separate human-decision-required marking. Architecture discovery, exploratory spikes, slice architecture, refactoring, decision admission, terminal completion, and the remaining negative vectors stay deferred.

## Fixed identities

The first slice uses fixed symbolic identities so every implementation can produce the same semantic trace before canonical byte and digest vectors are added.

| Domain | Fixed identity |
| --- | --- |
| Mothership Task reference | `task:iterative-development:v1` |
| Development run | `development-run-001` |
| Production slice | `production-slice-001` |
| Architecture decision | `human-decision-architecture-001` |
| Slice decision | `human-decision-slice-001` |
| Completion decision | `human-decision-completion-001` |

Every phase occurrence, effect request, effect result, artifact reference, review result, and marking revision is distinct. Retries preserve the logical phase role but allocate a new occurrence and attempt identity.

## Deterministic route

An external operation always has two net firings separated by an out-of-net retention boundary:

1. a dispatch firing commits the effect request;
2. the external adapter is invoked at most once for that effect identity;
3. the result is retained idempotently without changing the marking; and
4. an admission firing consumes the retained result and advances the net.

Human decisions are externally issued, validated, and retained without a dispatch firing. A separate admission firing advances the required gate.

| Firing | Selected transition | Required predecessor | Successor or route |
| ---: | --- | --- | --- |
| 1 | `dispatch_architecture_1` | `architecture_ready:1` | retain `effect-architecture-1` |
| 2 | `admit_architecture_1` | retained architecture result marked incomplete | `spike_ready:1` |
| 3 | `dispatch_spike_1` | `spike_ready:1` | retain `effect-spike-1` |
| 4 | `admit_spike_1` | retained exploratory result | `architecture_review_ready:1` |
| 5 | `dispatch_architecture_review_1` | `architecture_review_ready:1` | retain `effect-architecture-review-1` |
| 6 | `admit_architecture_review_1` | technical outcome `CHANGES_REQUIRED`, route `ARCHITECTURE` | `architecture_ready:2` |
| 7 | `dispatch_architecture_2` | `architecture_ready:2` | retain `effect-architecture-2` |
| 8 | `admit_architecture_2` | retained complete architecture result | `spike_ready:2` |
| 9 | `dispatch_spike_2` | `spike_ready:2` | retain `effect-spike-2` |
| 10 | `admit_spike_2` | retained exploratory result | `architecture_review_ready:2` |
| 11 | `dispatch_architecture_review_2` | `architecture_review_ready:2` | retain `effect-architecture-review-2` |
| 12 | `admit_architecture_review_2` | technical outcome `NO_BLOCKING_FINDINGS` | `architecture_human_gate_waiting` |
| 13 | `admit_architecture_decision` | retained `human-decision-architecture-001` | `slice_architecture_ready:1` |
| 14 | `dispatch_slice_architecture_1` | `slice_architecture_ready:1` | retain `effect-slice-architecture-1` |
| 15 | `admit_slice_architecture_1` | retained slice architecture result | `implementation_ready:1` |
| 16 | `dispatch_implementation_1` | `implementation_ready:1` | retain `effect-implementation-1` |
| 17 | `admit_implementation_1` | retained implementation result | `slice_review_ready:1` |
| 18 | `dispatch_slice_review_1` | `slice_review_ready:1` | retain `effect-slice-review-1` |
| 19 | `admit_slice_review_1` | technical outcome `CHANGES_REQUIRED`, route `IMPLEMENTATION` | `implementation_ready:2` |
| 20 | `dispatch_implementation_2` | `implementation_ready:2` | retain `effect-implementation-2` |
| 21 | `admit_implementation_2` | retained implementation result | `slice_review_ready:2` |
| 22 | `dispatch_slice_review_2` | `slice_review_ready:2` | retain `effect-slice-review-2` |
| 23 | `admit_slice_review_2` | technical outcome `NO_BLOCKING_FINDINGS` | `slice_human_gate_waiting` |
| 24 | `admit_slice_decision` | retained `human-decision-slice-001` | `refactor_architecture_ready:1` |
| 25 | `dispatch_refactor_architecture_1` | `refactor_architecture_ready:1` | retain `effect-refactor-architecture-1` |
| 26 | `admit_refactor_architecture_1` | retained refactor architecture result | `refactor_implementation_ready:1` |
| 27 | `dispatch_refactor_implementation_1` | `refactor_implementation_ready:1` | retain `effect-refactor-implementation-1` |
| 28 | `admit_refactor_implementation_1` | retained refactor result | `refactor_review_ready:1` |
| 29 | `dispatch_refactor_review_1` | `refactor_review_ready:1` | retain `effect-refactor-review-1` |
| 30 | `admit_refactor_review_1` | technical outcome `NO_BLOCKING_FINDINGS`; completion predicate satisfied | `completion_human_gate_waiting` |
| 31 | `admit_completion_decision` | retained `human-decision-completion-001` | one terminal marking |

The vector intentionally requires architecture, slice, and completion human decisions. The refactor review has no separate human gate in this first route. A later vector may exercise that optional gate without changing the separation rule.

## Required checkpoints

### After every firing

For every firing from 1 through 31:

- commit the predecessor revision, selected binding, consumed/read/produced occurrences, successor marking, and successor revision atomically;
- stop the process immediately after the commit;
- reconstruct from durable canonical values in a fresh process; and
- continue to the same final marking.

The uninterrupted and every-restart traces must have the same ordered transition identities, occurrence identities, effect identities, review routes, admitted decision identities, and terminal semantic marking.

### After every retained but unadmitted result

For each of the fourteen external effects, stop after result retention and before its admission firing. Restart must:

- load the original committed effect request;
- load the retained result;
- perform no second dispatch;
- select the original admission transition; and
- preserve the exact result and artifact references.

For each of the three human decisions, stop after validated reference retention and before gate admission. Restart must not request, infer, or reissue a decision.

### Terminal replay

Reconstruct the terminal run exclusively from the canonical definition, initial marking, retained firings, retained external results, retained technical reviews, and retained human decisions. Terminal replay invokes no architecture, implementation, review, decision-authority, publication, calculator, LLM, Pi, or repository-mutation effect.

## Deterministic fake-effect counters

The completed baseline trace must report:

| Counter | Expected value |
| --- | ---: |
| Architecture effects | 2 |
| Exploratory spike effects | 2 |
| Slice-architecture effects | 1 |
| Production implementation effects | 2 |
| Refactor implementation effects | 1 |
| Technical review effects | 5 |
| Refactor-architecture effects | 1 |
| Total dispatched external effects | 14 |
| Externally issued human decisions | 3 |
| Human decisions inferred by Workflow | 0 |
| External effects during terminal replay | 0 |

Observation or reconciliation calls may repeat after uncertain transport, but dispatch for one committed effect identity must not repeat.

## Required negative vectors

- [ ] A technical `NO_BLOCKING_FINDINGS` result cannot enable any human-decision admission transition.
- [ ] A human decision with the wrong authority, scope, evidence identity, source revision, or decision value is rejected without changing the marking.
- [ ] An effect result with the wrong effect identity, occurrence identity, result identity, or artifact correlation is rejected without changing the marking.
- [ ] Re-retaining an identical result or decision is idempotent; a conflicting duplicate fails closed.
- [ ] An unavailable selected binding fails closed and records no firing.
- [ ] A shared runtime-event compare-and-append conflict records no partial firing, request, result admission, or marking change.
- [ ] A process stop after request commit but before dispatch does not invent a result and does not permit admission.
- [ ] A process stop after dispatch with an unknown outcome uses observation/reconciliation and never blind redispatch.
- [ ] Replaying a retained result cannot invoke its calculator, publication, LLM, Pi, owner, architecture, implementation, or review effect again.
- [ ] No transition mutates the Mothership Task reference or adds a cyclic Mothership Task edge.

## Completion gate

This architecture-refinement task is complete when the route, counters, restart matrix, retained-but-unadmitted boundaries, negative vectors, and human-decision separation receive independent technical review. Completion authorizes neither `projectkoios-snakes` adoption nor runtime implementation.

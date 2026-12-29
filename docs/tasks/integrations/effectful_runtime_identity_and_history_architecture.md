# Effectful runtime identity and history architecture

## Status and authority

**Status: accepted and integrated as the EEA-1 baseline.**

| Item | Exact value |
| --- | --- |
| Architecture base | `8126e7b4a96df00e0a4d1e8144e9b68ee5fc5309` |
| Integrated EEA-1 merge | `b0416f5acc6da80fe283bbaaf1d804349464bb40` |
| Compiler/runtime acceptance | merge `d89fb49da4f670e2c8b5d6d25a00d9bafa881ac8` |
| Pure Workflow execution | merge `8ec19745d4c2cb3ab56f918d98590bbc78ab4b99` |
| Durable pure design | merge `8126e7b4a96df00e0a4d1e8144e9b68ee5fc5309` |
| Governing Mothership revision | `e04fd9a715f3cd8546186fec7fb07bbda41238b1` |
| Historical compiler fixture | References merge `ecfffa59d67b0c3d390bac4faba106ef43390373` |

This record assigns the generic runtime identity and history responsibilities
integrated by EEA-1. The [execution architecture](effectful_workflow_execution_architecture.md)
records the merged EEA-2 through EEA-4 Workflow capabilities and the superseded
References pilot. The fixture supplies no operational authority.

## Objective

Derive occurrence and attempt identities in Workflow without making
Bootstrap or an operation owner the semantic authority for Workflow scheduling
identities, and without making Workflow the owner of an operation owner's
attempt journal.

The architecture establishes:

- one deterministic Workflow producer for transition occurrence identities;
- one deterministic Workflow producer for effectful attempt identities after an
  explicit attempt authorization has been supplied;
- one append-only generic Workflow run-history authority selected at run
  admission;
- one separate owner attempt-journal authority selected by the owner host;
- exact retained-record loading boundaries for restart and replay; and
- no allocator based on wall-clock time, randomness, process-local counters,
  mutable UI state, repository paths, or ambient registries.

## Authority assignment

| Concern | Semantic owner | Concrete authority |
| --- | --- | --- |
| Workflow run identity | caller under the existing SDK contract | supplied once at run admission |
| CPN scheduling and occurrence position | Workflow | the admitted marking and verified Workflow history prefix |
| occurrence identity derivation | Workflow | the selected binding key's pure semantic operation |
| permission to begin an effectful attempt | application and operation owner | explicit application grants and independent owner authority checks; `AuthorizationReference` is correlation only |
| attempt ordinal and identity derivation | Workflow | the request commitment's pure semantic operation after authorization |
| generic run-history semantics and fold | Workflow | one nominal repository selected for the run |
| concrete generic history storage | application composition | exactly one repository adapter for the run stream |
| owner start key, attempt journal, effect-entry evidence, and owner observations | operation owner | exactly one owner host and its durable journal |
| application configuration, process lifecycle, and repository wiring | application owner | reviewed application composition for an independently accepted operation |

The application may transport identities produced by Workflow but may not
invent, alias, rewrite, or regenerate them. The operation owner may correlate
them with its stable start key and journal but may not substitute owner-local
values for the Workflow identities.

## Deterministic key ownership

The runtime key values own deterministic derivation from their exact semantic
preimages. There is no registry, allocator, factory service, service locator,
or extension point. The outputs remain nominal Workflow identity values.

### Occurrence identity

The occurrence identity preimage contains exactly:

1. Workflow run identity;
2. admitted root execution-plan identity;
3. compiled CPN definition identity;
4. selected transition name;
5. selected CPN binding-state identity;
6. predecessor marking identifier;
7. predecessor marking revision;
8. effectful occurrence ordinal; and
9. the private effectful runtime identity contract version.

The effectful occurrence ordinal is the number of previously committed
`EFFECTFUL_OCCURRENCE_SELECTED` events in the verified run-history prefix.
Routing firings, intent links, outcomes, and additional attempts do not advance
it. If a CPN cycle selects the same transition and binding again from a later
marking, the later ordinal produces a distinct occurrence identity.

The occurrence identity is derived before owner preparation and is retained in
the generic history and owner intent. Replaying or restarting the same history
prefix reproduces the same value. No caller supplies an independent occurrence
string after this architecture is implemented.

### Attempt identity

Before attempt identity derivation, Workflow computes one pre-intent request
commitment from the compiler-binding content identity, occurrence identity,
attempt ordinal, authorization-reference identity, and the exact ordered input
payload semantic witnesses. The commitment excludes the attempt identity and
SDK intent content identity, so derivation is acyclic.

The attempt identity preimage contains exactly:

1. occurrence identity;
2. compiler-emitted effectful implementation-binding content identity;
3. attempt ordinal;
4. opaque attempt-authorization reference identity;
5. exact pre-intent request-commitment identity; and
6. the private effectful runtime identity contract version.

Attempt ordinal zero is the first authorized attempt for an occurrence. A
permitted later ordinal equals the number of prior committed
`EFFECTFUL_INTENT_LINKED` events under that same occurrence; ordinals are
contiguous and never reused. A higher ordinal is admitted only when a separately
reviewed operation-owner policy and a new explicit application authorization
permit another attempt. Neither `REJECTED_BEFORE_EFFECT` nor
`KNOWN_NOT_APPLIED` creates that permission. The Workflow engine never
increments an attempt ordinal automatically and restart never derives a
replacement attempt from retained history.

The authorization reference is correlation evidence only. Workflow does not
interpret credentials, capabilities, human decisions, provider access, or owner
policy from it. The owner host remains responsible for actual authority
admission before effect entry.

## Generic Workflow history

The generic run history is one append-only stream selected during run
admission. Its stream identity derives from the Workflow run identity and the
private effectful history contract version. One run cannot change repository or
stream authority after admission.

The history retains only Workflow-generic scheduling and correlation evidence:

- exact execution-plan closure and root identities;
- exact compiled CPN and initial marking identities;
- ordered marking revisions and canonical successor marking evidence;
- routing selection and firing identities;
- effectful occurrence and attempt identities;
- compiler-binding content identity;
- exact intent and outcome content identities;
- compact owner intent/outcome reference identities;
- owner outcome kind needed by the existing generic redispatch predicate;
- exact success-admission and CPN firing identities; and
- final settlement evidence.

It does not retain owner request bodies, owner payload bytes, credentials,
paths, URLs, capabilities, SQL rows, receipt records, provider responses,
reconciliation classifications, cancellation records, or a copy of the owner
attempt journal.

## Closed generic event sequence

The first implementation architecture uses these semantic events:

| Event | Required meaning |
| --- | --- |
| `RUN_ADMITTED` | fixes the run, closure, root plan, CPN, initial marking, repository authority, terminal places, transition bound, and contract version |
| `ROUTING_COMMITTED` | records one deterministic routing selection, firing, and successor marking |
| `EFFECTFUL_OCCURRENCE_SELECTED` | records one selected effectful binding against one predecessor marking and creates exactly one occurrence identity without changing the marking |
| `EFFECTFUL_INTENT_LINKED` | records one prepared attempt under the retained occurrence: exact attempt, binding, pre-intent request commitment, SDK intent identity, authorization reference, and owner durable-intent reference before owner entry |
| `EFFECTFUL_OUTCOME_LINKED` | records one owner-retained outcome identity, compact owner reference, exact existing outcome kind, and correlation validation |
| `EFFECTFUL_SUCCESS_COMMITTED` | records success admission, CPN firing, and successor marking for the linked `SUCCEEDED` outcome |
| `RUN_SETTLED` | records deterministic settlement from the current marking |

These are history events, not a second owner outcome taxonomy. The owner outcome
kind remains exactly the existing closed SDK value:
`REJECTED_BEFORE_EFFECT`, `KNOWN_NOT_APPLIED`, `SUCCEEDED`,
`FAILED_AFTER_APPLY`, or `AMBIGUOUS`.

One `EFFECTFUL_OCCURRENCE_SELECTED` event is created for a marking/binding
occurrence and is reused by every authorized attempt for that occurrence. A
linked non-success outcome leaves the CPN marking unchanged and pauses generic
execution at that occurrence. Continuing with another attempt retains the same
occurrence identity, advances only the attempt ordinal, and requires a new
explicit authorization plus an owner policy that permits it. A linked
`SUCCEEDED` outcome must be followed by one exact success commit before another
transition is scheduled.

## Transition bounds and settlement

`RUN_ADMITTED` retains one `maximum_transition_count` in `1..100000`, matching
the current pure execution hard limit. The transition count advances only for a
committed routing firing or `EFFECTFUL_SUCCESS_COMMITTED`; occurrence, intent,
and outcome events do not advance it.

After each scheduling observation, settlement is classified before limit
exhaustion so an exact-limit terminal marking completes. When no binding is
enabled, retained settlement is exactly one of:

- `COMPLETED`: every declared terminal place is marked;
- `QUIESCENT`: every CPN place is empty; or
- `DEADLOCKED`: no binding is enabled, at least one place is marked, and not
  every terminal place is marked.

When a binding remains enabled but the committed transition count already
equals the admitted maximum, settlement is `TRANSITION_LIMIT_REACHED`. The
settlement event retains the exact classification, final marking identifier,
committed transition count, maximum bound, and any deterministic scheduling
failure identity. Restart and replay independently recompute the classification
and reject a stream whose settlement differs.

Repository or loader conflict, corruption, incompatibility, indeterminacy, and
error are not settlement values.

## Repository and loader boundaries

`RunHistoryRepository` is a nominal abstract base class, not a
`typing.Protocol`. Its semantic operations are bounded load and
compare-and-append. `HistoryLoadStatus` contains `ABSENT`, `LOADED`,
`INCOMPATIBLE`, `CORRUPT`, `INDETERMINATE`, and `ERROR`.
`HistoryAppendStatus` separately contains `APPENDED`, `IDEMPOTENT`, `CONFLICT`,
`INCOMPATIBLE`, `CORRUPT`, `INDETERMINATE`, and `ERROR`. Neither status family
is a Workflow run or owner outcome.

The repository validates one complete predecessor chain and cannot return a
trusted suffix without the verified prefix. Indeterminate append is resolved by
readback of the complete proposed event as the current head, not a neighboring
event. Conflict requires reload and complete prefix
verification. Neither result authorizes effect invocation.

Owner-retained intent and outcome records are loaded through one nominal
`OwnerRecordLoader` selected with the owner host. The loader returns the exact
retained SDK
record plus an opaque owner reference. Loading is side-effect-free with respect
to the owner effect. It is not reconciliation, repair, redispatch, cancellation,
or owner-state inference by Workflow.

## Owner journal separation

Owner `prepare` retains or observes the exact intent in its journal and reports
its durable disposition. Workflow links the intent in generic history. Public
`start` requires a direct `APPENDED` acknowledgement in this call,
`NEWLY_REGISTERED_PRISTINE` preparation, and an immediately evaluated, exactly
correlated `ADMITTED` result from the application adapter. The owner rechecks
state and authority at entry. No transaction spans the two repositories.

If owner intent persistence succeeds but the generic link is indeterminate,
execution stops and resolves the generic append by readback. It does not invoke
the owner. If the generic link commits and process state is lost, restart does
not infer whether owner entry occurred and does not repeat invocation. It
requires retained owner outcome evidence or owner-controlled query-only
reconciliation outside the Workflow engine.

The owner validates and retains its classified outcome under this order:

1. invoke or observe owner state under owner authority;
2. construct one existing SDK outcome;
3. call Workflow's pure binding/intent/outcome validator or success-admission
   function;
4. append immutable owner observation and outcome evidence; and
5. return the retained outcome and opaque owner reference.

The Workflow engine revalidates the returned retained record before linking it
to generic history. The second validation is correlation defense, not a second
owner classifier.

## Restart and replay identity rules

Restart reconstructs occurrence and attempt values from the verified history;
it never generates replacements. The rules are:

- no retained occurrence: the current marking may be scheduled normally;
- retained occurrence with no intent link: reuse that exact occurrence and wait
  for explicit attempt authorization; do not reschedule it as a new occurrence;
- retained owner intent but no committed generic link: resolve the generic
  append before any possible owner invocation;
- committed intent link but no outcome link: wait without automatic `start`,
  authorization reuse, or discovery, even if the owner retained an outcome;
- exact retained records supplied by a separately authorized integration:
  `WorkflowEffectfulOutcomeAdmission` validates them and can append the complete
  outcome event without owner invocation; this is not replay;
- linked non-success: report the retained owner outcome and wait for separately
  authorized policy action;
- linked success without success commit: reload the exact retained outcome,
  re-admit success, deterministically fire the CPN, and append the exact
  successor commit; and
- success commit or settlement: replay from retained records with no owner
  invocation or identity generation.

Replay is retained-record loading plus pure Workflow validation, success
re-admission, scheduling verification, and CPN refiring. It is not
`WorkflowPureReplay`, an owner observation, a provider query, or a Workflow
persistence claim over owner evidence.

## Concurrency and replacement attempts

The first slice is sequential and permits one active caller per run. Repository
compare-and-append detects stale writers but is not a lease and does not provide
multi-worker exactly-once execution.

A committed intent link is an invocation fence. Automatic replacement dispatch
is blocked after `SUCCEEDED`, `FAILED_AFTER_APPLY`, or `AMBIGUOUS` under the
existing generic predicate. `REJECTED_BEFORE_EFFECT` and `KNOWN_NOT_APPLIED` do
not block that predicate, but a replacement still requires both owner policy
and explicit application authorization. The engine never treats repository
retry, process restart, or a new identity as authorization.

## Validation requirements

The identity/history implementation checkpoint must prove:

- literal independent identity preimages and nominal-type separation;
- distinct run, occurrence, attempt, owner start-key, intent, outcome, event,
  and repository identities;
- cycle, repeated-transition, and multiple-attempt single-occurrence behavior;
- no identity regeneration during restart or replay;
- exact one-authority repository admission and loader correlation;
- predecessor-chain, marking-revision, and event-order corruption rejection;
- no owner bytes, paths, credentials, or capabilities in generic history;
- nominal ABC enforcement for repositories and loaders; and
- no automatic higher attempt ordinal under any existing outcome.

## Non-goals

This architecture does not:

- itself implement records, repositories, schedulers, engines, or owner
  adapters;
- choose SQLite or any other concrete generic-history backend;
- move an operation owner's attempt journal into Workflow or Bootstrap;
- create a queue, lease, worker fleet, dispatcher registry, or second scheduler;
- define provider, storage, reconciliation, cancellation, or repair behavior;
- permit owner effect execution or synthetic invocation;
- change pure Workflow execution, durable pure design, or child Workflow runs;
  or
- authorize commit, push, merge, release, deployment, or adoption.

## Required cross-owner review

For any new integration, Workflow, the application-composition owner, and the
operation owner must confirm that:

1. Workflow-derived occurrence and attempt identities can be transported
   unchanged through the application and owner host;
2. the application supplies explicit attempt authorization but does not become
   the identity semantic owner;
3. the generic run repository and owner journal are distinct authorities;
4. owner start keys and retained evidence remain owner-owned;
5. restart never invokes the owner automatically; and
6. replay loads retained owner evidence only for pure validation and
   re-admission.

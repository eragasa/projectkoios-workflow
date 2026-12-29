# Effectful Workflow execution architecture

## Status and authority

**Status: Workflow execution and owner-neutral EEA-4 admission are merged.
The References PDF-provision pilot is superseded. No successor is selected.**

| Item | Exact value |
| --- | --- |
| Architecture base | `8126e7b4a96df00e0a4d1e8144e9b68ee5fc5309` |
| Integrated EEA-1 baseline | merge `b0416f5acc6da80fe283bbaaf1d804349464bb40` |
| Integrated EEA-2 baseline | merge `11b8b77dceced8f336c01ee8979b6fe82dd55019` |
| Integrated EEA-3 engine and replay | merge `55071544bbecc698d6284ef8259993fea39d6957` |
| Workflow EEA-4 admission | [PR #28](https://github.com/eragasa/projectkoios-workflow/pull/28), merge `314b5a80147b092bbcf82d4aa10dc141e01822bb` |
| Runtime identity/history prerequisite | [Effectful runtime identity and history architecture](effectful_runtime_identity_and_history_architecture.md) |
| Compiler/runtime acceptance | merge `d89fb49da4f670e2c8b5d6d25a00d9bafa881ac8` |
| Pure Workflow execution | merge `8ec19745d4c2cb3ab56f918d98590bbc78ab4b99` |
| Durable pure design | merge `8126e7b4a96df00e0a4d1e8144e9b68ee5fc5309` |
| Historical compiler fixture | References merge `ecfffa59d67b0c3d390bac4faba106ef43390373` |
| Governing Mothership revision | `e04fd9a715f3cd8546186fec7fb07bbda41238b1` |

This record defines the Workflow-owned engine boundary required to execute a
compiler-emitted effectful root plan while preserving operation-owner authority.
The [effectful execution package](../../architecture/projectkoios/workflow/execution/effectful/index.md)
implements the generic contracts. Its engine tests use a non-effecting in-memory
host and authorization adapter, not a product integration.
This record authorizes no References integration, owner call, discovery,
reconciliation, cancellation, real or synthetic effect, commit, push, pull
request, merge, release, deployment, or adoption.

## Objective

The effectful execution boundary:

- admits an exact `WorkflowCompiler` closure and declared root plan;
- keeps the CPN marking as the sole scheduling truth;
- uses the runtime identity and append-only history contract defined by the
  prerequisite architecture;
- calls `start` only after direct intent linkage, pristine preparation, and
  fresh application authorization;
- validates and links owner-retained outcomes without classifying owner state;
- advances the CPN only for an admitted `SUCCEEDED` outcome;
- restarts and replays without repeating owner invocation; and
- keeps `WorkflowPurePlan`, `WorkflowPureExecutor`, and `WorkflowPureReplay`
  pure-only.

The first implementation slice is intentionally narrower than a universal
mixed-route engine. It admits routing transitions and effectful Task methods in
one root plan. It rejects compiler plans containing pure Task bindings or child
Workflow plan bindings. Mixed pure/effectful execution and child Workflow
execution require later separately reviewed architectures rather than duplicate
pure or child-run semantics.

## Existing contract retained unchanged

The architecture consumes the current immutable contracts rather than replacing
them:

- `WorkflowCompiler` remains the only execution-plan and implementation-binding
  producer;
- `WorkflowEffectfulTaskMethodImplementationBinding` remains the exact semantic
  binding;
- `construct_effectful_task_method_intent()` remains the plan-bound intent
  constructor;
- `validate_effectful_task_method_outcome()` remains the pure correlation and
  descriptor validator;
- `admit_effectful_task_method_success()` remains the only route from an exact
  `SUCCEEDED` outcome to the declared CPN result; and
- `effectful_task_method_outcome_blocks_automatic_redispatch()` remains the
  generic replacement-dispatch predicate.

No new effectful outcome value, owner-state classifier, success shortcut, or
binding alias is introduced.

## Plan admission

`WorkflowEffectfulPlan` is an immutable admitted view over the exact
compiler-emitted closure. It retains the closure, exact root plan, compiled CPN,
terminal place names, execution profile, and effectful binding index derived
from the root plan.

Admission requires:

1. exact nominal `WorkflowExecutionPlanClosure` and root-plan membership;
2. root identity equal to the closure's declared root identity;
3. exact compiled CPN definition and execution-profile compatibility;
4. at least one compiler-emitted effectful method binding;
5. no pure Task implementation bindings in the first slice;
6. no child plan bindings in the first slice;
7. exact agreement with compiler-retained source Task-route identities and pure
   and effectful binding identity inventories, rejecting route relabeling or
   implementation substitution;
8. no duplicate or unreachable binding and exact transition-name and task-path
   membership for every effectful binding;
9. bounded and canonically ordered terminal places; and
10. one private architecture contract version.

Retained-payload bindings remain compiler plan evidence. Materialization and
payload authority stay behind the configured owner/application runtime boundary.
The plan itself contains no owner host, repository, loader, capability, path,
credential, registry, or executable object.

## One scheduler and one marking

The CPN marking is the only scheduling state. There is no fired-transition set,
Task index, ready queue, pending-transition queue, duplicate coordinator state,
or owner-controlled scheduler.

The implementation architecture has exactly one internal sequential scheduler
service for Workflow execution. It alone imports the canonical CPN transition
enabler and binding selector. It classifies one selected binding as:

- settled;
- routing;
- effectful Task method;
- unsupported pure Task method;
- unsupported child Workflow boundary; or
- structured scheduling failure.

`SequentialCpnScheduler` and `WorkflowEffectfulScheduler` delegate to the same
private scheduling kernel. Effectful execution must not instantiate
`WorkflowPurePlan`, call `WorkflowPureExecutor`, call `WorkflowPureReplay`, or
make those classes accept effectful bindings.

Only the canonical CPN transition firer advances routing or admitted-success
transitions. A host outcome never mutates the marking directly.

## Runtime boundaries

All runtime-enforced interfaces are nominal abstract base classes.
`typing.Protocol` is not used for the engine, repository, identity, loader, or
host boundaries.

### Generic run repository

One `RunHistoryRepository` provides bounded load and compare-and-append
for the generic history defined by the prerequisite architecture. It owns no
owner attempt record and exposes no owner query, repair, cancellation, or
provider operation.

### Input materializer

One `InputMaterializer` materializes the exact bounded
`WorkflowInlinePayload` tuple for the selected compiler descriptor before an
attempt identity exists. It receives `execution_plan`, `marking_state`, `binding_state`,
`implementation_binding`, `occurrence_identity`, `attempt_ordinal`, and
`authorization_reference`. It does not receive a provisional
attempt identity. It cannot invoke the owner effect or mint owner authority.

The engine retains exact ordered input witnesses, computes the acyclic
pre-intent request commitment, derives the attempt identity, and only then
constructs the SDK intent through the existing Workflow helper. It requires
exact descriptor, binding, occurrence, attempt, ordinal, role, metadata,
byte-bound, witness, commitment, and identity agreement.

### Owner host

One `TaskMethodHost` is configured for each exact compiler-emitted binding
content identity. Its `implementation_binding` must be the plan-owned object,
not an equal reconstruction. Its `owner_record_loader` supplies exact retained
record lookup. It is the sole host invocation boundary.

The conceptual operations are:

- `prepare`: durably retain or observe the exact Workflow intent and owner
  request correlation before owner entry and return the exact retained intent
  plus one closed owner disposition: newly registered pristine, duplicate or
  existing, prior start claim, prior effect entry, prior outcome, or
  indeterminate;
- `start(retained_intent=..., authorization_reference=...)`: perform at most
  one owner-controlled entry for the retained attempt intent, classify owner
  state under owner semantics, validate through the existing
  Workflow pure functions before append, retain immutable owner evidence, and
  return the exact retained outcome plus opaque owner reference; and
- `OwnerRecordLoader.load_intent` and `load_outcome`: load an exact retained
  intent or outcome without invoking, reconciling, repairing, cancelling, or
  redispatching the owner effect.

The owner may expose query-only reconciliation and cancellation through its own
application boundary, but those operations are not methods on the Workflow
engine host port. After a possible-entry interruption, the Workflow engine stops
until the owner/application supplies retained reconciled evidence.

### Attempt authorization

Every live `start` receives one explicit opaque attempt-authorization reference
that was included in attempt identity production. The reference is
correlation-only and never grants permission.

Immediately before possible public start, Workflow calls one nominal
`StartAuthorizationAdmitter`. A concrete application adapter evaluates current
application and effect grants and returns exactly `ADMITTED`,
`NOT_ADMITTED_OR_STALE`, or `INDETERMINATE`, correlated to the exact run,
plan-owned binding, occurrence, attempt, retained intent, owner reference, and
authorization reference. Only `ADMITTED` continues. Exceptions, changed
parameters, missing or expired grants, denial, deferral, and ambiguity fail
closed with zero public starts. The result is not reusable on restart.

The owner host independently validates actual owner authority, scope, request,
staged source, credentials, provider access, expiry, and durable state at actual
entry. A UI action, CPN marking, successful compile, available payload, type
match, preparation result, application admission, or new attempt identity is not
owner authority.

## Live execution sequence

One effectful occurrence proceeds in this order:

1. Load and completely verify the generic run-history prefix.
2. Reconstruct the current CPN marking and schedule exactly one binding.
3. If no binding is enabled, classify `COMPLETED`, `QUIESCENT`, or `DEADLOCKED`
   from the exact marking and terminal places and append `RUN_SETTLED`.
4. If a binding is enabled and the committed transition count already equals
   the admitted maximum, append `TRANSITION_LIMIT_REACHED` without firing or
   invoking an owner. Settlement therefore wins at the exact limit.
5. For routing, fire through the canonical CPN firer and append
   `ROUTING_COMMITTED` before scheduling again.
6. For an effectful binding, derive the exact occurrence identity from the
   current verified history and marking, append one
   `EFFECTFUL_OCCURRENCE_SELECTED`, and resolve acknowledgement before any
   attempt work. Restart reuses this retained occurrence.
7. Require explicit attempt authorization, choose the next permitted attempt
   ordinal under the retained occurrence, materialize bounded inputs without an
   attempt identity, retain exact ordered witnesses, compute the acyclic
   pre-intent request commitment, derive the exact attempt identity, and then
   construct and validate the exact SDK intent.
8. Call owner `prepare`, which durably retains or observes the exact intent and
   returns the exact retained intent plus a closed durable owner disposition.
9. Append `EFFECTFUL_INTENT_LINKED`. Resolve `IDEMPOTENT`, `CONFLICT`, or
   `INDETERMINATE` by exact-head readback. Even confirmed retention returns
   waiting because readback cannot identify which caller created the fence.
10. Continue toward entry only when this call received direct `APPENDED` and the
    owner disposition is `NEWLY_REGISTERED_PRISTINE`. Every duplicate, prior
    claim, prior entry, prior outcome, or indeterminate disposition returns
    waiting with zero public starts.
11. Immediately evaluate the exact current application authorization through
    `StartAuthorizationAdmitter`. Only the exactly correlated `ADMITTED` result
    continues; stale, denied, missing, substituted, exceptional, or
    indeterminate results return waiting with zero public starts.
12. Call owner `start` once through the sole host boundary. The owner rechecks
    durable state and owner authority, enters or observes the operation,
    classifies its state, constructs one existing SDK outcome, and retains
    immutable owner evidence.
13. Revalidate the returned retained binding, intent, occurrence, attempt,
    outcome, and owner-reference correlation in Workflow. A separately
    authorized integration may also supply already-retained exact evidence to
    `WorkflowEffectfulOutcomeAdmission`, whose validation is pure and owner-free.
14. Construct the complete `EFFECTFUL_OUTCOME_LINKED` `HistoryEvent` in Workflow,
    append it through the generic repository, and resolve non-new or uncertain
    acknowledgement only by exact-head readback.
15. For `SUCCEEDED`, admit the declared result, fire the selected CPN
    transition, and append `EFFECTFUL_SUCCESS_COMMITTED` with the successor
    marking.
16. For every non-success owner outcome, leave the marking unchanged and return
    a paused result carrying the exact retained outcome identity and reference.
17. Repeat scheduling only after routing or a committed success.

There is no transaction spanning owner preparation, generic history, owner
entry, owner evidence, payload authority, and CPN state. Each boundary is made
explicit and every indeterminate acknowledgement stops progress until resolved.

## Crash and restart behavior

| Interruption point | Required restart behavior |
| --- | --- |
| before `RUN_ADMITTED` acknowledgement | exact generic readback; no owner access until resolved |
| after run or routing commit | verify and reconstruct the marking, then schedule normally |
| after occurrence selection but before attempt authorization | reuse the retained occurrence; do not derive a second occurrence |
| during input materialization or intent construction | no owner preparation or entry occurred; fail closed or retry only the pure materialization and commitment step under the same retained occurrence |
| after owner `prepare` but before intent-link acknowledgement | resolve the generic append by exact readback; preparation disposition alone never permits `start` |
| after direct intent link but before or during final authorization admission | do not reuse the preparation or prior grant result; restart treats the retained intent as an invocation fence and never calls `start` automatically |
| after final admission but before or during owner `start` | never reuse the admission result or call `start` again automatically; load retained evidence or stop for separately authorized owner reconciliation |
| after owner retained an outcome but before generic outcome link | return `WAITING_FOR_OWNER_EVIDENCE`; Workflow does not discover or classify the outcome, but a separately authorized integration may supply the exact retained records to the public pure-validation and complete-event admission service |
| after linked non-success | report the retained outcome; do not advance, redispatch, or create another attempt automatically |
| after linked success but before success commit | reload retained success, re-admit, refire deterministically, and append the successor commit without owner invocation |
| after success commit | reconstruct the successor marking and continue |
| after final marking but before settlement | classify and append exact settlement |
| after settlement | return the retained terminal observation without side effects |

A restart never generates a new occurrence or attempt identity for already
retained work. It never infers owner non-entry from the absence of a generic
outcome. It never treats process death, timeout, repository conflict, or lease
expiry as `KNOWN_NOT_APPLIED`.

Workflow makes no automatic recovery claim for owner evidence lacking a generic
outcome reference. A separately authorized integration must supply that evidence;
Workflow owns validation and generic history linkage. Once generic history
retains an exact outcome reference, replay may load and validate that referenced
record without invoking the owner.

## Replay

Effectful replay accepts:

- the exact caller-supplied compiler closure and admitted root plan;
- the complete verified generic history;
- exact owner-retained intent and outcome records loaded through the configured
  owner loader; and
- exact payload material required only for a retained successful CPN refiring,
  under the owner/application payload authority.

Replay repeats pure validation, success re-admission, scheduling verification,
and CPN refiring. It invokes no owner `prepare`, `start`, reconciliation,
cancellation, provider, storage mutation, or effect.

Replay is not `WorkflowPureReplay`. It does not fabricate pure Task steps,
translate an effectful outcome into a pure result, make Workflow the owner of
owner payloads, or claim owner-state validation beyond the retained record.

## Result families and error separation

The engine returns a closed technical coordination family distinct from
the five owner outcome values. Its settled variant retains exactly
`COMPLETED`, `QUIESCENT`, `DEADLOCKED`, or `TRANSITION_LIMIT_REACHED`, using the
same terminal-place and empty-marking semantics as current pure execution. The
family distinguishes:

- settled Workflow execution with that exact classification and transition
  count;
- progress committed through one routing or effectful success transition;
- paused execution with one exact retained non-success owner outcome;
- waiting for retained owner evidence or owner reconciliation;
- run-history conflict;
- repository indeterminacy;
- incompatibility or corruption; and
- technical error with no Workflow or owner-state claim.

The family does not rename or reduce owner outcomes. Repository conflict,
corruption, incompatibility, indeterminacy, and error never become
`FAILED_AFTER_APPLY`, `AMBIGUOUS`, or a Workflow failure.

## Automatic redispatch and later attempts

The existing generic predicate remains exact:

- `SUCCEEDED`, `FAILED_AFTER_APPLY`, and `AMBIGUOUS` block automatic replacement
  dispatch;
- `REJECTED_BEFORE_EFFECT` and `KNOWN_NOT_APPLIED` do not block that predicate;
  and
- none of the five outcomes authorizes another attempt.

The first implementation slice creates only attempt ordinal zero. Supporting a
higher attempt ordinal requires a separately reviewed owner policy, explicit
application authorization, and tests for stable owner start-key and retained
outcome interaction. Generic restart and replay never create it.

## Pure and child boundaries

`WorkflowPurePlan`, `WorkflowPureExecutor`, `WorkflowPureReplay`, pure Task
runtime ABCs, pure successful-step records, and durable pure design remain
unchanged and pure-only.

Child `Workflow` remains a separate plan and run boundary. The first effectful
executor rejects child plan bindings rather than calling the historical child
run coordinator or creating an implicit nested run.

A later mixed-route architecture may extract private common scheduling and CPN
advancement collaborators, but it must not merge pure `Firer` invocation,
effectful owner invocation, and child-run creation into one generic callable or
outcome bag.

## Persistence and payload boundaries

Generic history retains compact identities, marking evidence, outcome kind, and
opaque owner references. It contains no owner payload body, error body,
evidence body, path, URL, credential, capability, SQL record, registry object,
or mutable plan copy.

The owner journal remains authoritative for exact owner intent, outcome,
observation, partial-effect, ambiguity, and cancellation evidence. Payload
bodies remain under owner/application payload authority. Workflow validates
exact SDK payload contracts and correlation but does not become their durable
storage owner.

No concrete Workflow database is implied by nominal history records. A later
implementation checkpoint must separately choose and review any adapter. It may
privately compose existing concrete persistence primitives but must not expand
structural-typing debt or create a second owner attempt store.

## Sequential execution precondition

The first implementation supports one active caller per run. Compare-and-append
rejects stale writers but is not a lease. The architecture makes no global
exactly-once, multi-worker, failover, queue, or worker-ownership claim.

The owner host's stable start behavior and durable evidence remain required even
with one caller because response loss and process interruption can occur after
possible owner entry.

## Implementation checkpoints

The following checkpoints describe merged Workflow capabilities, not a sequence
of pending integration approvals.

### EEA-1 — identities, generic history records, and nominal ports

EEA-1 introduced deterministic occurrence and attempt identities, generic
history records using Mothership serialization, and nominal repository, loader,
and host ABCs. It did not select a storage backend.

### EEA-2 — plan admission and the single shared scheduler kernel

EEA-2 introduced exact effectful-plan admission and the shared private
scheduling kernel. Effectful plans reject pure and child bindings. The pure
executor remains pure-only.

### EEA-3 — effectful engine over a non-effecting fake host

EEA-3 introduced bounded routing and effectful execution, intent and outcome
linkage, success-only CPN advancement, restart, and pure retained replay.
Non-effecting tests cover interruptions and all five owner outcomes.

### EEA-4 — owner-neutral Workflow admission

Workflow added the three checks before public `start` (steps 9–12 above) and
`WorkflowEffectfulOutcomeAdmission` for evidence already retained by the owner.
Workflow validates correlations, constructs the complete history event, and
handles compare-and-append and exact-head readback. It neither discovers owner
evidence nor issues grants. Application composition supplies the concrete
repository and current-grant adapter; the owner rechecks state and authority at
entry.

## Superseded References pilot

[References PR #44](https://github.com/eragasa/projectkoios-references/pull/44)
reclassified the PDF-provision source, compiler selection, and pure runtime
admission as compatibility evidence. [Bootstrap PR #34](https://github.com/eragasa/projectkoios-bootstrap/pull/34)
closed `projectkoios.references.document.reference.intake.provide-pdf@1` to
implementation, wiring, joined conformance, effect authorization, and execution
(including synthetic effects). The [historical fixture](../projectkoios/workflow/effectful/compiler/runtime/owner/acceptance.md)
remains useful for compiler checks, not as a route to `ProvideReferencePdf.provide`.

The predecessor combined private PDF receipt and binding. A successor requires
two separately accepted contracts:

- References must define the neutral SourceAsset-link operation.
- Applications must define private receipt custody and opaque pre-effect intent
  lineage.

Neither the Draft resolution query nor a fixture identity, alias, filename,
citekey, title, or DOI resemblance establishes a link or selects an operation.
A new Bootstrap composition review must use the exact accepted contracts.
Implementation, joined conformance, independent review, and any prospective
effect authorization remain separate gates.

## Validation requirements

Every implementation checkpoint must include:

- independent literal identity, field, ordering, and outcome oracles;
- exact compiler binding and plan-membership substitution rejection;
- CPN marking as the sole scheduling truth;
- crash partitions before occurrence retention, before preparation, before
  link acknowledgement, after possible entry, after owner retention, and before
  success commit;
- exact-limit completion, quiescence, deadlock, cycle-bound exhaustion, and
  settlement replay validation;
- restart and replay with zero owner invocation;
- exact five-outcome replacement-dispatch assertions;
- owner authority, state classification, reconciliation, cancellation, and
  evidence inaccessible from Workflow-only tests;
- focused and full Workflow tests;
- Ruff and formatting;
- owner-configured service MyPy, strict MyPy for changed/new runtime modules and
  tests where applicable, strict standalone SDK MyPy, and a separately reported
  service-wide strict baseline comparison;
- source and wheel builds, isolated installation, generated-document checks,
  license checks, and `git diff --check`; and
- bounded evidence claims that exclude production readiness, owner adoption,
  release, deployment, and exactly-once operation.

## Non-goals

This architecture does not:

- provide a concrete repository, worker fleet, or operation-owner adapter;
- invoke the References or another owner effect;
- define canonical References selection or admission;
- implement Bootstrap configuration, UI, process lifecycle, or status transport;
- add another scheduler, coordinator, attempt store, outcome taxonomy, queue,
  lease, worker, or persistence service;
- infer owner state, authority, cancellation, reconciliation, or repair;
- support mixed pure/effectful plans or child Workflow execution in the first
  slice;
- change pure Workflow APIs as an incidental shortcut; or
- authorize commit, push, pull request, merge, release, deployment, publication,
  or adoption.

## Required cross-owner review

The original pre-EEA-1 review criteria below remain relevant to any new
integration. They do not constitute acceptance of an operation:

1. exact runtime identity ownership and unchanged transport;
2. separation of generic Workflow history from the owner attempt journal;
3. one scheduler and one marking;
4. intent-before-entry and outcome-validation-before-owner-append ordering;
5. no owner reinvocation after a committed intent link;
6. retained-record replay without `WorkflowPureReplay`;
7. owner-controlled authority, classification, reconciliation, cancellation,
   and domain evidence;
8. exact five-outcome replacement-dispatch semantics; and
9. the exclusions on implementation, effect execution, release, and adoption.

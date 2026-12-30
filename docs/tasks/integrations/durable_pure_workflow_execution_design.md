# Durable pure Workflow execution design

## Status and authority

**Status: current-contract documentation-only design review.**

| Item | Exact value |
| --- | --- |
| Current base | `8ec19745d4c2cb3ab56f918d98590bbc78ab4b99` |
| In-memory milestone | PR #22, pure Workflow execution Slice 1 |
| Current design branch | `work/durable-pure-workflow-execution-design` |
| Historical design source | `work/durable-pure-composite-slice-1-design` dirty overlay |
| Governing Mothership revision | `e04fd9a715f3cd8546186fec7fb07bbda41238b1` |
| Technical design outcome | `NO_BLOCKING_FINDINGS` for beginning DPE-1 only |

This review authorizes no implementation, commit, push, pull request, merge,
release, deployment, owner adoption, or worktree cleanup. Each implementation
checkpoint remains separately gated.

## Objective

Add an append-only durable boundary around the merged deterministic, in-memory
pure Workflow execution semantics so one run can:

- retain its exact compiler-emitted pure plan admission and initial CPN marking;
- retain every routing and pure Task marking revision;
- resume after process interruption without inventing a second scheduler;
- repeat only a pure owner request whose successful admission was not committed;
- replay committed progress without owner invocation or payload authority; and
- keep workflow outcomes distinct from repository conflict, incompatibility,
  corruption, indeterminacy, and storage error.

The CPN marking remains the sole scheduling truth. This design adds no fired
transition set, Task index, ready queue, lease, worker, host, or effect
coordinator.

## Historical design disposition

The historical durable overlay is evidence, not portable source. Its useful
invariants are retained, but the following current-contract corrections are
required.

| Historical proposal | Current disposition | Reason |
| --- | --- | --- |
| `WorkflowPureComposite*` types and paths | `REWRITE` | PR #22 established direct `execution.pure` ownership and retired “pure composite” terminology. |
| `WorkflowPureCompositeRun` closure | `REWRITE` | Current execution receives `WorkflowPurePlan`, `WorkflowRunIdentity`, and an initial `CpnMarking`; no such run record exists. |
| `TASK_SUCCEEDED` containing exact SDK request/result bytes | `REJECT` | Canonical durable history retains compact identities and payload references, not owner payload bodies. |
| Exact reconstruction of `WorkflowPureExecutionResult` after restart | `REJECT_AS_OVERCLAIM` | That in-memory result contains inline owner payload bytes. Durable owner-free replay cannot recreate it without violating the payload-body boundary. |
| Never reinvoke after an owner returned success | `NARROW` | A process-local return is not durable. Reinvocation is permitted only for the same retained pure request before a compact Task commit exists. |
| Event bound derived from static Task and routing counts | `REJECT` | Current CPNs may cycle. Bounds derive from the admitted run’s transition limit, not graph cardinality. |
| New runtime dependence on `AtomicRevisionStore` structural typing | `REJECT` | New runtime-enforced interfaces are nominal ABCs. The SQLite implementation may privately compose the existing concrete store. |
| HigherRank external topology as required acceptance | `DEFER` | External-owner or historical-fixture adoption is outside this Workflow-owned durability slice. |
| Foreground/effect durability reuse | `REJECT` | Pure execution remains separate from the existing effectful Task lifecycle. |

The original dirty worktree and immutable snapshot remain unchanged.

## Durable run admission

`RunHeader` is the first event payload. Its `RunHeaderDigest` covers:

1. caller-issued `WorkflowRunIdentity`;
2. `WorkflowExecutionPlanClosure.identity` and declared root plan identity;
3. compiler-emitted root plan identity and compiled CPN definition identity;
4. ordered terminal place names from `WorkflowPurePlan`;
5. exact initial marking identifier and canonical marking bytes digest;
6. marking representation profile identity;
7. configured maximum transition count; and
8. the private durable contract version.

The stream key is purpose-derived from the caller's run identifier. Reusing
that identifier with a changed closure, root, terminal policy, initial marking,
marking profile, or transition bound is a conflict.

The complete plan and deployment registries remain caller-supplied immutable
artifacts. The stream does not persist a mutable copy of the plan or a second
execution graph.

## Revision domains

Three orders remain explicit and distinct:

- `event_ordinal` advances for every appended event;
- `marking_revision` starts at zero and advances only after a successful CPN
  firing; and
- `task_step_ordinal` advances only after a committed pure Task firing.

Routing commits advance only the marking revision. A retained Task request
advances only the event ordinal. A Task commit advances the marking revision and
Task-step ordinal. Settlement advances only the event ordinal.

## Common event envelope and digest

Every variant is carried by one closed `RunEvent` envelope. It owns exactly:

- derived `EventDigest`;
- run identifier and `RunHeaderDigest`;
- event ordinal;
- predecessor event digest or explicit absence for `RUN_STARTED`;
- current marking revision after this event;
- committed Task-step count after this event;
- exact event-kind discriminant;
- one exact nominal variant payload; and
- durable contract version.

`RUN_STARTED` has ordinal zero, no predecessor, marking revision zero, and zero
committed Task steps. Every later event has an ordinal one greater than the
prior envelope, names the exact prior event digest, and follows the
revision-domain rules above. Every event after start repeats the same run
identifier and run-header digest.

The event digest is a domain-separated SHA-256 over the run identifier,
run-header digest, event ordinal, predecessor digest, marking revision,
committed Task-step count, discriminant, exact variant semantic mapping, and
contract version. The SQLite adapter requires exact agreement between:

- the purpose-derived run stream and `Revision.stream_identity`;
- the event digest and `Revision.revision_identity`;
- the envelope predecessor and `Revision.predecessor_revision_identity`;
- the durable event schema and `Revision.schema_identity`;
- the SHA-256 of the complete canonical event bytes and `Revision.content_identity`; and
- a globally unique purpose-prefixed store idempotency identity derived from
  the already run- and position-bound event digest.

Callers cannot supply an independent stream, predecessor, content, or
idempotency identity.

## Closed event vocabulary

The stream contains only these variants:

| Event | Marking effect | Required compact content |
| --- | --- | --- |
| `RUN_STARTED` | establishes revision `0` | durable run header and exact canonical initial marking |
| `ROUTING_COMMITTED` | `n -> n + 1` | selected binding state, selection and firing digests, successor marking identifier |
| `TASK_REQUESTED` | remains `n` | Task-step ordinal, implementation-binding identifier, exact occurrence context, SDK request digest, and ordered input metadata without payload bodies |
| `TASK_COMMITTED` | `n -> n + 1` | correlated request event digest, `FiringResultSummary` for success, `AdmittedTaskOutputs`, firing digest, successor marking identifier |
| `RUN_SETTLED` | remains `n` | exact `WorkflowPureResultKind`, optional failure code under existing result rules, final marking identifier, and optional `ExecutionFailureDetails` |

A `TASK_REQUESTED` event is the only valid pending state. It is followed by one
correlated `TASK_COMMITTED` or `RUN_SETTLED` event. A second pending request is
invalid. `RUN_SETTLED` is final.

`STEP_LIMIT_REACHED` remains a first-class `WorkflowPureResultKind`; durability
does not silently convert it into a repository error.

## Failure evidence boundary

`ExecutionFailureDetails` is a closed compact record required for
`FAILED` and `STEP_LIMIT_REACHED` settlement and prohibited for completed,
quiescent, or deadlocked settlement. It contains:

- one closed failure phase;
- the exact public failure code;
- pending request-event digest when failure follows a retained request;
- implementation-binding, occurrence, and attempt identifiers when applicable;
- SDK result digest, outcome, bounded reason/failure codes, and evidence
  metadata when an owner returned a nominal result;
- enablement, selection, or CPN firing failure digest when the failure arose
  from deterministic CPN processing;
- the compact admitted-success record and external output binding when they are
  required to reproduce a failed pure Task CPN firing; and
- bounded diagnostics that contain no exception text, payload body, path,
  credential, or ambient owner state.

Owner-free replay independently reproduces scheduling, transition-limit, and
CPN failure details. Input-authority exceptions, owner exceptions or nominal
non-success, and output-authority failures are integrity- and
correlation-checked durable assertions; replay does not claim to reproduce the
external failure. A phase-inapplicable field is prohibited rather than left
ambiguous.

## Payload and owner boundary

No event contains `WorkflowInlinePayload.payload` bytes. `PayloadMetadata`
retains only role, owner/type/schema/codec/representation identifiers,
media type, byte length, and SHA-256. Output and evidence bodies remain in the
owner-controlled artifact boundary and are represented by exact
`WorkflowDomainPayloadReference` values.

The SDK module `firing_metadata` owns the firing digest domains, field order,
validation of body-free metadata and limits. Both inline SDK records and
`TaskRequested` / `FiringResultSummary` use `FiringMetadataHasher`. The service
neither imports SDK-private validation helpers nor rebuilds SDK JSON. The
existing SDK root, firing and payload export inventories are unchanged.

Durable execution requires a nominal `WorkflowDurablePureTaskRuntime` extending
the in-memory `WorkflowPureTaskRuntime`. It adds two operations equivalent to:

```text
materialize_inputs_replay_safely(
    *, state, decision
) -> tuple[WorkflowInlinePayload, ...]

admit_success_idempotently(
    *, state, decision, request, result
) -> AdmittedTaskOutputs
```

The replay-safe materializer is side-effect-free and may be repeated for the
same immutable state and decision. `TASK_REQUESTED` retains an exact request
commitment: the SDK request digest, occurrence context, binding digest, firer
identifier and ordered input metadata, but not input bytes. Recovery invokes
the replay-safe materializer, reconstructs the SDK request from the returned
bytes, and requires exact metadata and request-digest equality before invoking
the owner. Unavailable or changed bytes fail closed without owner invocation.
Metadata alone cannot reconstruct bytes.

`AdmittedTaskOutputs` contains ordered output references,
ordered evidence references, and the external CPN output binding. Repeating the
same occurrence with the exact same outputs and evidence returns the exact same
record. Reusing an occurrence with changed bytes, metadata, roles, order, or
cardinality fails closed. `validate_payload_metadata()` checks positional
schema, media type, byte count and digest, not artifact location. Repeat
admission must compare the complete references, including their locators.

This slice does not claim a transaction spanning the payload authority and run
repository.

## Crash contract

The durable order for a Task transition is:

1. replay-safely materialize exact inputs and construct the SDK request and
   compact request commitment;
2. append `TASK_REQUESTED` and resolve any indeterminate acknowledgement;
3. invoke the compiler-bound pure owner `Firer`;
4. admit outputs and evidence idempotently through the durable runtime;
5. fire the selected CPN transition; and
6. append `TASK_COMMITTED` containing references and successor evidence.

Recovery behavior is closed:

| Interruption point | Recovery |
| --- | --- |
| before `RUN_STARTED` acknowledgement | exact readback; no owner invocation until resolved |
| after `RUN_STARTED` | verify and replay the initial marking, then continue |
| after a routing commit | refire and verify the retained route, then continue |
| after `TASK_REQUESTED` but before commit | rematerialize, verify the retained request commitment, then invoke the pure owner again |
| after owner return but before durable admission | rematerialize, verify, and reinvoke the same committed pure request |
| after durable payload admission but before `TASK_COMMITTED` | rematerialize and verify the request, reinvoke, and require exact idempotent admission |
| after `TASK_COMMITTED` | refire from retained references without owner, materialization, or payload-authority calls |
| after final marking but before settlement | classify the marking and append the exact settlement |
| after settlement | reconstruct the compact durable terminal observation without side effects |

The repeated owner call is permitted only because this route is pure and the
exact request commitment is retained before invocation. The bytes are
rematerialized and verified before every repeated call. No equivalent rule
applies to an effectful method.

## Repository boundary

`RunRepository` is a nominal ABC with exactly two semantic operations:

- `load(*, run_id) -> RunLoadResult`; and
- `append(*, event, expected_predecessor_digest) -> RunAppendResult`.

Load outcomes are `LOADED`, `ABSENT`, `INCOMPATIBLE`, `CORRUPT`,
`INDETERMINATE`, and `ERROR`. Append outcomes are `APPENDED`, `IDEMPOTENT`,
`CONFLICT`, `INDETERMINATE`, and `ERROR`.

`durable.repository` defines the ABC and its two immutable result types.
`RunLoadResult` has exactly `outcome` and `events`. `LOADED`
requires a nonempty tuple from `RUN_STARTED` through the observed head in
ascending order. All other outcomes require an empty tuple, even if the
adapter could decode part of a damaged stream. `RunAppendResult` has exactly
`outcome` and `event`. `APPENDED` and `IDEMPOTENT` require the exact proposed
event; all other outcomes require explicit null. Reject a prohibited event
before interpreting its fields or version. Both records use lowercase
outcome labels. Repository failures never become
`WorkflowPureResultKind.FAILED`.

The public operations check the requested SDK run identifier and the expected
predecessor `EventDigest` (`None` only for admission). A proposal inconsistent
with its own predecessor is invalid before storage; a different stored head is
a conflict. Adapters implement the protected `_load` and `_append` hooks, not
the checked entry points. Neither operation retries or performs implicit
readback. Load results check structural links, counters, pending-request
correlation, transition limits and settlement position. Scheduler failures
can still occur at exhaustion. The executor's `unsupported_scheduling_decision`
fallback requires remaining budget even though it uses selection evidence.
Only later replay can establish that scheduling and CPN firing were correct.

`durable.sqlite_repository.SQLiteRunRepository` privately composes the exact
concrete `SQLiteAtomicRevisionStore`. The new durable executor and repository
interfaces do not depend on the existing `AtomicRevisionStore` protocol. The
store's `max_payload_bytes` sets the codec's inclusive limit. The default
store accepts 1 MiB; configure 64 MiB for the full version-one profile.
Larger capacities are rejected before opening the database.

The version-one SQLite coordinates are:

- Stream: `projectkoios.workflow.durable-pure.run:1:` followed by the
  `RecordHasher` digest for domain suffix `run-stream:1` and the sole state
  field `run_identity` containing the caller's run identifier. A changed
  admission therefore targets the same stream.
- Revision and predecessor: the bare event and predecessor digests, with
  an absent predecessor only for the first revision.
- Schema: `projectkoios.workflow.durable-pure.event:1`.
- Content: lowercase SHA-256 of the complete canonical event bytes.
- Global idempotency key: `projectkoios.workflow.durable-pure.append:1:`
  followed by the bare event digest.

Append encodes locally and submits one compare-and-append. It checks the
returned stream, key and entire acknowledged revision. An exact historical
repeat is idempotent even after the head advances; it never rewinds the head.
Acknowledgement does not certify a valid prefix. Load selects the head once,
then follows only explicit predecessors checked against decoded envelopes.
Ordinals must decrease by one on each backward step. The complete sequence is
validated in forward order before any events are returned.

The concrete store's `read_with_idempotency_key(*, request)` returns the
ordinary `RevisionReadResult` and the key from the same checksum-verified row.
Only `FOUND` carries a key. The repository must independently compare it with
the key derived from the event digest. The shared `read()` contract and the
SQLite format are unchanged.

A latest read reports `ABSENT` only when the stream has neither a head nor
revisions. A missing head with retained revisions, or a head with no matching
revision in that stream, yields `CORRUPT`. Commits reject either condition
with `ERROR` before acknowledging a retry or accepting a new root. Explicit
historical reads select a revision independently of the head; a missing
required predecessor is corruption at the repository boundary.

The repository first applies the absolute hard cap implied by the current
`100000` transition maximum: no stream may exceed `200002` events. After
reaching and decoding `RUN_STARTED`, it applies the tighter admitted-run bound
of `2 * maximum_transition_count + 2`: one start, at most request-plus-commit
for every fired transition, and one settlement. Cycles therefore remain bounded
without trusting an oldest-event field before the predecessor chain is read and
without using static graph cardinality as execution state.

An indeterminate append is resolved only by exact identity readback. A conflict
requires reload and complete prefix verification. Neither authorizes blind
retry, changed append, or owner invocation.

## Canonical event representation

Every new concrete represented DPE-1 record subclasses Mothership
`BaseTypedRecord`, calls `super().__post_init__()` exactly once, and reconstructs
through public `from_mapping()`. This includes the run header, payload
metadata, request and result summaries, failure details, variant payloads,
event envelope, admitted outputs, repository load/append results, and durable
action results. Closed enums, services, ABCs and nominal digest wrappers are
not represented records. `EventDigest` and `RunHeaderDigest` each require
exactly 64 lowercase hexadecimal characters.

Python names distinguish caller identifiers (`run_id`), versioned content
identifiers (`compiled_plan_id`) and bare digests (`request_digest`). These
names do not change version 1 keys such as `run_identity`, `plan_identity`,
`request_identity`, `failure_witness` or `identity`. The package-private
`RecordHasher` hashes each record's `_digest_fields()` under its existing
purpose label. `_mapping()` remains the Mothership serialization hook.

The package-private `durable._codec.RunEventCodec` transports one event, not
an entire stream. It adds no framing to the canonical typed JSON bytes. The
64 MiB default ceiling includes the terminal newline. A smaller positive
`maximum_event_bytes` tightens both directions to match a store's capacity.

Before recursive JSON decoding, the codec limits each document to 16 nested
containers (root included), 65,536 entries per array or object and 1,048,576
structural units overall. Each container opening and each comma outside a
string consumes one unit. This charges one unit per member of every nonempty
container and one for each empty container, bounding even a dense collection
of short arrays. The same scan applies independently to `initial_marking_json`
after unescaping and before the marking decoder runs. The marking profile's
16 MiB ceiling and all tighter field-specific limits still apply.

The private event codec:

- uses exact discriminants and exact per-variant fields;
- rejects unknown fields, duplicate keys, noncanonical JSON, invalid UTF-8,
  excessive counts, depth, or bytes;
- encodes the initial marking through the existing canonical marking profile;
- reconstructs CPN bindings through exact nominal value constructors;
- re-encodes decoded events and requires byte equality;
- derives the event digest from a domain-separated canonical preimage;
- retains no filesystem path, credential, registry object, callable, or owner
  payload body; and
- uses an explicit maximum event size no greater than 64 MiB, with the concrete
  revision store configured to admit the same bound.

The plan’s existing execution-profile identity is the compatibility authority.
Unsupported marking or CPN profile identities return `INCOMPATIBLE`; they are
not upgraded silently.

## Fold and replay invariants

Before resume or replay, the complete prefix must prove:

1. contiguous event ordinals and exact predecessor event identities;
2. one exact run header and no changed admission under the run identity;
3. exact marking and Task-step revision rules;
4. deterministic scheduling from the reconstructed marking;
5. retained routing selection and CPN firing equality;
6. exact Task implementation-binding, occurrence, attempt, request-context,
   and run correlation;
7. positional output/evidence metadata and payload-reference correlation by
   schema, media type, SHA-256, and byte size;
8. exact external-output binding and CPN refiring equality;
9. no Task commit without its one pending request;
10. no second scheduler, fired-transition set, queue, or Task index; and
11. settlement consistent with the current marking and the phase-specific
    failure boundary: deterministic failures are reproduced, while
    external failures are integrity- and correlation-checked without a false
    reproduction claim.

Durable replay invokes no owner `Firer`, input materializer, output authority,
network, or mutable registry. It returns a compact durable observation, not a
fabricated `WorkflowPureExecutionResult` containing unavailable inline payload
bytes. This bounded replay verifies structural request/result commitments,
references, scheduling, and CPN refiring; it does not claim complete owner
payload semantic replay. A later outer verifier may resolve immutable payload
references under the existing persistence-and-replay contract.

## Durable action results

`start`, `resume`, and `replay` remain explicit operations with visible loops.
No `_run`, `_fire_run`, or `fire_run` helper is introduced.

They return one closed family:

| Variant | Meaning |
| --- | --- |
| `WorkflowDurablePureSettled` | verified stream head, revisions, compact committed steps, and exact result kind/failure code |
| `WorkflowDurablePureInProgress` | verified nonterminal prefix and optional pending request; replay performs no work |
| `WorkflowDurablePureConflict` | changed run closure or stale expected head |
| `WorkflowDurablePureIndeterminate` | unresolved read/append acknowledgement; no workflow-state claim |
| `WorkflowDurablePureError` | incompatible, corrupt, codec, or storage failure; no workflow-failure claim |

The merged in-memory executor and replay APIs remain unchanged.

## Sequential execution precondition

This slice supports one active caller per run. Compare-and-append detects stale
writers, but there is no lease capable of proving that an idempotently observed
pending request has no live invoker. Multi-process exactly-once invocation,
claims, leases, queues, and worker ownership remain later work.

## Implementation checkpoints

### DPE-1 — records, digests, codec, and repository ABC

Add only durable typed records, compact metadata, event variants and envelope,
canonical codec, nominal repository ABC, closed repository result records, and
owner-mirrored focused tests. DPE-1 tests cover record invariants, digest
preimages, public `from_mapping()` reconstruction, canonical byte equality,
closed discriminants, missing/unknown/duplicate fields, Boolean/integer
confusion, unsupported versions, malformed bindings and markings, and
count/depth/byte limits. No SQLite adapter and no owner invocation.

### DPE-2 — SQLite semantic repository

Add the bounded predecessor-chain adapter over the exact concrete
`SQLiteAtomicRevisionStore` and its focused repository tests. Prove append,
exact idempotency, global idempotency collision rejection, stale-head conflict,
reopen, rollback, corruption, incompatible schemas/profiles, indeterminate
acknowledgement readback, absolute and header-specific event-count bounds, and
exact envelope-to-`Revision` correlation. No owner invocation.

### DPE-3 — durable executor and recovery

Add the durable runtime ABC, replay-safe input materialization, idempotent
success admission, explicit `start`/`resume`/`replay`, compact state folding,
routing and Task commits, and owner-mirrored focused crash/recovery tests. Keep
all live and replay loops visible.

### DPE-4 — closure validation

Run full service and SDK tests, strict changed-scope MyPy, Ruff, source/wheel
builds, wheel ownership and license checks, isolated Python 3.14 installation,
standalone SDK sdist tests, diff validation, and independent read-only review.

Each checkpoint requires separate commit and publication authorization.

## Required verification

Verification must include:

- same run identity with changed plan, terminal places, initial marking, profile,
  or transition bound conflicts;
- revision zero retained before owner invocation;
- routing-only and Task marking revision advancement;
- cyclic execution bounded by the admitted transition limit;
- pending request recovery with replay-safe rematerialization and the exact same
  input metadata, occurrence, attempt, binding, firer, and SDK request
  digest, with mismatch failing before owner invocation;
- output and evidence reference substitutions rejected at equal cardinality;
- committed-step restart with no owner, input materialization, or output
  admission;
- terminal owner-free replay;
- exact-limit completion classified before exhaustion;
- workflow failure separated from repository outcomes;
- append rollback and indeterminate readback;
- tampered event, predecessor, binding, marking, reference, result kind, and
  failure code rejection;
- architecture enforcement for nominal ABCs, compiler-only plan provenance, one
  scheduler, direct `execution.pure` naming, and absence of retired imports; and
- bounded evidence claims that do not imply owner adoption, effects, durable
  multi-worker safety, production readiness, release, or deployment.

## Explicit exclusions

This design does not add effectful methods, child Workflow execution, retries,
compensation, parallel firing, claims, leases, queues, daemons, remote workers,
HTTP APIs, owner codecs, scientific validation, external-owner adoption, SDK
version changes, package relocation, release, deployment, or cleanup of any
historical branch or worktree.

## Design review conclusion

The historical durable overlay contains useful crash-window and event-ordering
ideas, but cannot be implemented directly. The current design removes retired
names and contracts, prohibits owner payload bodies in Workflow history, uses
transition-limit bounds that remain valid for cyclic CPNs, preserves nominal
runtime interfaces, and states the weaker but honest pure-reinvocation contract.

`ReviewOutcome: NO_BLOCKING_FINDINGS` for beginning DPE-1 after separate
implementation authorization.

# Durable pure Workflow execution design

## Status and authority

**Status: DPE-4 local closure validation.** DPE-1 through DPE-3E and the
subsequent boundary corrections are local checkpoints. All pure callers
must supply the selected descriptor to `Firer.fire()`. This supersedes the
optional-keyword proposal without changing stored histories. See the
[verification results](#local-verification-results) for scope and limitations.

| Item | Exact value |
| --- | --- |
| Implementation verified by DPE-4 | `338aa0997c2cbd28616b064ba1c9f0caf5ef1414` |
| Crash and restart verification (DPE-3E) | `c93859059013a5f6a982269dfc6f5c6df7658083` |
| Durable execution (DPE-3D) | `2b553c7644b0484c365b506f5a8fbe476740e5ad` |
| DPE-3D design base (DPE-3C) | `1c33c3b51bbe7efd4bbd3874ebd28a2cf4a90049` |
| DPE-3A review base | `0ef6c253e37c214da85ed720435625ae1d84778c` |
| Original design base | `8ec19745d4c2cb3ab56f918d98590bbc78ab4b99` |
| In-memory milestone | PR #22, pure Workflow execution Slice 1 |
| Original design branch | `work/durable-pure-workflow-execution-design` |
| Historical design source | `work/durable-pure-composite-slice-1-design` dirty overlay |
| Governing Mothership revision | `e04fd9a715f3cd8546186fec7fb07bbda41238b1` |
| Original design outcome | `NO_BLOCKING_FINDINGS` for beginning DPE-1 only |

Local verification does not authorize integration, publication, deployment,
owner adoption or worktree cleanup. Each checkpoint remains separately gated.

## Objective

Add an append-only durable boundary around the merged deterministic, in-memory
pure Workflow execution semantics so one run can:

- retain its exact compiler-emitted pure plan admission and initial CPN marking;
- retain every routing and pure Task marking revision;
- resume after process interruption without inventing a second scheduler;
- repeat only the exact pure request still pending at the verified run head;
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

The historical overlay is not an implementation dependency.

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

In addition to the event ordinal, a routing commit advances the marking
revision and a Task commit advances both the marking revision and Task count.
A request or settlement advances neither counter.

## Compact state and shared execution semantics

`RunState` is an immutable, in-process view of the last verified marking, not
a new wire record or a replacement for `WorkflowPureExecutionState`. It
contains the run identifier, reconstructed `CpnMarking`, marking revision and
ordered compact steps. Each step pairs a
verified `TaskRequested` with its `TaskCommitted` and their event digests.
The next Task ordinal is the number of committed steps. The marking revision
counts all successful firings, including routes, and consumes the header's
transition budget. Never count requests or infer progress from graph size.

Keep the header, observed head (ordinal and digest), optional pending request
and optional settlement **outside** this predecessor view. Appending a request
must not change the state supplied to its materializer on recovery. Advance
live state only after confirming the exact commit; discard speculative CPN
successors on any unconfirmed write. A fold of the same history must produce
the same state without retained inline inputs, outputs or evidence.

The in-memory state requires one full `WorkflowPureTaskStep` per ordinal.
Neither an empty step tuple after a Task nor a fabricated SDK request/result
is a valid adapter. Preserve the existing in-memory entry points and their
exact type checks. In DPE-3B, both in-memory and durable execution and replay
use the following shared **instance methods** owned by `execution.pure`:

| Proposed owner and method | Responsibility |
| --- | --- |
| `scheduler.SequentialCpnScheduler.decide_for_marking()` | Use the existing scheduling kernel with the plan and marking. `SequentialCpnScheduler.execute()` delegates after checking the in-memory state. |
| `records.WorkflowPurePlan.classify_settled_marking()` | Apply the plan's terminal policy only after empty selection. `WorkflowPurePlan.classify_settled_state()` delegates with the checked marking. |
| `correlation.TaskInvocationCorrelator.transition_binding()` | Derive the SDK transition binding from the plan and selected Task decision. |
| `correlation.TaskInvocationCorrelator.occurrence_context()` | Use the plan, run ID, marking, marking revision, next Task ordinal and decision. Preserve all digest inputs and `attempt_ordinal = 0`. |
| `firing.PureTransitionFirer.fire_selected()` | Build one `CpnFiringInput` from the plan, marking and decision evidence, then delegate to `CpnTransitionFirer.execute()`. Use an empty external binding for routing and the admitted binding for a Task. |

Move the shared derivation and firing logic out of `_correlation` and
`_advancement`, not into free functions or a second implementation. Keep any
in-memory state adaptation inside `execution.pure`. Durable callers import
only the non-private owners above, never `_scheduling`, `_correlation` or
`_advancement`. Shared operations do not depend on durable records.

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
`TaskRequested` / `FiringResultSummary` use `FiringMetadataHasher` for digests
and `FiringMetadataValidator` for payload metadata and result codes. The service
neither imports SDK-private validation helpers nor rebuilds SDK JSON. The
existing SDK root, firing and payload export inventories are unchanged.

### Live runtime and input recovery

`DurableTaskRuntime` is a nominal ABC extending `WorkflowPureTaskRuntime`.
The durable path uses the compiler binding and SDK `Firer`, not the inherited
`materialize_inputs` or `admit_outputs` methods that require inline history.
`DurableTaskRuntime` declares three abstract instance methods. `RunExecutor`
calls them on the runtime selected by the compiler binding. Where present,
`state` is the immutable predecessor `RunState` and `decision` is the exact
scheduled `WorkflowPureTaskDecision`.

| Abstract instance method | Called by | Returns |
| --- | --- | --- |
| `DurableTaskRuntime.materialize_inputs_replay_safely(*, state, decision)` | `RunExecutor.start()` or `RunExecutor.resume()` before constructing the SDK request | `tuple[WorkflowInlinePayload, ...]` |
| `DurableTaskRuntime.lookup_admission(*, run_id, pending_request)` | `RunExecutor.resume()` only, after matching a retained request and before reinvocation | `AdmissionLookup` |
| `DurableTaskRuntime.admit_success_idempotently(*, state, decision, request, result)` | `RunExecutor.start()` or `RunExecutor.resume()` after a correlated owner success | `AdmittedTaskOutputs` |

These are not module-level helpers. `RunReplay` has no runtime dependency.
Before creating a run or continuing an unfinished one, `RunExecutor._deployments()`
checks unique and exact runtime coverage against the compiler bindings. Require
real ABC inheritance, but do not equate it or `callable()` with a usable port.
For every selected adapter, capture all three bound operations in the table.
Without invoking them, verify that each is a synchronous instance method bound
to that adapter and accepts the complete call shown, using exactly those
keywords and no other arguments. Check the actual callable, not just the ABC,
a wrapped function or an advertised signature. Reject coroutine and generator
methods, missing keywords, positional-only substitutes, additional required
arguments and any binding that cannot be verified. This checks the call shape,
not the behavior or return value of the method.

Retain those checked bound methods in the action's `ValidatedTaskDeployment` and use
them without resolving replacements on the adapter. In particular, preflight
does not perform a lookup; only `RunExecutor.resume()` may call the captured
lookup after matching the pending request. Capture each nominal SDK `Firer`
once per action, require the inherited checked template and compare its
complete descriptor with the compiler binding. A failed preflight returns
`DEPLOYMENT` before any proposal, materialization, lookup, owner invocation or
admission write. It is not an input failure or authority outcome. An identical
`start()` and observation of a settled run bypass deployment entirely.

Materialization is side-effect-free and repeatable for the same predecessor
and decision. Validate the exact inline tuple and descriptor contracts,
construct the SDK request, then project it with `TaskRequested.from_request()`.
The two failure boundaries differ:

| Point | Required behavior |
| --- | --- |
| Before any request for this occurrence | A definite materialization failure proposes `FAILED` with `INPUT` / `input_materialization_error` and the derived Task correlation, **without** a request-event digest. No invocation. |
| While resuming a verified pending request | Rebuild and compare the **entire** compact request: ordinal, implementation binding, context including occurrence and attempt, transition binding, firer, ordered input metadata and SDK request digest. Unavailable, invalid or changed inputs return a nonsettling action error. Leave the request pending; no append, admission or invocation. |

`INPUT` prohibits a request-event digest. A failure after `TASK_REQUESTED`
requires that digest. Do not invent a post-request `INPUT` settlement, label a
materialization problem an owner exception, or allocate a new attempt.

### Durable success admission

The payload authority, not an executor cache, must retain a successful
admission across restart. Recovery must use the same durable authority and
retention scope as the original attempt. The key is `(run_id, occurrence_id)`,
not the result digest: a changed result must find the original record.
Bind the exact `TaskRequested` (including attempt), `FiringResultSummary` and
`AdmittedTaskOutputs` together before acknowledging admission. The authority
must atomically retain the first admission or compare against it; never
replace it on disagreement.

`RunExecutor.resume()` passes the run ID and matched `TaskRequested` to
`DurableTaskRuntime.lookup_admission()` **before** reinvocation. A repeated
owner call might fail instead of returning success. In that case,
`DurableTaskRuntime.admit_success_idempotently()` would never run and could
not detect an earlier admission. The read-only lookup returns an
`AdmissionLookup` with one of these `AdmissionLookupOutcome` values:

| Outcome | Evidence and permitted action |
| --- | --- |
| `ABSENT` | The authority guarantees that no earlier admission for this occurrence succeeded and none can still commit. No receipt. Invoke the exact pure request once. |
| `FOUND` | Require the original compact request, correlated success summary and full admission. Validate them before invocation. Only the same success and exact repeated admission may proceed. |
| `INDETERMINATE` | Admission history is uncertain or an earlier write may still commit. No receipt. Return indeterminate without invocation or append. |
| `ERROR` | Invalid lookup or inconsistent receipt evidence. Return an action error without invocation or append. |

On return from the authority, `AdmissionLookup.checked_copy()` checks the
exact envelope and reconstructs the full `FOUND` receipt, including nested
records and derived digests. Compare the reconstructed evidence with the
original and use only the checked copy. A malformed response means `RECOVERY`,
not permission to invoke. Only an explicit `ABSENT` without a receipt or a
validated `FOUND` for this run, request, descriptor and transition permits
invocation. A lost lookup response remains indeterminate.

An empty read is not proof of `ABSENT`. The guarantee covers **all** earlier
admission attempts for that key, including writes whose responses were lost.
If the authority cannot establish continuity across restart or cannot rule out
a delayed commit, `DurableTaskRuntime.lookup_admission()` must report
`INDETERMINATE`. Leave `TASK_REQUESTED` pending. Do not poll, invoke the
owner, attempt admission again or append a settlement in that call.

After `FOUND`, compare the repeated result before calling admission again.
A changed result or an owner exception contradicting the prior success returns
a nonsettling error, not a replacement settlement. The lookup cannot replace
the authority's atomic comparison. A receipt alone never advances the marking
or substitutes for `TASK_COMMITTED`.

Compare ordered output **and** evidence groups, including roles, cardinality,
metadata and byte commitments, the complete references including payload and
artifact locators, and the exact external CPN binding. The method
`AdmittedTaskOutputs.validate_payload_metadata()` checks positional schema,
media type, byte count and digest only. It cannot distinguish two locations
for identical bytes. The authority must return the
original admission on an exact repeat, not allocate fresh references.

On both fresh and repeated success, reconstruct the exact `AdmittedTaskOutputs`
response and compare it with the original before using its references or
binding. Missing fields, failed reconstruction or contradictory evidence
return `RECOVERY` without changing the pending prefix. This differs from
losing the response, which leaves admission indeterminate.

Use distinct nominal failure signals for a definite refusal, a conflicting
receipt and an unconfirmed admission. A refusal permits an `OUTPUT` /
`output_admission_error` settlement proposal only if no admission succeeded
and neither that attempt nor any earlier attempt can still commit.
A conflict returns a nonsettling action error. An unconfirmed admission,
including a lost response, returns indeterminate. Never infer a refusal from
an unclassified exception. There is no transaction across the payload authority
and run repository, no new event kind and no receipt in the SQLite schema.

### Mandatory descriptor-bound SDK firing

**Why the check belongs in the SDK.** `Firer.fire()` reads `self.descriptor`
after the executor's preflight. The request carries a
firer ID, not the complete implementation, contracts and bounds. A subsequent
read can therefore select different bounds or a different implementation
under the same ID. A getter exception can also look like an owner exception
when no owner was called. Another caller-side read cannot close either gap.

**One required keyword on the existing template.** The signature in
`projectkoios.workflow.sdk.firing` is:

```python
class Firer(ABC):
    def fire(
        self,
        *,
        request: WorkflowFiringRequest,
        expected_descriptor: WorkflowFirerDescriptor,
    ) -> WorkflowFiringResult: ...
```

The request-only Python API is removed. Omission raises `TypeError` at
argument binding. `None` is not a descriptor and raises `Firer.DeploymentError`
before reading the live declaration. Existing owners still implement only
`descriptor` and `_fire(*, request)`. Keep `fire` non-overridable. There is
no alternate dispatcher or compatibility mode.

`WorkflowPureExecutor.execute()` captures each checked firer at preflight and
passes the descriptor from the scheduled implementation binding on every
call. `ExperimentalWorkflowPureActionInvocationService.execute()` selects the
firer at the validated manifest position of the plan's output mapping
descriptor and passes that plan-selected declaration. Neither uses a second
runtime lookup to supply its expectation. A dispatch-time deployment fault is
a configuration error in memory and a worker rejection for the experimental
service, never a raised owner exception.

**Durable call site.** `PreparedTaskInvocation.execute_and_commit()` is the only durable caller. It
must take `selected` from `decision.implementation_binding.firer_descriptor`
and require its exact `WorkflowFirerDescriptor` type before the call. Never
pass `None`, a runtime-derived expectation or just a firer ID. Call
`Firer.fire(self=captured_firer, request=request, expected_descriptor=selected)`
on the same instance captured at deployment. This uses the checked class
template even if an instance attribute shadows `fire`. Do not call `_fire`
from Workflow, substitute a wrapper owner, or patch the descriptor. Remove
the redundant coordinator read immediately before dispatch; retain deployment
preflight. The call is allowed only after a fresh request acknowledgement or
verified pending recovery with `ABSENT` or a validated `FOUND` receipt.

**SDK responsibilities.** `Firer.fire()` owns three disjoint stages:

1. **Before invocation:** require exact request and expected descriptor types.
   Read `self.descriptor` **once inside the template**. Require the exact
   descriptor type and full value equality with the expectation, including
   firer and implementation IDs, ordered input, output and evidence contracts,
   all bounds and SDK contract version. Accept a separately constructed equal
   value. Validate the request against this same immutable descriptor. Resolve
   the implementation hook once on this owner. Before calling it, verify it
   is bound to that instance and accepts `request=` with no other arguments.
   An unavailable, noncallable, incompatible or unverifiable hook is a
   deployment fault, not evidence that the owner ran. This check concerns
   only the declared SDK hook, not Task authoring or discovery.
2. **Invocation:** call that checked hook exactly once with the original
   request. Only an exception from this call is an invocation failure. Never
   retry to diagnose an error or inspect exception text or traceback frames.
3. **After return:** validate the exact supported variant, complete correlation,
   payload contracts and bounds against the **same** local descriptor.
   Recompute the result digest from the returned fields for every variant;
   require the exact SDK digest type and value. Never repair an invalid result
   or reread the property for validation. Return only an existing checked
   `WorkflowFiringResult`. The single-read rule concerns SDK validation, not
   arbitrary code inside the owner; a matching declaration does not attest to
   the implementation's behavior.

**Failure ownership.** `Firer` owns three nominal `Exception` subclasses,
not new result variants or module exports. The SDK wraps
ordinary exceptions at the stage that raised them, including a getter or hook
raising an exception of a different stage's type. Classify by the enclosing
stage, never by the inner exception's type. Use the base `Firer`'s error
classes, not attributes of the adapter or subclass. Keep messages bounded and
constant. Do not catch process-control `BaseException`s as workflow failures.

| Source | SDK signal | `PreparedTaskInvocation.execute_and_commit()` decision |
| --- | --- | --- |
| Descriptor read, comparison, request check or hook preparation fails | `Firer.DeploymentError` | `DEPLOYMENT`; zero owner calls. |
| Checked owner hook raises | `Firer.InvocationError` | Fresh request or definitive `ABSENT`: propose linked `INVOCATION` / `owner_invocation_error`. After `FOUND`: `RECOVERY`, never replace the prior success. |
| Hook returns an unsupported, uncorrelated or out-of-contract response | `Firer.InvalidResultError` | `RECOVERY`; do not admit or settle. |
| Validated response cannot be compacted or contradicts the plan or prior receipt | No SDK error; durable validation fails | `RECOVERY`; do not admit or settle. |
| Unexpected, unclassified call exception | No recognized SDK signal | Nonsettling `RECOVERY`; never infer an owner exception. |

`DEPLOYMENT` and `RECOVERY` here are `ErrorObservation` reasons. They
leave the request pending, with no subsequent append, admission write, CPN
firing or advance. No exception object, text or traceback enters an observation
or event. A checked nominal rejection or failure is a **return**, not an
exception. The prior-admission rules still govern all three nominal variants.

**Compatibility boundary.** The required keyword and stage-specific errors
change the Python call contract, not the wire format. Preserve the SDK root,
firing and payload `__all__` inventories, abstract obligations, public records,
canonical bytes, digest preimages and replay of retained histories. Existing
clients must migrate; do not infer the selection from the live owner.

`RunExecutor._deployments()` must check that the installed SDK's base `Firer`
requires the keyword and provides all three error classes together. Absent or
unverifiable support means `DEPLOYMENT` before creating or continuing a run.
Do not infer support from the unchanged wire version, probe by invoking an
owner, or fall back to request-only firing. Keep the check local to live
preflight: importing replay or reading a settled run must not require the new
errors. No SDK release or version decision is made here.

## Crash contract

For a newly selected Task with remaining budget and no pending request:

1. replay-safely materialize exact inputs and construct the SDK request and
   compact request commitment;
2. append `TASK_REQUESTED` against the verified head; only a fresh `APPENDED`
   continues directly to invocation in this call;
3. use descriptor-bound `Firer.fire()` for that request; a pre-dispatch
   configuration fault stops without invoking the owner;
4. for a correlated success, admit outputs and evidence idempotently;
5. check the admitted references and transition, then fire the selected CPN
   transition without publishing its successor; and
6. append `TASK_COMMITTED` with references and successor evidence, or the
   applicable correlated `RUN_SETTLED` on a definite failure. Confirm the
   append before advancing or reporting settlement.

For a fresh request, or on recovery only after definitive `ABSENT`, propose a
linked `INVOCATION` settlement only for `Firer.InvocationError`, or an `OWNER`
settlement for a checked nominal rejection or failure.
Preserve the nominal result summary when present. A binding for another
transition cannot fire. A definite `output_binding_transition_mismatch`
uses `OUTPUT`; an actual CPN firing failure uses `TASK_FIRING` with the
admitted binding, success summary and firing digest needed for refiring.
These proposals preserve the predecessor marking and Task count.

After interruption, `resume` first verifies the **entire current prefix**.
Only its final event can authorize continuation. The following rows describe
that explicit recovery call, not automatic retries in the interrupted call:

| Interruption point | Recovery |
| --- | --- |
| before `RUN_STARTED` acknowledgement | read back the admission; only an explicit `start` can create a missing run |
| after `RUN_STARTED` | verify and replay the initial marking, then continue |
| after a routing commit | refire and verify the retained route, then continue |
| after `TASK_REQUESTED` but before invocation | rematerialize, match the entire request and check admission before calling the pure owner |
| after owner return but before durable admission | the same pending-request checks apply; a process-local return proves nothing durable |
| after a lost admission response while the write could still commit | return indeterminate with the request pending; no invocation, new admission or append |
| after durable payload admission but before `TASK_COMMITTED` | verify the pending request, find the prior admission, reinvoke and require exact success and admission equality |
| after `TASK_COMMITTED` | refire using the retained external binding; no owner, materialization or payload-authority calls for this step |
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
with its own predecessor is invalid before storage. For a new proposal, a
different stored head is a conflict; an exact historical retry is distinct.
Adapters implement the protected `_load` and `_append` hooks, not the checked
entry points. Hand them a detached run identifier or a reconstructed proposal
and its predecessor. Keep the journal's original proposal out of the hook so
that changing an echoed event cannot also change the comparison target.
If the proposal cannot be reconstructed, return `ERROR` before storage.
Recheck the returned partition and reconstruct each retained event with
the bounded event codec, comparing the detached event to the
original. A malformed load cannot establish a replay prefix (`CORRUPT`);
a malformed acknowledgement cannot authorize live work (`STORAGE`). Neither
operation retries or performs implicit readback. Load results check structural
links, counters, pending-request correlation, transition limits and
settlement position. Scheduler failures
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
  `DurableRecordHasher` digest for domain suffix `run-stream:1` and the sole state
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
revisions. A missing head with retained revisions, a dangling head, or a
head with a retained same-stream successor yields `CORRUPT`. Commits reject
all three with `ERROR` inside the transaction before checking receipts or
writing a revision. This detects a rewound pointer, not arbitrary historical
forks. Explicit historical reads are independent of the head; a missing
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

Every concrete represented durable record subclasses Mothership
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
`DurableRecordHasher` hashes each record's `_digest_fields()` under its existing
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

`LOADED` proves a structural prefix, not a valid execution. `RunHistorySnapshot`
binds one checked load to its repository and run ID. It is not a lease.
`RunReplay` owns one forward fold used by replay, resume and acknowledgement
readback. `FiringContractValidator` checks compact requests and results against
the selected descriptor without loading a Task implementation. Check
all events before exposing progress or accessing a live runtime. A semantic
contradiction is a corrupt-history action error, never a newly appended
workflow failure. Do not return a verified leading fragment on a later error.

1. **Admission.** Match the caller's exact `WorkflowPurePlan` and run ID.
   Rebuild `RunHeader.from_plan()` using the retained initial marking and
   transition bound; validate the complete marking against the compiled
   definition, not just its name. Compare the full header and digest. For
   `start`, also compare caller-supplied initial marking and bound. Distinguish
   changed caller admission (conflict) from inconsistent retained evidence
   (corruption) and an unsupported profile (incompatibility).
2. **Decision.** Schedule from the reconstructed marking, including at the
   exact transition limit. First handle a scheduling failure or an empty
   selection. Only a selected transition at exhaustion implies
   `STEP_LIMIT_REACHED`. Otherwise require the event appropriate to that
   decision. A pending request retains that decision until answered; it does
   not consume another selection or unit of budget.
3. **Route.** Compare selected binding and selection digest, refire, and
   compare firing digest and successor marking identifier. Carry the actual
   reconstructed marking forward and advance only the marking revision.
4. **Request.** Require a Task decision, no pending request, exact next Task
   ordinal and compiler binding. Derive the full SDK context, transition
   binding and firer from that decision. Compare them and the SDK request
   digest over the retained input metadata. Check even a final unanswered
   request; never rematerialize during the fold.
5. **Task commit.** Require the immediately pending request digest, correlated
   SDK success and positional reference checks. Convert the retained external
   binding with `to_binding()`, require the selected transition and refire
   with the original decision. Compare firing digest and successor identifier,
   advance both counters, retain the compact pair and clear the request.
6. **Settlement.** Require the unchanged current marking identifier and no
   later event. Recompute completed/quiescent/deadlocked from an empty
   selection and terminal policy. Reject a `COMPLETED` claim for a quiescent
   marking or an enabled Task even if every digest is internally consistent.
   Reproduce scheduler, limit and firing failures with their exact applicable
   codes and digests. For failed Task firing, refire using the retained
   success and admitted binding. For external assertions, verify the selected
   Task, phase, request link where required, nominal outcome, codes and
   correlation without reproducing the external action. No pending request
   may be closed by an unrelated settlement.

### Descriptor checks without invocation

A valid SDK digest proves what was recorded, not that the compiler-selected
`WorkflowFirerDescriptor` permits it. Apply the same metadata checks before
recording a live request and when folding retained requests and every nominal
result, including failures. Use the immutable plan descriptor, not a runtime
lookup or `Firer.fire()` as a validator:

- Require every input and successful output contract exactly once in declared
  order. Evidence is an ordered subset of its own contracts. Reject duplicate,
  unknown or out-of-order roles and outputs on non-success.
- For each role compare owner, payload type, schema, codec, representation and
  media type; enforce its byte limit. Check descriptor counts, input and output
  byte bounds, input total, combined output/evidence total and reason/failure
  code count in addition to SDK hard limits.
- Use SDK-owned digests and `FiringResultSummary.validate_request_correlation()`.
  Match the checked `Firer` behavior with independent fixtures; do not import
  private SDK validators or add a second serialization format.

Durable replay invokes no owner `Firer`, input materializer, output authority,
network, or mutable registry. It returns a compact durable observation, not a
fabricated `WorkflowPureExecutionResult` containing unavailable inline payload
bytes. This bounded replay verifies structural request/result commitments,
references, scheduling, and CPN refiring; it does not claim complete owner
payload semantic replay. A later outer verifier may resolve immutable payload
references under the existing persistence-and-replay contract.

## Durable action results

`RunExecutor.start`, `RunExecutor.resume` and `RunReplay.replay` are explicit
operations with visible loops. Share single-decision logic, not a hidden
`_run`, `_fire_run` or `fire_run` loop. `RunReplay` accepts no live runtime.
`RunSettled` names the stored payload; the following **action results** describe
what an operation can establish about the run:

| Variant | Meaning |
| --- | --- |
| `SettledObservation` | verified head, revisions, compact steps and exact retained result kind/failure code |
| `InProgressObservation` | verified prefix without a settlement, including its head, counters and optional pending request |
| `ConflictObservation` | changed admission, competing proposal or stale expected head |
| `IndeterminateObservation` | unresolved read, append or external admission; no workflow-state claim |
| `ErrorObservation` | bounded reason for absence, incompatibility, corruption, storage/codec, deployment or recovery error; no workflow-failure claim |

Only the first two carry verified progress. A terminal marking without
`RUN_SETTLED` is still in progress. Only a confirmed settlement may report a
`WorkflowPureResultKind`, including `FAILED`. Keep the merged in-memory
executor and replay APIs unchanged.

### Entry and load decisions

All operations use the supplied plan and `run_id`. `start` also takes the
initial marking and maximum transition count. `resume` and `replay` use the
retained marking and budget, never current executor defaults. Load first:

| `LoadOutcome` | `start` | `resume` | `replay` |
| --- | --- | --- | --- |
| `ABSENT` | Validate admission and propose `RUN_STARTED` with no predecessor. | Error: run absent. | Error: run absent. |
| `LOADED` | Compare admission and fold. Return the observation; an identical start is not a resume. | Fold first. Return a retained settlement, otherwise continue from the verified head. | Fold and return the observation. Never append, even for an apparently final marking. |
| `INCOMPATIBLE` / `CORRUPT` / `ERROR` | Return error with the distinct cause. | Same. | Same. |
| `INDETERMINATE` | Return indeterminate. | Same. | Same. |

On a live continuation, a pending head permits only recovery of that exact
request. With no pending request, schedule the next decision, including
classification before exhaustion. Retained commits never trigger another
invocation. A changed admission returns conflict without executing either plan.

### Append and readback decisions

Submit one exact proposal against the verified predecessor. Apply this table
to **every** event, including admission, failed settlement and successful
settlement. A readback means one explicit `load(run_id=...)` through the run
repository, not a raw revision lookup, another append or a polling loop.

| `AppendOutcome` | Action in the current call |
| --- | --- |
| `APPENDED` | Check the exact acknowledgement. Advance the verified prefix by that one locally checked event. Continue the live loop, invoke for a fresh request, or return the confirmed settlement as appropriate. |
| `IDEMPOTENT` | Read back and verify. The receipt may be historical. Require the exact event at its ordinal; return the observation of the **actual head**, not the acknowledged event. |
| `CONFLICT` | Reload and verify any matching-admission prefix. Return conflict, not permission to continue from the winner. Never propose a replacement. |
| `INDETERMINATE` | Read back and verify. Only an exact retained proposal resolves the append positively. Return the actual head observation on that match. |
| `ERROR` | Return an action error. Do not advance, settle, retry or infer that the proposal was retained. |

For readback, compare the verified predecessor prefix and the complete proposed
`RunEvent` (including ordinal, predecessor, payload and digest) at its position,
not just a matching key or head digest. A later head is allowed. A missing or
different event after `IDEMPOTENT`, or disappearance of a previously verified
prefix, contradicts retained history: return error. After `INDETERMINATE`, a
verified different successor is a conflict; an unchanged predecessor or absent
initial admission leaves the proposal unconfirmed: return indeterminate.
`ABSENT` after a conflicting initial admission remains a conflict (for example,
a global key collision). A different admission on a competing initial write
is a conflict; a changed or truncated previously verified prefix is corruption.
On any readback, an indeterminate load stays
indeterminate; a corrupt, incompatible or failed load returns the corresponding
error. Never treat a failed verification as a usable prefix.

Every readback branch ends the current call, even when the request is exactly
the current head. Only a subsequent explicit `resume` may then perform live
work. In particular, neither a historical request receipt nor locating that
request beneath a Task commit can authorize another invocation.

## Sequential execution precondition

This slice supports one active caller per run. Compare-and-append detects stale
writers, but there is no lease capable of proving that an idempotently observed
pending request has no live invoker. Stopping the caller does not cancel a
write already submitted to the payload authority. A single active caller is
therefore not proof of admission absence. Multi-process exactly-once
invocation, claims, leases, queues, and worker ownership remain later work.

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

| Checkpoint | Deliverable and boundary |
| --- | --- |
| DPE-3A | This design correction only. No implementation or change to stored formats. |
| DPE-3B | `RunState` and shared marking-based decisions, classification, correlation and firing. Prove parity with in-memory semantics, including after a committed Task. |
| DPE-3C | `RunReplay`, compact observations and semantic checks over the complete prefix. No live runtime, invocation, payload-authority access or writes. |
| DPE-3D | `DurableTaskRuntime` and explicit `RunExecutor.start` / `resume`, including descriptor-bound SDK firing, admission, checked append/readback and pending recovery. Synthetic runtimes only. |
| DPE-3E | Crash and fault verification across the live and replay boundaries, including restart with independently retained admission evidence. |

Each implementation checkpoint requires separate authorization. The DPE-3D
change to the pure Python firing API does not authorize changes to version-one
event bytes, digest preimages, the repository ABC or SQLite schema.

### DPE-4 — closure validation

Run full service and SDK tests, strict changed-scope MyPy, Ruff, source/wheel
builds, wheel ownership and license checks, isolated Python 3.14 installation,
standalone SDK sdist tests, diff validation, and independent read-only review.

Each checkpoint requires separate commit and publication authorization.

#### Local verification results

The following software checks cover `ed084454bd3095ef287a08e0d0ad215e35bf0c4f`
through `338aa0997c2cbd28616b064ba1c9f0caf5ef1414` on macOS arm64 with Python
3.14.6, SQLite 3.53.4 and the pinned Mothership revision above. Counts overlap;
the focused and installed runs are not additional source-suite cases.

| Check | Result |
| --- | --- |
| Source tests (pytest 9.1.1) | 1,203 service and 419 SDK passed; 590 durable and architecture tests also passed with warnings treated as errors. |
| Static checks | Ruff 0.16.8 lint and format passed on 511 files. MyPy 2.3.1 passed configured scopes (149 service, 219 SDK) and strict checks on all 106 added or modified Python files (98 service, 8 SDK). |
| Patch and test layout | `git diff --check` passed. Bootstrap checked 59 applicable service and 4 applicable SDK test paths over the full range. |
| Packaging | Built both source distributions and wheels offline from an archive of the verified commit. Checked Apache-2.0 licenses, dependency metadata and disjoint wheel contents against source (151 service and 120 SDK files including typing markers). |
| Clean wheel installation | Installed both wheels with the exact core revision in an isolated Python 3.14 environment. `uv pip check`, isolated imports and byte checks for five golden events passed. All 581 durable tests passed with warnings treated as errors in a separate wheel-only test environment without either source tree. |
| Standalone SDK | Installed the extracted SDK source distribution in a third environment without the service. All 419 tests passed using the original Git repository only for the historical source check. |

`uv lock --check` passed offline with uv 0.11.25. The full CI workspace sync
with all extras could not finish: the offline cache lacked the locked Ruff
0.16.8 wheel. Source checks used the existing read-only environment with that
exact version. Isolated installs used lock-constrained dependencies, not an
all-extras sync. These results do not establish a clean hosted CI run.

Crash tests use real SQLite transactions and synthetic Task and admission
implementations. They do not demonstrate physical power-loss durability,
production authority continuity, or safe concurrent execution.

## Required verification

Verification must include:

- same run ID with different supported admission inputs conflicts; unsupported
  retained profiles are incompatible, not a changed caller admission;
- revision zero retained before owner invocation;
- reject missing and null descriptor arguments before owner interaction;
  exercise success, rejection, failure and stage errors through the real SDK
  template with synthetic owners. Check every local caller supplies the
  independently selected declaration. Preserve non-overridability, exports,
  historical serialization vectors and golden event bytes;
- exercise absent `start()` and pending `resume()` with a missing or
  noncallable operation and with callable but incompatible overrides: omit
  `decision` on materialization, require an extra lookup argument, and make
  admission positional-only. Include asynchronous and unverifiable methods
  and a wrapper whose advertised signature hides an incompatible call.
  Require `DEPLOYMENT`, unchanged absence or exact pending history, no
  proposals and zero operational calls. Verify that a valid deployment uses
  the captured operations even if later attribute reads would substitute
  them. An identical start and a settled resume must not consult deployment;
- reject an unsupported SDK before any live work. For fresh dispatch and
  pending `ABSENT` and `FOUND`, change the descriptor
  **between preflight and SDK dispatch**. Exercise getter failure, wrong type,
  changed ID, same-ID implementation, ordered contracts and bound changes.
  Require `DEPLOYMENT`, zero hook calls, no admission write and no append
  beyond the pending request. A new equal descriptor must pass. Count SDK
  reads independently of owner reads and trap a result-time reread. Replace
  the candidate's third-read fault injection when the redundant read is
  removed: assert the deployment-to-dispatch change, not a stale read index;
- distinguish the same exception raised by a getter and by a hook, including
  a misleading SDK error raised by either. Check missing or misbound hooks,
  genuine owner exceptions, wrong result type, correlation and bounds, and
  compact projection errors against the stage table. Assert exact call counts,
  preserved prior receipts and no raw exception details in retained evidence;
- routing-only and Task marking revision advancement;
- cyclic execution bounded by the admitted transition limit;
- pending request recovery with replay-safe rematerialization and the exact same
  input metadata, occurrence, attempt, binding, firer, and SDK request
  digest, with mismatch failing before owner invocation;
- unavailable or changed pending inputs leave the exact prefix unchanged,
  while a definite pre-request input failure has no request link;
- restart after payload admission with a fresh runtime and the same durable
  authority: exact repeat, changed success, changed outcome, ambiguous receipt,
  and equal-content locator or binding substitution; no replacement admission;
- lose an admission response and hold the original write open across restart.
  With no receipt visible and the repeated owner configured to reject or
  raise, require `INDETERMINATE`, zero owner calls, zero new admission writes
  and an unchanged pending prefix. Release the delayed commit: the next
  explicit resume must see `FOUND`, never a contradictory failure settlement.
  As a control, a definitive rollback of all attempts permits `ABSENT`;
- committed-step restart with no owner, input materialization or output
  admission for that step; verify a subsequent distinct Task's ordinal,
  occurrence and marking against the in-memory path;
- owner-free replay of every prefix cut, including a pending request and a
  final marking before settlement. Assert zero runtime, authority and write
  calls, not just a matching result;
- structurally valid, re-digested contradictions: false completion with an
  enabled Task or quiescent marking, incorrect CPN evidence, an undeclared
  input, missing output, reordered evidence or excessive result codes;
- exact-limit completion classified before exhaustion;
- workflow failure separated from repository outcomes;
- every load and append outcome above, including rollback, lost confirmation
  before and after commit, a historical request below a completed Task,
  conflicting successors and failed readback. Check exact call counts,
  unchanged retained rows and no implicit retry or invocation on readback;
- tampered event, predecessor, binding, marking, reference, result kind, and
  failure code rejection;
- extend the architecture checks into `execution/pure/durable/`, not only
  top-level pure modules: nominal ABCs, compiler-only plan provenance, one
  scheduler, explicit loops, private ownership and owner-free replay; and
- bounded evidence claims that do not imply owner adoption, effects, durable
  multi-worker safety, production readiness, release, or deployment.

## Explicit exclusions

This design does not add effectful methods, child Workflow execution, automatic
retries, compensation, parallel firing, claims, leases, queues, daemons,
remote workers, HTTP APIs, owner codecs, scientific validation, external-owner
adoption, SDK version changes, package relocation, release, deployment, or
cleanup of any historical branch or worktree.

## Historical DPE-3A scope

DPE-3A separated compact state from inline history, pending recovery from
initial input failure, semantic replay from structural loading, and a receipt
from permission to invoke. That design checkpoint defined requirements;
the DPE-4 results above describe the checks run on the implementation.

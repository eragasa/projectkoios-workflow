# Child Workflow run creation for a workflow-backed Task

## Objective

Extend the durable child Workflow run intent foundation with effect-free records for one
preallocated child Workflow run, distinct parent Task attempts, and closed
creation observations. The safety property is narrow: retry or uncertainty must
never silently allocate a different child or authorize automatic duplicate
creation.

This slice remains Workflow-owned and consumer-neutral. It imports no
Simulations or KSD package and derives no Task boundary, retry meaning, campaign
semantics, or provenance from either consumer's repository layout.

## Implemented bounded slice

The current experimental runtime provides:

- exact revalidation of a retained child Workflow run intent permit against the durable
  intent revision before preparing a creation operation;
- a distinct child Workflow run creation attempt identity related to the parent
  Task-attempt identity, retained intent, stable occurrence idempotency identity,
  permit,
  child Workflow definition, child execution plan, and a preallocated child Workflow run
  identity whose nominal domain is distinct from the parent run;
- a distinct child Workflow run creation-request identity that remains stable
  across the initial
  operation and all reconciliation attempts;
- exactly one stable initial-creation operation identity per parent run and Task
  occurrence, independent of retry attempt and recoverable from the exact
  retained permit without ambient latest selection;
- conflict rather than another permit when the Task attempt, child Workflow run, route,
  or other initial record content drifts under that operation identity;
- read-only reconciliation records that use distinct Task-attempt identities
  while reusing the original child Workflow run, definition, plan, and occurrence-level
  idempotency identity;
- closed observation states for exact-child-found, absent, conflict,
  indeterminate, and error;
- structural admission rules that reject a claimed exact child whose run,
  definition, or plan differs from the prepared target and reject a claimed
  conflict that exactly matches that target;
- one immutable observation stream per creation/reconciliation attempt, so an
  indeterminate observation cannot be overwritten as success or absence;
- strict canonical attempt and observation codecs, exact explicit-revision
  reads, atomic compare-and-append persistence, corruption closure, and compact
  state that contains no owner payload, free-form durable diagnostics, or
  provider authority; and
- nominal repository and non-overridable service boundaries.

The attempt record is preparation evidence only. It does not prove that a child
Workflow run creation call occurred. The subsequent
[creation coordination foundation](workflow_backed_task_child_workflow_run_creation_coordination_foundation.md)
adds a durable dispatch, creator/observer ports, and an explicit relation from
the preallocated child Workflow run role to the actual Workflow run identity;
it does not change the meaning of this record. The observation record in this
slice remains structurally admitted evidence and cannot advance the parent or
authorize owner/provider work.

## Retry and ambiguity rules

Initial creation and reconciliation are separate operation kinds:

1. initial creation has one occurrence-stable operation identity;
2. an exact repeat is idempotent;
3. changed initial content is a conflict and exposes no retained attempt;
4. an indeterminate initial observation remains immutable;
5. a later Task attempt may prepare reconciliation only after the exact initial
   attempt is loaded; and
6. reconciliation copies the original child target and never allocates or
   dispatches another child.

The occurrence-level child Workflow run intent idempotency identity remains
unchanged across
all these records. Recurrence requires a new Task occurrence, intent, and
initial operation.

## Authority and semantic exclusions

No record in this slice—including the stable child Workflow run
creation-request identity—grants
calculator execution, staging, provider access, artifact publication,
scientific acceptance, or owner effect authority. Exact
child-found means only that the asserted Workflow run, definition, and plan
match the prepared target. It does not mean the child started, terminated,
succeeded, converged, produced admissible exports, or satisfied owner policy.

The generic example contracts in tests are illustrative. A future Simulations
adapter must use its exact QE/VASP contracts and bounds. A future KSD adapter
must use a prospective KSD-owned descriptor and may not infer meaning from
historical campaign directories or legacy `NestedWorkflow*` records.

## Deferred slices

The following remain unimplemented:

1. a production child Workflow runtime/registry adapter and owner-reviewed authority
   binding for the subsequently implemented experimental coordinator ports;
2. child lifecycle and operational terminal-outcome reconstruction;
3. declared export candidates, owner semantic admission, and atomic parent
   delivery;
4. cancellation request, delivery, acknowledgement, process termination,
   reconciliation, and containment evidence;
5. operational child-tree quiescence; and
6. complete replay across intent, creation, child lifecycle, and parent
   delivery.

Parent and child commits remain separate. This foundation promises no cross-run
transaction, nested transaction, exactly-once external effect, or global
quiescence.

## Consumer boundary assessment

Simulations reported no blocking consumer-boundary finding and confirmed that
its future adapter still requires an explicit relation to owner-supplied
definition/topology plus authoritative QE/VASP observation and export admission.
KSD reported no blocking finding for the stated generic boundary while
explicitly declining to represent that response as an independent review of the
local implementation, SDK adoption, historical-campaign interpretation, or
legacy-retirement approval.

Both consumers confirmed that dedicated child-role identities must be related
explicitly to actual child Workflow runtime identities rather than cast or relabeled.
Neither consumer requested a repository change.

## Validation

Focused verification covers permit forgery rejection, exact initial retention,
idempotent replay, changed-attempt and changed-child conflict, recurrence,
reconciliation target reuse, canonical decoding, exact and conflicting
observation admission, immutable indeterminate evidence, store exceptions,
corruption, nominal identities, and compact-state privacy.

Passing tests do not establish a production child Workflow run creator,
source-authoritative observation adapter, terminal delivery, owner semantics,
calculator safety, cancellation,
containment, or release readiness.

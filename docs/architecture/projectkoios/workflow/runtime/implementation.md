# `projectkoios.workflow.runtime` implementation

> **Status: provisional architecture iteration 2.**

## Responsibility

Retain append-only history, exact identity chains, atomic predecessor
coordination, and closed uncertainty outcomes while separating three Task
execution routes:

1. pure atomic Task execution through an SDK `Firer` and atomic CPN commit;
2. effectful atomic Task execution through durable dispatch, observation,
   reconciliation, and cancellation records; and
3. workflow-backed Task execution through a distinct correlated child Workflow
   run and explicit terminal delivery.

Every state change is immutable evidence. The restricted SNAKES adapter reconstructs only ephemeral in-memory nets; canonical markings and query tables are derived durable projections owned by Workflow. Authoritative replay rehydrates exact definitions, plans, bindings, Task references, invocations, occurrences, attempts, results, child correlations, evidence, and markings without invoking an owner or repeating an effect. Missing or corrupt required evidence fails closed; replay never repairs history from current defaults.

The [development-cycle runtime](development/) uses the same occurrence and effect boundaries for architecture, exploratory implementation, technical review, production slices, and refactoring. Review routing is executable CPN state; it is not a hidden phase state machine beside the net.

The implemented experimental pure-action chain is the candidate executor for
route 1. Its existing names and bytes remain compatible. Pure owner
re-execution is a separate verification operation and never mutates the
original run.

Route 2 remains behind the effectful-integration gate. Retry creates a new
attempt; ambiguity prevents automatic redispatch; cancellation is nonterminal
until observed and reconciled.

For route 3, the implemented bounded foundation durably retains exact
child Workflow run intent before creation and returns an orchestration permit only
for committed or exact-idempotent retention. The idempotency identity binds one
Task occurrence and intentionally excludes retry attempt; changed intent under
the same occurrence conflicts, while recurrence requires a new occurrence. The
intent closes a separately compiled child definition and plan plus explicit
owner-value and evidence export declarations without retaining owner payloads.

The follow-on creation/reconciliation foundation revalidates the permit,
preallocates one exact child Workflow run identity, relates distinct Task attempts, makes
changed initial creation records conflict, and retains one immutable closed
observation per attempt. Reconciliation reuses the original target and does not
authorize automatic duplicate creation.

The bounded creation-coordination foundation adds immutable dispatch and
source-correlated evidence contracts plus nominal creator and registry-observer
ports. Its execution coordinator retains the exact dispatch before invoking the
creator. A retained dispatch with missing evidence requires reconciliation and
never causes creator reinvocation. Reconciliation invokes only the read-only
registry observer against the original target. Successful evidence explicitly
relates dedicated child-role identities to actual core runtime identities.
Workflow supplies no production owner creator or registry adapter in this slice.

Later slices must supply an owner-authorized production adapter, reconstruct
child lifecycle, and accept only an explicitly supported terminal delivery. Child
ambiguity, cancellation, containment uncertainty, or operational nonquiescence
cannot be relabeled as runtime success or owner scientific acceptance. Parent
and child commits remain separate and replayable; no cross-run transaction is
inferred.

Simulations' QE/VASP Task split is owner evidence for route-compatible provider
specialization, not authorization to move backend resources into runtime.
`ksdft2effmass/experiments/` is owner evidence for pure Task composition and
workflow-backed Tasks, not authorization to persist numerical payload bodies.

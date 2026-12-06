# Child Workflow run intent for a workflow-backed Task

## Objective

Establish the first Workflow-owned runtime contract for a workflow-backed Task
without copying either consumer's legacy nested-workflow records. The first
implemented safety property is narrow: the represented structural intent and
one stable idempotency key must be durable before any child Workflow run
creation effect can begin. The current record lacks admitted child-input
bindings and therefore is not yet a complete exact intent or SDK contract.

This foundation is independent of KSD migration progress. Simulations supplies
the natural child-route owner shape, Ingestion supplies the structurally
independent no-child-route constraint, and KSD may supply optional provisional
use-case evidence. None defines the generic API, and Workflow imports no owner.

## Cross-owner requirements

The workflow-backed Task route must preserve all of the following:

- parent Workflow run, Task definition, Task instance, Task invocation, Task
  occurrence, retry attempt, child Workflow definition, child execution plan,
  child Workflow run, and owner correlation are distinct nominal identity
  domains;
- a retry under one Task occurrence reuses the same child Workflow run intent
  idempotency identity, while cyclic or repeated execution creates a new
  occurrence and a new idempotency identity;
- durable intent grants only permission to attempt Workflow orchestration. It
  grants no calculator execution, staging, provider, artifact-publication, or
  scientific authority;
- child lifecycle and outcome remain separate from parent lifecycle and owner
  scientific acceptance;
- child creation requires bounded role-named admitted input references, while
  parent admission uses explicit child export declarations and keeps owner
  values separate from evidence;
- ambiguous creation or outcome fails closed and never causes automatic
  duplicate child Workflow run creation or external-effect replay;
- cancellation distinguishes request, delivery, acknowledgement, observed
  process termination, reconciliation, and containment uncertainty;
- parent and child commits remain separate. No cross-run transaction, global
  quiescence, or exactly-once external effect is inferred; and
- payloads, artifacts, codecs, observations, convergence, scientific policy,
  and provider mechanics remain owner-side.

Historical KSD campaigns are discovery inputs only. KSD adoption must author a
prospective descriptor or adapter with traceable mapping to observed retained
artifacts. Directory layout, old bytes, or legacy `NestedWorkflow*` records do
not define Task boundaries or the Workflow API.

## Implemented bounded slice

The current experimental slice provides:

- nominal identities for Task definition, instance, invocation, occurrence,
  retry attempt, child Workflow definition, child execution plan,
  workflow-backed Task binding, child Workflow run intent, idempotency, and the
  retained-intent permit;
- an immutable workflow-backed Task binding to a separately compiled child
  Workflow definition and execution plan;
- explicit bounded export declarations whose kinds distinguish owner values
  from evidence while treating owner contract identities as opaque;
- an immutable child Workflow run intent that closes parent run/state, Task
  correlation, child subject, workflow-backed Task binding, and opaque owner
  correlations across the fields currently represented;
- no child-input declaration or occurrence-specific admitted input binding;
  owner correlation identities are not inputs, so this omission blocks SDK
  promotion and generic owner adoption;
- idempotency derived only from parent run and Task occurrence, deliberately
  excluding invocation, retry attempt, route, and mutable observations so any
  same-occurrence intent drift conflicts;
- a strict closed canonical JSON codec with exact identity reconstruction and
  byte-exact re-encoding;
- a nominal child Workflow run intent repository ABC and non-overridable
  service;
- an adapter over the existing opaque atomic revision store; and
- verification evidence for initial retention, exact idempotent replay,
  same-key drift conflict, distinct recurrence, absence, foreign schemas,
  closed store uncertainty and exceptions, corruption detection, and absence
  of owner payload/provider fields from SQLite.

A successful retention returns `ExperimentalWorkflowChildRunCreationPermit`. The
permit proves only exact durable intent retention. No component in this slice
accepts that permit to create a child Workflow run or invoke any effect. The
attempt identity is intentionally absent from the occurrence-level intent and
stable key. The follow-on
[creation/reconciliation foundation](workflow_backed_task_child_workflow_run_creation_reconciliation_foundation.md)
relates each attempt to the retained intent and permit without changing that
key.

## Deferred lifecycle slices

The following remain unimplemented and must not be inferred from intent
retention:

1. bounded role-named child-input declarations and occurrence-specific admitted
   input references, with owner bytes and provider objects kept outside Workflow;
2. a production child Workflow runtime/registry adapter and owner-reviewed
   nominal authority/provenance binding for revised narrow coordinator ports;
3. distinct child Workflow run and net-instance lifecycle correlation;
4. child Workflow run lifecycle and operational terminal-outcome records;
5. strict export candidate validation plus owner semantic-admission evidence;
6. atomic parent delivery and CPN advancement;
7. cancellation delivery, acknowledgement, termination observation,
   reconciliation, and containment;
8. child-tree operational quiescence, kept separate from owner convergence,
   acceptance, publication, and campaign completion; and
9. owner-independent reconstruction of the complete parent/child lifecycle.

No public Task or Workflow class is added to standalone SDK `0.1.0a1`. The
records remain experimental and promotion-blocked until the generic contract is
closed and the applicable owners reassess it. Owner adapters remain separately
gated.

## Validation

The focused software-verification suite proves nominal separation, export
value/evidence separation, direct-self-target rejection, retry/recurrence
idempotency, strict canonical and malformed-input decoding, nominal repository
enforcement, durable retention, idempotent replay, conflict closure,
recurrence, absence, foreign-schema and uncertain-store closure, corruption,
and compact-state privacy. Passing tests do not establish owner
scientific validation, calculator execution safety, effect exactly-once
behavior, terminal delivery, cancellation, or release readiness.

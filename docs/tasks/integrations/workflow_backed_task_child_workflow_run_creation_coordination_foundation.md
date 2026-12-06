# Child Workflow run coordination for a workflow-backed Task

## Objective

Add the first effectful Workflow-owned workflow-backed Task coordinator after
retained structural child Workflow run intent and initial creation preparation.
The current intent still lacks admitted child-input bindings and is not an SDK
contract. The coordinator must retain a dispatch
claim before invoking a creator, must never invoke that creator again after an
ambiguous durable claim, and must reconcile only by observing the exact original
child target.

This is an experimental Workflow runtime surface. It is not part of the
standalone `projectkoios-workflow-sdk==0.1.0a1` API.

## Implemented bounded slice

The slice separates contracts by responsibility:

- `projectkoios.workflow.runtime.child_workflow_run_coordination` owns immutable
  dispatch, explicit runtime-relation, authoritative evidence, closed status,
  codec, creator, registry-observer, and repository contracts;
- `projectkoios.workflow.persistence.child_workflow_run_coordination` owns atomic
  dispatch/evidence retention over the opaque revision store; and
- `projectkoios.workflow.execution.child_workflow_run_coordination` owns the
  coordinator that crosses the durable-runtime and external-effect boundaries.

One dispatch durably binds the occurrence-stable creation request to the exact
retained intent and permit, initial attempt and operation, creator authority,
parent run and child subject, preallocated child Workflow run role identity,
child Workflow-definition role identity, and child execution plan. Dispatch retention
precedes creator invocation.

Creator and registry observer are nominal ABC ports. Their public template
methods are non-overridable and validate exact correlation before accepting
returned evidence. Creator evidence and registry evidence have distinct source
kinds. A registry observer cannot report that it created a child Workflow run,
and
reconciliation never calls the creator.

Successful or exact-existing evidence carries an explicit runtime relation. The
relation maps the dedicated preallocated child Workflow run and child Workflow
definition role
identities to actual core `WorkflowRunIdentity` and
`WorkflowDefinitionIdentity` values. It rejects reuse of the parent run as the
actual child and does not cast, relabel, or silently substitute either identity
domain.

Dispatch and evidence use strict canonical JSON, exact explicit-revision reads,
content-digest validation, immutable initial revisions, and operation-specific
idempotency identities. Compact records exclude owner payloads, artifacts,
paths, credentials, executables, provider objects, scientific results, and
free-form durable diagnostics.

## Crash and ambiguity behavior

The coordinator has three critical closed behaviors:

1. if dispatch retention is not known to have succeeded, no creator is invoked;
2. if an identical dispatch already exists but no evidence exists, the result is
   `reconciliation_required` and the creator is not invoked; and
3. if the creator raises after dispatch, immutable `indeterminate` creator
   evidence is retained and a retry does not invoke the creator again.

A later Task attempt may prepare reconciliation against the stable creation
request. The coordinator loads the exact original dispatch and calls only the
registry observer. Observer failure becomes immutable `error` evidence for that
reconciliation attempt. Repeating the same reconciliation attempt loads its
existing evidence and does not observe again; if preparation survived but no
evidence exists, the same read-only observation is resumed without invoking the
creator.

These rules provide at-most-one creator invocation through one intact
coordinator history. They do not claim exactly-once external creation. Storage
loss, an untrusted port implementation, or a crash before an indeterminate
result can be retained still requires operator-visible reconciliation; none
licenses automatic duplicate creation.

## Authority boundaries

Creator authority means only that the configured child Workflow run creation
port may attempt the exact dispatch. Registry-observer authority means only that
the configured source may report structural registry evidence for that
dispatch. The current experimental ports use one generic external-reference
identity type for both roles and do not retain sufficient adapter-deployment or
registry-snapshot provenance; distinct nominal authority identities and exact
source bindings are required before SDK promotion or production use. Neither
authority grants calculator execution, provider access, staging, publication,
scientific acceptance, export admission, or owner-policy authority.

`created` and `exact_existing` establish only a structural relation between the
prepared target and an actual Workflow runtime identity. They do not establish
that the child started, completed, succeeded scientifically, produced admissible
exports, or may advance the parent.

No concrete Simulations, KSD, scheduler, or child-registry adapter is supplied by
this slice. An owner integration must provide the creator and an authoritative
registry observer, including explicit mapping from dedicated child-role
identities to actual runtime identities.

## Deferred slices

The following remain unimplemented:

1. admitted child-input binding, closed SDK identity dependencies, distinct
   nominal authority/provenance, and narrow creator/observer command/result
   DTOs, as recorded in the
   [Workflow SDK boundary classification](workflow_sdk_boundary_classification.md);
2. a production child Workflow runtime/registry adapter and owner-reviewed authority
   binding;
3. child lifecycle observation and operational terminal-outcome reconstruction;
4. declared export candidates, owner semantic admission, and parent delivery;
5. cancellation request, delivery, acknowledgement, process termination,
   reconciliation, and containment evidence;
6. operational child-tree quiescence and complete replay; and
7. any public Task, child Workflow run, effect, cancellation, or reconciliation
   API in the standalone SDK.

Parent and child commits remain separate. Dispatch/evidence retention is not a
nested transaction with child Workflow run creation and grants no cross-run
atomicity.

## Validation

Focused tests prove durable-before-effect ordering, one creator invocation,
closed storage failure, crash-window recovery without duplicate dispatch,
immutable indeterminate creator evidence, observer-only reconciliation against
the original target, one observation per Task attempt, strict canonical codecs,
nominal non-overridable ports, explicit role-to-runtime identity relation, and
compact-state privacy.

Passing tests establish only the bounded structural and orchestration properties
above. They do not establish a production registry, lifecycle correctness,
owner semantic acceptance, cancellation, containment, release readiness, or SDK
compatibility beyond confirming that this surface is absent from SDK
`0.1.0a1`.

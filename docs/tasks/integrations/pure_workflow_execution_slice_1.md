# Pure Workflow execution Slice 1

## Status

Implemented and locally validated on a bounded local branch. No release,
deployment, publication, consumer adoption, effect execution, push, pull
request, or merge is authorized by this task.

## Objective

Implement deterministic in-memory execution of one compiler-emitted Workflow
plan whose admitted method routes are all `PURE`.

The implementation is owned directly by
`projectkoios.workflow.execution.pure`. “Pure Workflow execution” means
execution of a Workflow plan containing only pure Task-method routes. It is not
a new source-model kind and does not add another composition-layer term.

## Required ownership

- `WorkflowCompiler` remains the only plan and implementation-binding producer;
  admission retains its full closure and executes only the declared root plan.
- The current `projectkoios.petrinet.cpn` marking is the sole scheduling truth.
- `SequentialCpnScheduler` is the only pure-execution component that imports the
  CPN transition enabler and binding selector services.
- Owner `Firer` implementations receive exactly correlated pure firing requests.
- Owner output admission retains references and provides the exact external CPN
  output binding.
- The canonical CPN transition firer performs each routing or Task advancement.
- Replay consumes retained successful Task steps without an owner `Firer`, input
  authority, output authority, effect execution, or payload mutation.

## Slice 1 behavior

The slice provides:

1. admission of one compiler-emitted pure-only root execution plan;
2. deterministic observation and classification of one enabled CPN binding;
3. explicit routing-transition advancement without owner invocation;
4. compiler-bound pure Task invocation through the SDK `Firer` template method;
5. exact occurrence, attempt, request, firer, marking, and selected-binding
   correlation, independently rederived during replay;
6. immutable retention of admitted output references and successful Task-step
   evidence;
7. explicit live repetition over one transition at a time;
8. owner-free replay by deterministic rescheduling and CPN refiring;
9. closed completed, quiescent, deadlocked, failed, and transition-limit terminal
   results.

## Fail-closed admission

The slice rejects plans containing:

- any effectful Task-method binding; or
- any child Workflow plan binding.

Effectful methods continue at the existing owner-controlled effect lifecycle.
Child Workflows continue at their existing separate plan/run boundary.

## Excluded

This slice does not add:

- a fired-transition set, Task index, queue, or second scheduler;
- a whole-run `_run`, `_fire_run`, or `fire_run` helper;
- durable journals, repositories, leases, workers, hosts, or recovery services;
- effect execution or redispatch;
- child Workflow creation or inline child execution;
- a compatibility facade for retired `projectkoios.workflow.petrinet.colored`
  or `projectkoios.workflow_sdk` packages;
- package relocation of the existing atomic pure-action implementation;
- production adoption or release evidence.

## Acceptance

Software verification must demonstrate:

- plans and Task implementation bindings come from `WorkflowCompiler`;
- effectful and child-plan admission fails closed;
- repeated scheduling observations are deterministic and do not mutate state;
- routing and pure Task transitions advance exactly one CPN marking revision;
- owner rejection or failure does not advance the marking;
- successful Task steps retain exact request/result/output/firing correlation;
- nonempty owner outputs and admitted references match by schema identity, media
  type, SHA-256, and byte size through a live compiler-bound execution path;
- occurrence, attempt, implementation-binding, and run substitution fail closed;
- replay reconstructs the exact completed result without owner invocation;
- terminal settlement at the exact transition limit is classified before limit
  exhaustion;
- completed, quiescent, deadlocked, failed, and bounded-repetition results remain
  distinguishable;
- only the scheduler imports the CPN enabler and selector services; and
- current CPN, SDK, compiler, service, package, and architecture regressions pass.

## Local validation

The current uncommitted slice passed:

- 38 focused pure-execution and architecture tests;
- 425 service tests;
- 372 SDK tests;
- repository Ruff formatting and lint checks;
- configured MyPy for 118 service and 212 SDK source targets;
- strict MyPy for the changed source and tests;
- service and SDK source/wheel builds;
- wheel ownership and isolated Python 3.14 installation/import checks;
- isolated SDK source-distribution tests; and
- `git diff --check`.

Passing tests are necessary evidence only. They do not establish owner-state
validation, external-owner adoption, effect execution, durable recovery,
production readiness, release, or deployment.

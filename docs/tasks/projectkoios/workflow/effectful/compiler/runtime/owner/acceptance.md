# Validate References PDF provision compiled binding

- Task reference:
  `projectkoios.tasks.workflow.effectful.compiler.runtime.owner.acceptance#validate-references-pdf-provision-compiled-binding`
- Owner repository: `projectkoios-workflow`
- Status: **completed Workflow compatibility evidence; execution pilot superseded**
- Workflow base: `d4d9739a4c38f3516cbf616c8c671638e99e78cd`
- Mothership policy and dependency revision:
  `e04fd9a715f3cd8546186fec7fb07bbda41238b1`
- References fixture merge:
  `ecfffa59d67b0c3d390bac4faba106ef43390373`
- References fixture tree:
  `8c71adce85d772797330fd81bfd466c90dc9ceae`
- References task context:
  `task-context:sha256:321d5867936be4d151fa3cf7fbfc918dc458400bd346814b8d396c3d86b2e2d2`

## Scope after pilot closure

This record concerns the historical `ecfffa59` capture, not a current product
operation. [References PR #44](https://github.com/eragasa/projectkoios-references/pull/44)
(merge `e66425151fe1333a2ddb6f0d21e95bd1dc465c9a`) marked the later References
Task `projectkoios.tasks.references.workflows.documents.pdf.provision` version
`0.5.0` **Superseded**. Its compiler-canonical source, selection, and pure
runtime checks do not change this capture or its rejection oracle.
[Bootstrap PR #34](https://github.com/eragasa/projectkoios-bootstrap/pull/34)
(merge `3e562620d9e572d3df20c74c6451ca5fc47d500b`) closed the execution pilot.
Neither fixture establishes a neutral SourceAsset link, grants authority, or
selects a successor.

## Objective

Demonstrate Workflow-owned compiler-to-runtime continuity for the exact
References PDF-provision descriptor and manifest semantics. The acceptance must
obtain its effectful implementation binding only from `WorkflowCompiler`, pass
that binding through the existing effectful runtime coordination APIs, and
preserve the References effect host and owner-state model without invoking an
effect.

This is generic compiler/runtime continuity evidence. It is not exact
external-owner acceptance, owner migration, production adoption, or effect-host
readiness.

## Immutable inputs

The maintained resource
[`references_pdf_provision_oracle.json`](../../../../../../../../tests/projectkoios/workflow/compilation/resources/references_pdf_provision_oracle.json)
retains the exact canonical descriptor and manifest bytes captured from the
References fixture. The resource records:

- descriptor identity
  `projectkoios.workflow.effectful-task-method-implementation-descriptor:1:bcaa42d61180ce2d7a8377eb0bfb57009d1468dedbd30c619fe38b43cde5fd9b`;
- manifest identity
  `projectkoios.workflow.effectful-task-method-implementation-manifest:1:8532f0d67100390afbca32dce1a3b408ebf66472d997819b902ab8cfe4b118a1`;
- descriptor-source SHA-256
  `bd850e4a3fd1c750927d1533039a890c968282e711bc7d65a314e5bffe46224c`;
- source-bundle SHA-256
  `0fe2248838bea45cccaf2de974bfc737c815be433814eb1207889b4da61ca335`;
- the fixture's synthetic Task and method-boundary identities; and
- the fixture's manually constructed compiled-plan-like binding identity.

The capture contains no source URL, filesystem path to a PDF, PDF bytes,
credential, provider response, network capability, or live owner object.

## Acceptance implementation

The class-owned software-verification module
[`test__ReferencesPdfProvisionCompiledBindingAcceptance__workflow_compiler__acceptance.py`](../../../../../../../../tests/projectkoios/workflow/compilation/test__ReferencesPdfProvisionCompiledBindingAcceptance__workflow_compiler__acceptance.py)
constructs one canonical effectful `Workflow` fixture whose request, result,
error, evidence, and bound semantics match the captured descriptor. It then:

1. constructs an exact
   `WorkflowEffectfulTaskMethodImplementationSelection`;
2. invokes `WorkflowCompiler` and obtains the plan's
   `WorkflowEffectfulTaskMethodImplementationBinding`;
3. passes only that compiler-emitted binding to
   `construct_effectful_task_method_intent`,
   `validate_effectful_task_method_outcome`, and
   `admit_effectful_task_method_success`;
4. applies
   `effectful_task_method_outcome_blocks_automatic_redispatch` to every closed
   outcome; and
5. replays retained immutable success records without importing or invoking the
   References host.

The acceptance adds no coordinator, taxonomy, replay store, reconciliation
classifier, worker, queue, scheduler, lease, persistence service, effect host,
or provider adapter.

## Compatibility disposition

The References fixture's synthetic identities are retained unchanged:

- Task:
  `projectkoios.workflow.task:1:f0f7a5028e996997d3838537fa3069fb13e64f81b09fa0d5f1ebba7202bc09d4`;
- method boundary:
  `projectkoios.workflow.task-method-boundary:1:9bf057452df055034428c34d8a2fb879821c60f0cb23a35e3d42e7b5aaab2372`.

A canonical Workflow source derives both identities from its complete authoring
mapping, so those synthetic values do not select its method. Compilation fails
closed with the existing missing-selection error. The acceptance does not add
aliases, regenerate the fixture identities, weaken compiler validation, or
modify References.

Therefore the result establishes exact descriptor/manifest semantic continuity
through a canonical compiler-emitted binding, but it does not establish exact
selection of the captured external-owner fixture. The mismatch is an expected
negative case, not a request to replace identities or wire an owner host.

## Software verification

The bounded acceptance verifies:

- exact immutable owner-capture provenance and canonical bytes;
- compiler-only binding production;
- exact task, method, path, transition, descriptor, and manifest correlation;
- deterministic synthetic-identity rejection without identity rewriting;
- substituted descriptor-contract rejection;
- binding, intent, occurrence, attempt, and outcome correlation;
- all five closed outcome variants and their literal generic redispatch policy;
- success-only result admission;
- retained-result replay without owner invocation; and
- occurrence and attempt substitution rejection.

Historical local validation at the committed acceptance candidate:

- focused compiler/runtime acceptance: 12 passed;
- full Workflow service suite: 387 passed;
- full standalone SDK suite: 372 passed;
- Ruff lint and format checks: passed for service and SDK source/tests;
- owner-configured MyPy: passed for 111 service and 212 standalone SDK source
  files; the standalone SDK configuration is strict;
- explicit strict MyPy for the changed acceptance module: passed;
- an additional `mypy --strict src/python` service-wide probe reported the
  unchanged baseline `no-any-return` diagnostic at
  `src/python/projectkoios/workflow/persistence/pure_action_sqlite.py:969`; the
  same diagnostic reproduces from an archive of exact base `d4d9739...`, and no
  production source is changed by this task;
- architecture-document topology test: included in the passing service suite;
- repository-local Markdown link check: 0 missing relative links;
- generated-document check: not applicable because this repository has no
  generated Task-document source or renderer for `docs/tasks`;
- `uv lock --check`: passed;
- locked workspace synchronization: passed;
- service and SDK source/wheel builds: passed;
- SDK license, wheel ownership, and self-contained source-distribution checks:
  passed;
- isolated Python 3.14 wheel installation, import smoke, and `pip check`:
  passed; and
- `git diff --check`: passed.

These are routine software-verification results under the Draft
`projectkoios.code.python-test` and `projectkoios.code.python` policies at the
Mothership revision above. They do not validate the References owner-state
matrix, durable recovery, provider behavior, scientific adequacy, human
acceptance, release readiness, or production operation.

## Owner boundary

In the predecessor fixture, References owned `ProvisionSemantics`, literal owner-state
classification, durable state, atomic effect entry, authority revalidation,
query-only observation, backend composition, repair policy, cancellation
evidence, and `ProvideReferencePdf.provide()` execution. Workflow retains only
its generic immutable compiler, lifecycle, correlation, admission, replay, and
redispatch semantics.

## Stop conditions and non-goals

The original acceptance scope stopped at one local Workflow commit. It did not
authorize or perform:

- `ProvideReferencePdf.provide()` or another external effect;
- a References, Mothership, or Bootstrap mutation;
- a mandatory References dependency;
- a production worker, host, queue, scheduler, lease, or provider adapter;
- a pull request, push, merge, release, deployment, publication, or production
  adoption; or
- a claim that the effectful host-adoption checklist is complete.

## Review

The bounded implementation and test-policy self-review found no blocking
finding. The maintained oracle is immutable and independently sourced from the
exact reviewed owner revision; expected identities, bytes, correlations,
failures, and policy decisions use exact literal expectations. The test remains
limited to public Workflow boundaries and explicitly excludes external effect
execution and owner-state validation.

- `ReviewOutcome: NO_BLOCKING_FINDINGS`
- `OperatorRequest: NONE`

# Iteration-2 owner Task and Workflow inventory

## Objective

Record the two owner shapes that must constrain any future public `Task` and
`Workflow(Task)` contracts. This inventory distinguishes owner records from
Workflow identities and execution behavior before any SDK classes are added.
It authorizes no owner mutation, calculator execution, package release, or
scientific claim.

## Evidence authority and status

### Simulations

The read-only inventory is pinned to the full immutable Simulations revision:

`c69c3fe5a949e631c6201f2f7d92297c90a5eb11`

That revision is the owner-confirmed baseline for the calculator-neutral SCF
lifecycle and the additive durable QE saved-state slice. Published validation
descendant `4f05789d63f4cb2851c1e4f0ee0d6666e1875a67` includes test-only commit
`b104a4a47ca33b58e06d780365ceb9a6567b0df8`, the CI-only standalone-SDK
bootstrap at `c20022fd6624ad364006591fa64ba3e9b58cee18`, and test-only exact
identity, reopened replay, and privacy evidence. None changes the inventoried
production source. Draft pull request 16 validated that descendant without
authorizing merge. Mutable branch names are not evidence. The inventory does not reinterpret the historical
Simulations `task_id` as a Workflow Task, occurrence, attempt, effect, or child
run.

### Ingestion

The read-only inventory is pinned to the clean immutable Ingestion revision:

`df29924c72722fbd2eaef524ba8415cdb31c894f`

The owner confirmed zero tracked or untracked changes before and after
inspection. The inventory covers public production contracts only; no runtime,
store, asset, private source, or effect was exercised. It is evidence for the
iteration-2 common-contract review, not authorization for an Ingestion adapter,
dependency, migration, publication effect, SDK expansion, or release.

The independent owner shape consists of typed managed-artifact verification,
a provider-neutral reading-evidence source seam, pure Page Evidence A, pure
Evidence Enrichment B, durable one-document publication, and a current-state
query. These records remain Ingestion contracts. Workflow must not import them,
parse or mint their identities, or infer a Workflow Task boundary from an
owner actionizer or script step. Existing `PageProjection*` Python symbols are
cited only by their exact current code names; “projection” is not the capability
or future-adapter name.

## Technical review outcome

- The Simulations owner found no blocking findings after correction against the
  pinned `c69c3fe5a949e631c6201f2f7d92297c90a5eb11` source.
- The Ingestion owner reported `NO_BLOCKING_FINDINGS` with
  `OperatorRequest: NONE` against the clean immutable pin. That outcome opens
  only common-contract review/freeze; it does not accept an adapter, canonical
  A/B transport, byte parity, effectful publication, child lifecycle, owner
  adoption, migration, release, or deployment.

Neither review is an action authorization. Every implementation and adoption
entry gate below remains in force.

## Simulations inventory

### Calculator-neutral owner topology

`PwDftScfWorkflowFacade` exposes typed pending actions, correlated event
acceptance, status, and a terminal outcome without exposing the workflow
engine. `LocalPwDftScfWorkflow`, `LocalSnakesRun`, and
`build_dft_pw_scf_net()` implement the current authoritative local SNAKES
lifecycle.

The flat SCF net represents:

1. workflow start and registration action;
2. accepted task registration and submission action;
3. accepted submission and waiting;
4. calculator completion or typed failure;
5. output-analysis action;
6. analyzed output or typed analysis failure; and
7. one correlated terminal success or failure.

The transitions, actions, events, places, and lifecycle commands are not Tasks.
Registration and submission concern one correlated calculator work item
represented by owner handler-task records; they do not create independent Task
boundaries merely because each has a named action.

### Owner Task records and variation points

| Owner type | Exact retained fields or behavior | Iteration-2 classification |
| --- | --- | --- |
| `PwDftScfHandlerTask` | `evaluation_id`, `task_id`, `output_artifact_id` | Frozen/slotted owner correlation record. Its `task_id` remains an owner identifier, not a generic Workflow identity. |
| `QePwDftScfTask` | Common correlation plus `prepared_input`, ordered `pseudopotentials`, `pseudopotential_library`, absolute `executable`, `working_directory`, optional `timeout_seconds`, and explicit `execution_authorized` | QE-owned provider specialization with staging and authority semantics. |
| `VaspPwDftScfTask` | Common correlation plus one pre-staged `CalculatorExecutionRequest` | VASP-owned provider specialization with a different staging and authorization boundary. |
| `PwDftScfActionHandler` | Nominal dispatch contract for register, submit, and analyze | Execution behavior, not a retained Task definition. |
| `QePwDftScfActionHandler` | QE integration, exact QE Task tuple, QE executor, staging/execution, and QE analysis | Effectful/provider behavior; it must not enter a generic Task record. |
| `VaspPwDftScfActionHandler` | VASP integration, exact VASP Task tuple, generic calculator executor, and VASP analysis | Effectful/provider behavior with distinct failure and artifact semantics. |

Both provider handlers require unique evaluation and task identities, explicit
execution authorization, an output identifier relative to the provider
artifact root, containment within that root, and exact correlation between the
output parent and the working/execution directory. Their different resource
shapes prove that a common Workflow Task contract cannot contain a union of QE
and VASP backend fields.

The handlers emit the same neutral event vocabulary:

- `PwDftScfTaskRegistered`;
- `PwDftScfTaskSubmitted`;
- `PwDftScfTaskCompleted`;
- `PwDftScfOutputAnalyzed`; and
- `PwDftScfTaskFailed`.

These events are lifecycle evidence about owner-correlated SCF calculator work.
Caught calculator-execution and output-analysis failures are represented by
`PwDftScfTaskFailed`. Authorization denial, unknown identity, unsupported
action, and artifact-correlation violations remain raised boundary errors, not
lifecycle failure events. Neither category may be silently converted into
Workflow retries or ambiguous outcomes.

### Simulations Task candidates

The current evidence supports these boundaries without implementing them:

- **Calculator Task:** the owner-visible unit correlated by the existing SCF
  lifecycle and specialized separately by QE or VASP. Registration, submission,
  completion, failure, and analysis remain lifecycle operations around it.
- **SCF Workflow-backed Task:** when invoked by a parent, the complete
  calculator-neutral SCF Workflow would be one parent-visible Task and would
  create a distinct child SCF run. The child retains its flat local topology and
  backend-specialized calculator Task.
- **Saved-state artifact-set projection pure Task:** the implemented QE pilot is
  a cohesive effect-free operation with a strict projection-request codec,
  owner logical-identity output codec, canonical artifact-set evidence codec,
  private immutable source authority, durable evidence, and replay
  requirements. Its complete owner projection result and candidate fragment
  remain internal and are not a generic transported Task result.
- **Output analysis pure Task candidate:** provider output normalization may be
  separable when its exact immutable source and result contracts are retained.
  Existing handler analysis does not by itself establish that migration.

The additive QE pilot does not establish a VASP saved-state contract and does
not replace any SCF registration, submission, reconciliation, status, outcome,
or failure path.

### Existing child Workflow run correlation is not a Task definition

`QeScfCandidateWorkflowCorrelation` already carries opaque Workflow-owned
identities for child export, execution plan, run, net instance, calculator
request, transition occurrence, calculator plan, effect intent, attempt,
dispatch authorization, and execution evidence. Terminal correlation separately
retains child definition, terminal occurrence, terminal place, classification,
outcome reference, and history head.

Simulations carries those identities without minting, parsing, collapsing, or
substituting them. A saved-state candidate is provider evidence, not a child
Workflow object, and possession grants no execution, staging, or scientific
authority.

## Ingestion inventory

### Exact typed owner boundaries

The clean-pinned source exposes six relevant boundary families:

1. **Managed artifact verification.** `ManagedArtifactVerificationRequest ->
   ManagedArtifactVerificationActionizer.action ->
   ManagedArtifactVerificationResult` is an effectful byte-reading boundary.
   It binds exact references, provider implementation and authority, per-item
   and aggregate limits, complete verification evidence, and verifier identity
   without retaining source bytes.
2. **Reading-evidence source seam.** `ReadingEvidenceSourceRequest ->
   ReadingEvidenceSourceActionizer -> ReadingEvidenceSourceResult` retains
   provider, document, projection, inventory, bounds, authority, and exact
   source-result correlations. Current production constructs this result
   in-process; it is not an independent concrete Task route.
3. **Pure Page Evidence A.** `PageProjectionRequest ->
   PageProjectionActionizer.action -> PageProjectionResult` preserves the
   source and verification results, caption policy, document/source/upstream
   projection/inventory identities, ordered pages and blocks, limitations, and
   processor identity/version.
4. **Pure Evidence Enrichment B.** `PageProjectionEvidenceEnrichmentRequest ->
   PageProjectionEvidenceEnrichmentActionizer.action ->
   PageProjectionEvidenceEnrichmentResult` preserves one ordered, contiguous
   evidence-or-unavailable disposition per A block plus exact cross-bindings
   among A, source, verification, page, block, producer, span, warning, and
   limitation identities.
5. **Durable one-document publication.** `PageProjectionPublicationRequest ->
   PageProjectionPublicationActionizer.action ->
   PageProjectionPublicationResult` owns journal replay, validation, compare-
   and-swap, managed verification, reread, A, B, private payload, receipt, and
   commit as one synchronous effectful lifecycle.
6. **Current-publication read.** The integrity-verified `ABSENT` or `CURRENT`
   operation is an owner query, not a Task.

### Cohesive Task candidates

A and B are individually natural pure atomic candidates. For the generic
iteration-2 model, the owner recommends one future atomic pure A-to-B route via
one bounded opaque input/evidence reference and one opaque B result/evidence
reference. Owner evidence must retain the distinct source, verification, A, B,
page, block, enrichment, and cross-binding identities. There is no standalone
combined owner request/actionizer/result today, so this is a prospective adapter
shape rather than an implemented owner API.

Durable one-document publication is the primary effectful Task candidate. Its
`CREATED` and `REPLAYED_IDENTICAL` success variants, exact closed failure seam,
owner idempotency, compare-and-swap, receipt, and restart reread remain one owner
lifecycle behind the effectful integration gate. Managed verification is only a
conditional smaller effectful candidate because it has no independent durable
Task replay envelope.

There is no natural workflow-backed Task or child Workflow run candidate in the
bounded Ingestion surface. Publication is synchronous and atomic; wrapping its
internal steps in a child Workflow would invent orchestration and weaken the
owner boundary.

Ordinary non-Tasks include source-result construction, extraction, per-page or
per-block derivation, identity helpers, codecs and receipt derivation, runtime
factories, provider/path bindings, stores, journal replay, locks, filesystem
synchronization, compare-and-swap mechanics, commits, and status queries.

### Owner-controlled identities and payloads

Workflow must not collapse or remint Ingestion artifact, verification,
source-result, source, document, reading-projection, inventory, A request/result,
page, block, limitation, B request/result, enrichment, cross-binding, pipeline,
private-payload, receipt, publication, store, or idempotency-scope identities.
The Ingestion idempotency token is an opaque caller token, not a Workflow Task
invocation or attempt identity.

Ingestion owns raw PDF bytes, source and publication roots, root-relative
binding, authority and deployment scope, provider/store/PyMuPDF objects and
versions, paths, locks, filesystem mechanics, and private canonical publication
payloads. Workflow may retain only bounded opaque owner references, identities,
digests, lengths, counts, dispositions, and exact correlation evidence.

Deterministic owner identities use bounded canonical JSON and SHA-256.
`PageProjectionPublicationReceiptCodec` is a strict exact-field,
contract-versioned decode/re-encode boundary for safe receipt scalars. The
verification, source, A, and B contracts have no dedicated strict public
transport decoders or SDK-ready role/owner/type/schema/codec/representation
envelope. Their typed dataclasses and private publication payload therefore do
not establish a public adapter or canonical-byte parity. Any future pure pilot
requires an Ingestion-owned adapter, strict bounded request/result/evidence
codecs, canonical re-encoding, source authority, and retained-evidence replay.

## Common identity model

The two owners require the following domains to remain distinct:

| Identity domain | Meaning |
| --- | --- |
| Task definition | Reusable immutable owner operation contract. |
| Task instance | One Task configured in a containing Workflow definition or plan. |
| Parent Workflow run | Durable execution of the containing flat plan. |
| Task invocation | One parent request to execute one Task instance. |
| Task occurrence | One logical occurrence of a Task route under one parent invocation; retries preserve it and recurrence creates another. |
| Transition occurrence | Exact selected CPN occurrence that makes execution eligible; it is not the Task occurrence. |
| Attempt | One execution attempt under a stable Task occurrence and route-specific authority. |
| Owner result | Owner semantic output identity. |
| Payload SHA-256 | Integrity identity of exact canonical transport bytes. |
| Child Workflow definition | Immutable definition identity for the separately compiled child closure. |
| Child execution plan | Exact compiled plan identity selected for that child definition; not the definition identity. |
| Preallocated child Workflow run role/target | Occurrence-stable Workflow-owned target used by creation and exact-target reconciliation; not an actual runtime run identity. |
| Actual child Workflow run | Distinct durable runtime execution related to the preallocated target for one Task occurrence. |
| Child net instance | Exact net instance within the actual child Workflow run; not the child Workflow run identity. |
| Child terminal delivery | Correlated delivery from exact retained child terminal evidence to the parent. |

No owner `task_id`, Ingestion idempotency token, artifact/source/document/
projection/publication identity, SDK payload digest, Workflow occurrence, child
Workflow definition, child execution plan, preallocated child Workflow run target,
actual child Workflow run, or child net-instance identity may be substituted for
another domain by matching strings.

## Execution-route separation

- The QE saved-state projection uses the pure route. A future Ingestion A-to-B
  route may use it only after exact owner codecs, a narrow adapter, and source
  authority are accepted.
- SCF registration, calculator submission, Ingestion managed verification and
  publication, cancellation, reconciliation, and ambiguous external outcomes
  are effectful and remain outside `Firer`.
- A workflow-backed Task uses a child Workflow run service, not a pure firer or
  embedded child CPN. Ingestion supplies no child-route requirement.
- Handlers, actionizers, firers, executors, repositories, and child Workflow run
  services execute retained definitions; none is itself a Task definition.

## Minimum cross-owner changes still required

This inventory constrains future work but does not accept exact APIs.

### SDK

- Add no `Task` or `Workflow` classes to `0.1.0a1`.
- After the two-owner gate, define nominal immutable Task source and
  `Workflow(Task)` composite contracts without owner-domain fields.
- Preserve `Firer` as the non-overridable pure execution template and keep
  effect handlers and child Workflow run services separate.
- Represent only bounded opaque owner identities, source/payload descriptors,
  and composition references; exclude callables, providers, paths,
  executables, credentials, repositories, and numerical objects.

### Compilation and bindings

- Retain one execution route per Task instance: pure atomic, effectful, or
  workflow-backed.
- Bind pure Tasks to an exact owner integration manifest and authoritative source
  mapping.
- Bind workflow-backed Tasks to a separately compiled child definition and plan;
  do not copy child topology into the parent CPN.
- Reject direct and indirect definition cycles and backend substitution.

### Runtime

- Encapsulate the existing durable pure-action chain as pure Task execution only
  through an explicit compatibility migration.
- Retain one occurrence-stable creation request and preallocated child target;
  retries reuse that target, recurrence allocates a new target, reconciliation
  observes only the original target, and no exactly-once external creation is
  inferred.
- Admit parent delivery only from the exact retained child terminal result and
  correlation chain.
- Define closed outcomes for child start uncertainty, child terminal conflict,
  cancellation, and parent/child recovery before effectful adoption.

### Persistence and replay

- Persist each run's compact Task invocation/occurrence and child Workflow run
  correlation records atomically with that run's own lifecycle advancement;
  parent and child commits remain separate and no cross-run atomicity is
  claimed.
- Retain child definition/plan/run/net and terminal-delivery evidence without
  owner payload bodies.
- Reconstruct parent/child state without owner reinvocation and without
  fabricating missing legacy links.
- Keep source bodies, numerical arrays, native artifacts, provider resources,
  executables, paths, and credentials outside Workflow persistence.

### Owner adapters

- Keep direct typed owner APIs authoritative.
- For each adopted Task, retain or add its owner-approved strict request,
  output, and evidence codecs plus immutable source retention. Preserve the
  completed QE saved-state request / logical-identity output / artifact-set
  evidence codec split. Ingestion still requires a narrow A-to-B adapter,
  strict public request/result/evidence codecs, and canonical re-encoding.
- Demonstrate exact field and variant mapping, semantic behavior,
  ordering/multiplicity/provenance, and owner-independent replay. Claim exact
  canonical-byte or digest parity only where an owner codec guarantees it.
- Retain negative malformed-payload, stale-source, wrong-correlation,
  wrong-backend, bound, duplicate, replay, and owner-non-reinvocation evidence.

## Findings and gates

The shared invariant is intentionally small: a parent sees an immutable Task
instance through bounded opaque owner contracts, while retained execution
behavior is selected separately. Simulations demonstrates provider
specialization, an existing local action/event lifecycle, one bounded durable
pure-action slice, and a natural child Workflow shape. Ingestion demonstrates
rich deterministic pure stages, opaque owner provenance, a synchronous atomic
publication lifecycle, and the validity of having no child Workflow route.
Neither justifies putting owner resources, provider fields, or owner identity
semantics in the generic SDK.

The clean immutable Simulations and Ingestion inventories satisfy the
iteration-2 two-owner evidence gate for common-contract review/freeze. They do
not by themselves accept exact SDK classes or implementation. The common
contract must retain one route per Task instance—pure atomic, effectful, or
workflow-backed—and must not require every owner to expose every route.

Workflow's independent workflow-backed Task foundations remain separate from
owner adoption. KSD retained-run observations may remain optional provisional
evidence, but KSD is not the second-owner gate. SDK identity closure, exact
child-input contracts, creator/observer authority and provenance separation,
narrow adapter DTOs, persistence/orchestration, and plan/profile closure are
unresolved Workflow-owned requirements and promotion blockers, not KSD
responsibilities. Actual child creation, authoritative observation, terminal
delivery, cancellation, containment, and complete replay remain later
Workflow-owned slices.

The common-contract review may now proceed. The following gates remain closed:

- standalone SDK `0.1.0a1` expansion or owner dependencies;
- an Ingestion pure implementation until the owner supplies a narrow adapter,
  strict bounded codecs, canonical re-encoding, and retained-evidence replay;
- canonical-byte parity except where an accepted owner codec proves it;
- Ingestion managed-verification or publication execution until the separate
  effectful gate passes;
- child lifecycle, owner migration/adoption, release, and deployment; and
- a final Task/Workflow public-API acceptance claim until both owners review the
  drafted common contract.

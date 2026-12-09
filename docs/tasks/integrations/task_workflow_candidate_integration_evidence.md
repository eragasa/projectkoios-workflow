# Task and Workflow candidate integration evidence

## Scope

This record closes repository integration of the unreleased Task/Workflow
candidate stack. It covers SDK Slices 1–4, the child-run developer-experience
organization work, the Workflow plan/compiler candidate, the child Workflow run
coordination foundation already on `master`, and the migration of candidate
canonical mapping serialization to Project Koios Mothership.

This is repository integration evidence only. It does not promote candidate
imports, authorize owner adoption, release either distribution, add production
owner adapters, approve lifecycle/effect behavior, or deploy anything.

## Integrated revisions

| Boundary | Exact revision |
| --- | --- |
| Slice 1 payload contract | `181a42d5e9e686fd64aa7927aef27ae3dad78bd7` |
| Slice 2 definition/source contract | `33353e6d11baed8aed2d5b2aa3db9548bec7527a` |
| Slice 3 plan/compiler contract | `95938474f2dd9eb55a3090a046615a4dc0019f8e` |
| Slice 4 child-run contract | `0b6685ef6e6a3138c8cfcb08e60b7397b4b19bb8` |
| Child-run organization checkpoint | `7859ebebc6eec3d8173c042a5b9d4596667c394c` |
| Mothership serialization migration | `900cac5c3d8d48966e7be4eb96389ecaf9b1b64d` |
| Integration merge preparation | `0dafdb9d796b4b61481c7aaab19b5c7099432ec2` |
| SDK boundary reconciliation | `d32b0d4b2f0d5aa2920cc88485fc96402d13b56b` |
| Frozen-history CI correction | `e33f04810ff9d80779c8f814ff28824ed6b209d1` |
| Candidate integration merge | `edaec6c39036a7f4e4fa0faf4e946e3c9d3de38d` |
| Evidence publication merge | `c5740ba53ec6135ff8771d3e3b71059a653f3f21` |

GitHub pull request
[#14](https://github.com/eragasa/projectkoios-workflow/pull/14) merged the
validated stack into `master` without squashing or rebasing the reviewed slice
history.

## Serialization and compatibility result

The unreleased `projectkoios-workflow-sdk==0.2.0a1` distribution declares the
exact runtime dependency `projectkoios==0.0.0`. Workspace and standalone SDK
`uv` resolution pin that dependency to Mothership revision
`eef4c16a32b8e2acc2ffef8724ea81cad4566c03`.

Unreleased Task/Workflow identity preimages, plan records, and full child-run
records delegate canonical typed mapping serialization to the pinned
`projectkoios.serialization` foundation. Their maintained vectors use sorted,
two-space-indented UTF-8 JSON with a terminal newline. The candidate retains its
own exact field profiles, semantic validation, byte/depth bounds, and canonical
re-encoding checks.

New candidate objects reject Python pickle with an explicit instruction to use
the canonical JSON boundary. Canonical JSON remains the only supported
identity-bearing persistence and transport representation for the candidate.

The carried frozen contract remains exact:

- import root `projectkoios.workflow.sdk`;
- `WORKFLOW_SDK_VERSION == "0.1.0a1"`;
- root exports, signatures, canonical vectors, validation, and behavior;
- frozen-alpha direct JSON codec bytes; and
- incidental frozen-alpha pickle behavior.

Candidate Task, Workflow, plan, and child-run names remain direct-module-only.
They are not exported from the SDK root or the `child_run` package root.

## Packaging result

The SDK source distribution includes its maintained documentation, Python tests,
and JSON fixtures. The extracted source distribution runs the complete SDK suite
against its own packaged sources while using the repository only as the frozen
historical-source witness.

The runtime wheel contains no tests or fixtures. Its metadata declares
`projectkoios==0.0.0`, includes the exact Apache-2.0 license, and has a complete
`RECORD`. The verified SDK wheel contains 34 members.

Two SDK wheel builds made with the same `SOURCE_DATE_EPOCH` were byte-identical:

```text
fa7191d4dd7bbf186497faf111f069a3b2e0a5f2e1aa9a30c45da3d2204b9f20
```

This digest identifies a fixed-input non-release artifact candidate. It is not a
published release digest.

## Validation

The integrated tree passed locally:

```text
Ruff formatting: passed
Ruff lint: passed
Root Mypy: 101 source files
SDK Mypy: 41 source files
Root tests: 546 passed
SDK tests: 176 passed
Extracted SDK sdist tests: 176 passed
uv lock --check: passed
uv pip check: passed
Clean Workflow + SDK + pinned Mothership wheel installation: passed
SDK wheel license, metadata, member, and RECORD inspection: passed
```

The first pull-request CI run exposed that the frozen historical-source witness
requires repository history. CI was corrected to use `actions/checkout` with
`fetch-depth: 0`; the witness itself was not weakened or replaced. Pull-request
CI then passed, and post-merge `master` CI run
[`47647601089`](https://github.com/eragasa/projectkoios-workflow/actions/runs/47647601089)
passed every formatting, lint, typing, test, build, sdist, wheel-installation,
metadata, license, package, and whitespace gate.

## Renewed owner review

Simulations and Ingestion reassessed Workflow `c5740ba53ec6135ff8771d3e3b71059a653f3f21`,
the candidate implementation merged at
`edaec6c39036a7f4e4fa0faf4e946e3c9d3de38d`, and the pinned Mothership revision
`eef4c16a32b8e2acc2ffef8724ea81cad4566c03`.

```text
ReviewOutcome: NO_BLOCKING_FINDINGS
OperatorRequest: NONE
```

The reviews are bounded technical evidence only. They do not establish owner
adoption, public promotion, dependency approval, release, deployment, production
adapter authority, effect admission, or child-lifecycle approval.

### Preserved owner boundaries

Disposition: `NO_ACTION_REQUIRED`

Problem: The integrated candidate could have displaced owner semantics or
created routes that the owners do not recognize.

Evidence:

- Simulations confirmed that its calculator-neutral SCF facade, local SNAKES
  lifecycle, and QE/VASP specializations remain authoritative. Separate child
  run identities, opaque owner payload contracts, and downward-only dependency
  direction remain intact. Its review compared immutable evidence pin
  `c69c3fe5a949e631c6201f2f7d92297c90a5eb11` with current main
  `841f5e34afd0a83c9a63da10c41a9d513c1caa80`.
- Ingestion confirmed that pure A and B actions remain separate, publication
  remains one synchronous effectful lifecycle, current-publication read remains
  a non-mutating query, and no child Workflow route is manufactured. Its
  immutable owner evidence remains pinned at
  `df29924c72722fbd2eaef524ba8415cdb31c894f`.
- Both owners confirmed that Workflow retains codec and representation
  identities without interpreting owner payload semantics or importing owner
  packages.

Consequence: None for continued unreleased candidate review.

Next action: None.

### Deferred promotion and adoption gaps

Disposition: `SAFE_TO_DEFER`

Problem: The source-contract freeze names authoritative owner-source mapping,
but the integrated candidate does not yet implement or explicitly rescope that
mapping.

Evidence: Simulations found no implementation of
`WorkflowAuthoritativeSourceMappingIdentity`; the existing source mapping closes
Workflow graph endpoints rather than immutable owner-source authority.

Consequence: The candidate is insufficient for Simulations adoption or a claim
that the complete accepted source-authority contract is implemented.

Next action: Close or explicitly rescope the gap before public API promotion or
routing a Simulations pure Task through the plan.

Disposition: `SAFE_TO_DEFER`

Problem: The Simulations owner inventory is exact only at its recorded immutable
pin, not current main.

Evidence: Current QE Task inputs have changed while the calculator-neutral
shape, provider specialization, and generic inventory conclusions remain valid.

Consequence: The historical table must not be used directly as a current adapter
specification.

Next action: Repin and refresh the Simulations inventory before adapter,
inheritance, conformance, or adoption work.

Disposition: `SAFE_TO_DEFER`

Problem: Ingestion has not supplied the bounded adoption materials required for
a pure pilot.

Evidence: No accepted combined A-to-B adapter, strict public A/B codecs,
immutable adapter source authority, or retained-evidence replay exists.

Consequence: Ingestion pilot adoption and canonical-byte parity claims remain
blocked, while generic candidate review may continue.

Next action: Revisit only when Ingestion supplies those owner-controlled
materials.

Owner-review validation passed without repository edits:

```text
Simulations owner tests: 9 passed
Simulations-focused Workflow tests: 73 passed
Ingestion-focused Workflow tests: 58 passed
Ingestion-focused SDK tests: 100 passed
```

## Remaining gates

Repository integration and renewed owner review close neither public promotion
nor owner adoption. The following remain separate:

1. the authoritative-source mapping correction or explicit rescope;
2. a current Simulations inventory before adapter or adoption decisions;
3. Ingestion-owned adapter, strict-codec, source-authority, and replay evidence;
4. an explicit public API and compatibility decision;
5. production owner creator/registry adapters and authority bindings;
6. child lifecycle, terminal delivery, cancellation, containment, and replay;
7. effectful orchestration and publication admission;
8. release, upload, deployment, and production-operation authorization; and
9. the broader adoption gate.

The earlier full-runtime `ExperimentalWorkflow*` child boundary remains distinct
from the SDK-owned candidate. Historical findings against that earlier surface
must not be relabeled as approval of the integrated candidate, while the later
candidate implementation must not be treated as owner acceptance.

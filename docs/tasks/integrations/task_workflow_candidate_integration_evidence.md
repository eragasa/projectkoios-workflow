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
| Merged `master` | `edaec6c39036a7f4e4fa0faf4e946e3c9d3de38d` |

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

- import root `projectkoios.workflow_sdk`;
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

## Remaining gates

Repository integration closes neither public promotion nor owner adoption. The
following remain separate:

1. Simulations and Ingestion reassessment of the integrated SDK-owned candidate;
2. an explicit public API and compatibility decision;
3. production owner creator/registry adapters and authority bindings;
4. child lifecycle, terminal delivery, cancellation, containment, and replay;
5. effectful orchestration and publication admission;
6. release, upload, deployment, and production-operation authorization; and
7. the broader adoption gate.

The earlier full-runtime `ExperimentalWorkflow*` child boundary remains distinct
from the SDK-owned candidate. Historical findings against that earlier surface
must not be relabeled as approval of the integrated candidate, while the later
candidate implementation must not be treated as owner acceptance.

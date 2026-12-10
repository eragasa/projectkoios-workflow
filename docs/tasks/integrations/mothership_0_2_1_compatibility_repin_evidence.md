# Mothership 0.2.1 compatibility repin evidence

> **Status:** historical evidence for the PR #20 pin. The current Workflow pin
> is recorded by the subsequent
> [repository Task transcript repin evidence](mothership_repository_task_transcript_repin_evidence.md).

## Scope

This record covers the dependency-only migration of Workflow PR #18 from
Mothership `projectkoios==0.2.0` at
`8e1ea2da3d6b3454129d4a5778f125c7cf0aa810` to
`projectkoios==0.2.1` at exact validated revision
`3ed348bb2dfd06ed5795ee2da836844007410035`.

Mothership PR #20 merged that exact revision as
`19c342457e419f54ae9f4a0b639c587ee4a90549`. The feature revision and merge
commit have identical tree `5357959933a2c4878909dcbb742afe34d37ad47c`.
The Mothership API delta from 0.2.0 is version metadata only: no callable,
record, schema, renderer, or wire-profile contract changed.

Workflow changed only dependency provenance and the checks and documentation
that assert it:

- root and SDK dependency requirements and exact `uv` source pins;
- `uv.lock`;
- CI wheel-metadata and isolated-source installation assertions;
- the SDK dependency-integrity test; and
- current SDK README, architecture, issue, and effectful-gate provenance.

No Task, Workflow, compiler, runtime, CPN, persistence, or effectful-contract
semantics changed. Workflow and SDK distribution versions remain `0.0.0` and
`0.2.0a1`, respectively.

## Validation

```text
uv lock --check: passed
uv sync --locked --all-packages --all-extras: passed
Ruff format check: 377 files already formatted
Ruff lint: passed
Root configured MyPy: 111 source files, no issues
SDK configured strict MyPy: 212 source files, no issues
Workflow service tests: 375 passed
Workflow SDK tests: 372 passed
SDK extracted-sdist tests: 372 passed
SDK wheel license and projectkoios==0.2.1 metadata check: passed
SDK/service wheel ownership check: passed
Isolated Mothership 0.2.1 + SDK + service wheel installation: passed
uv pip check in the isolated environment: passed
Mothership semantic-document profile and Workflow import smoke: passed
git diff --check: passed
```

`SOURCE_DATE_EPOCH=315532800` distribution construction produced:

| Artifact | SHA-256 |
| --- | --- |
| `projectkoios_workflow_sdk-0.2.0a1-py3-none-any.whl` | `3cb8c52b219033e2ca19816dc6b8221e23f24f48fe4c7e3dca23a952455df41a` |
| `projectkoios_workflow_sdk-0.2.0a1.tar.gz` | `fac43748cfe0d460e19cc9dd266c0a42d51ce6e7646aeaaa299ccfa524607934` |
| `projectkoios_workflow-0.0.0-py3-none-any.whl` | `b2b03f85e6377824ca79e9da4caa86abef273382cec4a0523f6417d9aa404fd4` |
| `projectkoios_workflow-0.0.0.tar.gz` | `840f0b4e69c43e51a7b526dbc56fc7a53cec1e90b676e6ae46ba0b5b66e86324` |

These hashes identify local validation artifacts only. They are not release or
publication identifiers.

## Downstream consequence

References main contains `projectkoios-rendering==0.1.0` pinned to Mothership
0.2.0. The separately authorized References repin must select exact Mothership
0.2.1 revision `3ed348bb2dfd06ed5795ee2da836844007410035`, then reconcile the
Workflow consumer work against the resulting Workflow PR #18 revision.

## Exclusions

This repin does not merge Workflow PR #18, release or publish a package,
authorize owner adoption, change effect execution authority, or deploy
anything.

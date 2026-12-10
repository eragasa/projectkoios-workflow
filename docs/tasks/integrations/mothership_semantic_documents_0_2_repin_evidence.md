# Mothership semantic-documents 0.2.0 repin evidence

## Scope

This record covers the dependency-only migration of Workflow PR #18 from
Mothership `projectkoios==0.0.0` at
`f7c21870d7557a1dc2a0c17f9ae3d9c2135ddfd2` to
`projectkoios==0.2.0` at exact semantic-document revision
`8e1ea2da3d6b3454129d4a5778f125c7cf0aa810`.

Mothership PR #19 merged that exact revision as
`6f4643a4582285f4d8442831757316b9e42f5f39`. The feature revision and merge
commit have the same tree,
`7ee803311ed76a588e8a3eec54385e620d8555b8`.

Workflow changed only dependency provenance and the checks and documentation
that assert it:

- root and SDK dependency requirements and exact `uv` source pins;
- `uv.lock`;
- the CI wheel-metadata and isolated-source installation assertions;
- the SDK dependency-integrity test; and
- current SDK README, architecture, issue, and effectful-gate provenance.

No Task, Workflow, compiler, runtime, CPN, persistence, or effectful-contract
semantics changed in this repin. Workflow and SDK distribution versions remain
`0.0.0` and `0.2.0a1`, respectively.

## Compatibility result

The exact Mothership 0.2.0 source retains the nominal Task and shared typed
serialization boundaries required by Workflow. It also exposes the canonical
`projectkoios.docs.semantic` replacement, including the
`projectkoios.docs.semantic-document:v1` profile.

The Workflow service and SDK wheels both declare `projectkoios==0.2.0`.
Workspace resolution, extracted SDK source-distribution resolution, and an
isolated wheel environment all selected exact Git revision
`8e1ea2da3d6b3454129d4a5778f125c7cf0aa810`.

## Validation

Validation used Python 3.14.6 and the locked workspace toolchain.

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
SDK wheel license and projectkoios==0.2.0 metadata check: passed
SDK/service wheel ownership check: passed
Isolated Mothership 0.2.0 + SDK + service wheel installation: passed
uv pip check in the isolated environment: passed
Mothership semantic-document profile and Workflow import smoke: passed
git diff --check: passed
```

`SOURCE_DATE_EPOCH=315532800` distribution construction produced:

| Artifact | SHA-256 |
| --- | --- |
| `projectkoios_workflow_sdk-0.2.0a1-py3-none-any.whl` | `268640fb28262a7e9fdee56fdf47eda58a2decf3320f91f18bd8c087ffc3872c` |
| `projectkoios_workflow_sdk-0.2.0a1.tar.gz` | `ff616aa532afbe9dc3177b8b0c63ff705cb88add7e3e8736b277d2640429c31e` |
| `projectkoios_workflow-0.0.0-py3-none-any.whl` | `66ea58c32fd21e4915d252ee53d27e773c45a61808c9aa191173ebd33191fcd6` |
| `projectkoios_workflow-0.0.0.tar.gz` | `7dd0d7589dc4bed741724b8a3aebe198874fb47c8b355f07be096421daa03b97` |

These hashes identify local validation artifacts only. They are not release or
publication identifiers.

## Downstream consequence

References PR #36 still pins Workflow revision
`5a04c1c26a8718de3fa701a27f04d6a8ed7fc516` and Mothership 0.0.0 at the prior
f7 revision. References PR #37 separately pins Mothership 0.2.0 at the exact
semantic-document revision above. A combined References consumer line must pin
the resulting Workflow PR #18 head and use one exact Mothership 0.2.0 source;
the two existing References branches must not be merged together unchanged.

## Exclusions

This repin does not merge Workflow PR #18 or either References consumer pull
request, release or publish a package, authorize owner adoption, change effect
execution authority, or deploy anything.

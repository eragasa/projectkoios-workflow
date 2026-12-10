# Mothership repository Task transcript repin evidence

## Scope

This record covers the dependency-only repin from Mothership
`projectkoios==0.2.1` revision
`3ed348bb2dfd06ed5795ee2da836844007410035` to exact `main` revision
`e04fd9a715f3cd8546186fec7fb07bbda41238b1`, tree
`b3b590181fdd34a31b886877887880263e58d316`.

Mothership PR #21 merged additive repository Task semantic-transcript support.
The source delta adds `projectkoios.repository.console` and its Python and
TypeScript request, result, and composer contracts. It does not change the
`projectkoios==0.2.1` version or the Task, typed-record, canonical
serialization, semantic-document, renderer, or wire-profile contracts consumed
by Workflow.

Workflow changed only dependency provenance and the checks and documentation
that assert it:

- root and SDK exact `uv` source pins;
- `uv.lock`;
- CI isolated-source installation and repository-console import smoke;
- the SDK dependency-integrity test; and
- current SDK README, architecture, issue, and effectful-gate provenance.

No Workflow Task, compiler, runtime, CPN, persistence, or effectful-contract
semantics changed. Workflow does not consume the repository Task transcript as
an execution contract or authority source. Workflow and SDK distribution
versions remain `0.0.0` and `0.2.0a1`, respectively.

## Validation

```text
uv lock: passed; projectkoios 0.2.1 pin updated 3ed348bb -> e04fd9a7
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
Isolated Mothership + SDK + service wheel installation: passed
uv pip check in the isolated environment: passed
RepositoryTaskTranscriptComposer isolated import smoke: passed
git diff --check: passed
```

An initial root test run found an ignored stale `__pycache__` directory under the
removed historical `projectkoios.workflow.petrinet.colored` route. Removing that
generated cache restored the clean-tree migration invariant; the final service
suite passed without a source correction.

`SOURCE_DATE_EPOCH=315532800` distribution construction produced:

| Artifact | SHA-256 |
| --- | --- |
| `projectkoios_workflow_sdk-0.2.0a1-py3-none-any.whl` | `3cb8c52b219033e2ca19816dc6b8221e23f24f48fe4c7e3dca23a952455df41a` |
| `projectkoios_workflow_sdk-0.2.0a1.tar.gz` | `dc8abfd855f074d5d543da859b8ac5563a88baded12fab5875c98c2584c0c5e8` |
| `projectkoios_workflow-0.0.0-py3-none-any.whl` | `b2b03f85e6377824ca79e9da4caa86abef273382cec4a0523f6417d9aa404fd4` |
| `projectkoios_workflow-0.0.0.tar.gz` | `5d97f90841c692b8371d37c8a09d282f3b85d99081aec06a0dfd40cd5dc781c0` |

These hashes identify local validation artifacts only. They are not release or
publication identifiers. The wheel hashes remain identical to the prior
Mothership 0.2.1 validation because the Workflow wheel contents and dependency
version metadata did not change; the source archives record the updated exact
Git provenance.

## Downstream consequence

Any consumer that reproduces this Workflow source candidate from Git must admit
Mothership revision `e04fd9a715f3cd8546186fec7fb07bbda41238b1` rather than
assuming that the unchanged `projectkoios==0.2.1` version identifies the same
source tree. Consumer adoption and artifact designation remain separately
reviewed operations.

## Exclusions

This repin does not publish a package, authorize owner adoption, make repository
Task transcripts executable, change source authority, create effect or
deployment authority, or deploy anything.

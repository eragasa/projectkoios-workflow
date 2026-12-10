# Mothership dependency merge-head repin evidence

## Scope

This evidence records the dependency-only update from reviewed Mothership
feature revision `f8309738d3c74f3c88602065bc153d8844dc274f` to owner-designated
Mothership PR #18 merge head
`f7c21870d7557a1dc2a0c17f9ae3d9c2135ddfd2`.

The new Mothership revision is merge commit
`f7c21870d7557a1dc2a0c17f9ae3d9c2135ddfd2`, tree
`90db3635643965a1522da3279ec2fbbca4af03d7`. Its parents are the reviewed
feature revision `f8309738d3c74f3c88602065bc153d8844dc274f` and current Mothership
`main` revision `29445edb74f0070f71e63eec07ba3cb940d43bdf`.

Workflow changed only dependency provenance and corresponding exact-pin
assertions/documentation:

- root and SDK `pyproject.toml` source pins;
- `uv.lock`;
- the CI isolated-source installation pin;
- the SDK exact-pin integrity test; and
- current SDK README, architecture, issue, and effectful-gate provenance.

No Task, Workflow, compiler, runtime, CPN, persistence, or effectful-contract
semantics changed in this repin.

## Validation

Validation used Python 3.14.6 and `uv 0.11.25`.

```text
uv sync --locked --all-packages --all-extras: passed
Ruff format check: 377 files already formatted
Ruff lint: passed
Root configured MyPy: 111 source files, no issues
SDK configured strict MyPy: 212 source files, no issues
Workflow service tests: 375 passed
Workflow SDK tests: 372 passed
Focused architecture/provenance/dependency checks: 18 passed
uv lock --check: passed
Exact root/SDK/CI/lock pin verification: passed
git diff --check: passed
SDK extracted-sdist tests: 372 passed
Wheel license, metadata, and SDK/service ownership checks: passed
```

`SOURCE_DATE_EPOCH=315532800` distribution construction produced:

| Artifact | SHA-256 |
| --- | --- |
| `projectkoios_workflow_sdk-0.2.0a1-py3-none-any.whl` | `55ea7a750c8cc24ab18b9d08fa616d08e09bbafb7768f8656dda2d53348556c1` |
| `projectkoios_workflow_sdk-0.2.0a1.tar.gz` | `4e04a23b2ff7c003cc38576131c129de66246e9b0561ff934d7cb6daa0af3c46` |
| `projectkoios_workflow-0.0.0-py3-none-any.whl` | `ac69e5fa56c05941f5d9d5759a671bfd6f3328bf7802ea01b12e3cf12fabf0d2` |
| `projectkoios_workflow-0.0.0.tar.gz` | `19ab472e85e6f258201300c530bdd6bbfae56afdfe9041e5be284769ebb5bc06` |
| exact Mothership `projectkoios-0.0.0-py3-none-any.whl` | `0e5b634655939b26c323af9975242be39ba42de6cce15e690ecf061a372add9b` |

A fresh Python 3.14 environment installed the exact Mothership wheel plus the
Workflow SDK and service wheels. `uv pip check` passed. Isolated imports verified
Mothership `Task`, `BaseTypedRecord`, SDK Task/Workflow nominal inheritance,
SDK firing records, `WorkflowCompiler`, effectful coordination, and Workflow
service runtime/persistence surfaces from the installed wheels.

These hashes identify local validation artifacts only. They are not release or
publication identifiers.

## Downstream exact-pin consequence

The References workflow-consumer acceptance branch pins exact Workflow revision
`8524307506a7811adc47524ab2b3dddd4737c62c` in its dependency sources, lock,
source constant, documentation, and test. Because this repin creates a new exact
Workflow revision, that References pin must move to the resulting Workflow PR
head before References can claim validation against the owner-designated
Mothership merge head.

No References repository file is changed by this Workflow dependency update.

## Exclusions

This repin does not merge either pull request, release or publish any package,
authorize owner adoption, change compatibility policy, or authorize effect
execution or deployment.

# Task/Workflow Slice 1 integration closure request

## Status and authorization boundary

This documentation-only request records the integration blocker found during the
read-only promotion review of Slice 1 commit
`181a42d5e9e686fd64aa7927aef27ae3dad78bd7` against primary
`master@4bf693af0967455a6625fc633ffc2ff7dd5a30b8` and the tracked
[Slice 1 bounded request](task_workflow_slice_1_bounded_request.md).

The operator authorized preparation of this request and the recommendation not
to cherry-pick Slice 1 yet. After the two integration designs were explained in
plain language, the operator selected the recommendation: keep Slice 1 isolated
now and use Design A when the public-API and Workflow self-consumption gates are
ready to open together. That selection authorizes documentation of Design A,
not its implementation.

The authorization does not permit changing source, package metadata, the
lockfile, CI, another task record, or any linked worktree. It also does not
authorize commit, push, public API promotion, owner adoption, upload, tag,
release, or deployment.

The current decision is exact: retain Slice 1 as an isolated, unreleased source
candidate on `work/task-workflow-sdk-slice-1`; do not integrate it into
`master` until the separately reviewed
[Design A master integration request](task_workflow_slice_1_master_integration_bounded_request.md)
closes the Workflow workspace dependency and CI contradiction below.

## Reviewed state

| Concern | Reviewed value |
| --- | --- |
| Primary branch | `master@4bf693af0967455a6625fc633ffc2ff7dd5a30b8` |
| Slice 1 commit | `181a42d5e9e686fd64aa7927aef27ae3dad78bd7` |
| Slice 1 parent | `e4c9f333fa824a626dcef323fcfbb1bd52db6fe9` |
| Slice 1 branch | `work/task-workflow-sdk-slice-1` |
| Candidate distribution | `projectkoios-workflow-sdk==0.2.0a1` |
| Frozen carried contract | `WORKFLOW_SDK_VERSION == "0.1.0a1"` |
| Current Workflow runtime requirement | `projectkoios-workflow-sdk==0.1.0a1` |
| Review outcome | `CHANGES_REQUIRED` for integration; isolated Slice 1 checks passed |
| Review operation | read-only virtual application and scratch builds only |

The Slice 1 parent is an ancestor of current primary and no intervening primary
commit changes `sdk/`. The Slice 1 patch therefore applies cleanly to a scratch
archive of current primary. Clean application is not sufficient for integration
because the installed-distribution graph remains inconsistent.

## Exact integration blocker

The repository currently has one SDK workspace member and one root Workflow
runtime dependency:

| File or surface | Current primary/Slice 1 combination | Integration effect |
| --- | --- | --- |
| `sdk/pyproject.toml` | Slice 1 changes the SDK distribution to `0.2.0a1` | The workspace member is the unreleased candidate. |
| `pyproject.toml` | Workflow requires exactly `projectkoios-workflow-sdk==0.1.0a1` | Installing the workspace candidate violates Workflow wheel metadata. |
| `uv.lock` | Retains SDK `0.1.0a1` | Exact `uv sync --locked` rejects the virtually integrated tree as stale. |
| `.github/workflows/ci.yml` | Selects `projectkoios_workflow_sdk-0.1.0a1-*.whl` | The license step finds no SDK wheel after a `0.2.0a1` build. |
| isolated install gate | Runs `pip check` | A refreshed scratch lock installs `0.2.0a1`, then `pip check` reports that Workflow requires `0.1.0a1`. |

Changing only the lockfile is invalid: it preserves contradictory Workflow
metadata. Changing the Workflow requirement to `0.2.0a1` is also not an
implicit maintenance correction because the accepted
[implementation and compatibility plan](task_workflow_contract_implementation_plan.md)
states that the unreleased candidate is not an owner dependency before the
public-API promotion gate. The existing
[SDK alpha self-consumption evidence](sdk_alpha_self_consumption_evidence.md)
separately binds Workflow to the frozen `0.1.0a1` distribution.

The Slice 1 bounded request explicitly forbids root owner-file changes and says
to stop and return a revised documentation request if another file is required.
This document is that stop-boundary record; it does not widen Slice 1.

## Current coexistence decision

Until a later gate selects another design, coexistence is branch-isolated:

1. `master` retains the frozen, self-consumed `0.1.0a1` SDK dependency and its
   current lock/CI behavior.
2. `work/task-workflow-sdk-slice-1` retains the unreleased `0.2.0a1` candidate
   and its carried byte-compatible `0.1.0a1` surface.
3. Slice 1 is not cherry-picked, merged, rebased, or rebuilt as `0.1.0a1`.
4. The Slice 2, 3, and 4 branches and request drafts receive no integration or
   adoption authority from Slice 1 validation.
5. No owner repository, Workflow runtime path, or released artifact consumes the
   new candidate records.
6. The existing `projectkoios.workflow.sdk` import root remains reserved; no
   alternative distribution or import root is introduced by this closure.

This branch isolation is a development boundary, not a release strategy or a
claim that long-lived divergence is desirable.

## Selected design and rejected alternative

The operator selected Design A for future integration. The selection does not
open its prerequisites or authorize file changes.

### Selected Design A — promote Workflow self-consumption to `0.2.0a1`

This design would update the Workflow runtime requirement, workspace lock, and
CI artifact expectations together. It is valid only after the public-API and
Workflow self-consumption gates decide that depending on the candidate
distribution is permitted even if Workflow continues to use only the carried
alpha surface.

At minimum, a future bounded request would need to name and justify changes to:

```text
pyproject.toml
uv.lock
.github/workflows/ci.yml
```

It must also decide root version nomenclature, supported candidate imports,
module export policy, compatibility promises, and rollback to the frozen alpha.
It does not by itself authorize Simulations, Ingestion, KSD, or another owner to
adopt the candidate.

### Unselected Design B — isolate candidate packaging from the frozen-alpha workspace

This design would keep Workflow installed against exact `0.1.0a1` while
building and testing `0.2.0a1` outside the root workspace dependency graph. It
requires an explicit source/build topology for the frozen alpha because the
current workspace points the distribution name at `sdk/`, whose candidate
metadata is `0.2.0a1`.

A future request must identify the exact immutable `0.1.0a1` source or artifact,
workspace/source configuration, CI commands, package indexes or local artifact
policy, and all changed files. It must not invent a second import root, silently
vendor an untracked wheel, or resolve the contradiction by disabling `pip
check`.

Design B is broader build-topology work and is not presumed preferable merely
because it avoids immediate Workflow dependency promotion.

## Selection rationale

Design A preserves the existing distribution, import root, and workspace
topology while making the runtime requirement, lock, CI, and installed metadata
agree. Design B would add a second build topology and frozen-artifact source
without a current product requirement. The candidate therefore remains
branch-isolated until Design A's prerequisites are closed.

The selection is a planning decision, not implementation authorization.

## Rejected shortcuts

The following operations do not close the blocker and remain unauthorized:

- cherry-picking Slice 1 and accepting failing CI;
- updating only `uv.lock`;
- weakening or deleting `pip check`;
- changing the CI wheel glob without reconciling installed metadata;
- claiming the embedded `WORKFLOW_SDK_VERSION == "0.1.0a1"` makes the
  `0.2.0a1` distribution satisfy an exact `0.1.0a1` package requirement;
- rebuilding changed candidate source under the frozen `0.1.0a1` version;
- adding a second distribution or import root without revisiting the accepted
  package-identity decision;
- treating a source-visible candidate type as a promoted API or owner-adopted
  dependency; or
- integrating stacked Slice 2–4 commits before Slice 1 integration is closed.

## Required evidence for a later integration request

Whichever design is selected, the future bounded request must require all of the
following on a clean virtual or authorized integration of current primary:

- exact changed-file scope and patch whitespace validation;
- locked workspace synchronization without rewriting the lock during CI;
- Ruff formatting and lint for root and SDK source/tests;
- root and SDK Mypy under their maintained configurations;
- complete root and SDK tests, including unchanged frozen-alpha tests;
- root and SDK sdist/wheel builds;
- two fixed-input byte-identical SDK candidate wheels;
- complete SDK wheel member, `RECORD`, license, metadata, and unconditional
  dependency checks;
- a fresh Python 3.14 installation of every built runtime wheel;
- `pip check` with the exact installed Workflow and SDK versions;
- isolated imports proving the carried `0.1.0a1` surface and candidate import
  decisions;
- proof that no changed source is represented or published as `0.1.0a1`;
- rollback instructions for the selected dependency/workspace transition; and
- renewed review where the selected design changes public API, owner dependency,
  or adoption claims.

Passing those checks would establish only repository integration readiness. It
would not authorize upload, release, owner migration, effects, child lifecycle,
or deployment, and it would not pass the separate
[broader adoption gate](broader_adoption_gate.md).

## Reversibility and protected next operation

This document adds no runtime or artifact state. Before a later authorized
integration, Slice 1 remains reversible by deleting its branch-only candidate
commit without changing primary or the frozen alpha artifact.

The selected
[Design A master integration request](task_workflow_slice_1_master_integration_bounded_request.md)
names the exact future files, entry gates, and validation commands. Until those
entry gates are closed and implementation is separately authorized:

```text
SelectedDesign: A
IntegrationReadiness: NOT_READY
OperatorRequest: NONE
```

No commit or push is requested by this document.

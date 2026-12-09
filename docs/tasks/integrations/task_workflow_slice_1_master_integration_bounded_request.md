# Task/Workflow Slice 1 master integration bounded request

## Status and authorization boundary

This is the documentation-only bounded request for the operator-selected
Design A from the
[Slice 1 integration closure](task_workflow_slice_1_integration_closure_request.md).
In plain language, Design A means that when Slice 1 is eventually integrated,
the Workflow distribution and its SDK workspace member move together to SDK
`0.2.0a1`; the repository does not try to maintain installed SDK `0.1.0a1` and
`0.2.0a1` simultaneously.

The operator authorized selection and documentation of this design, not its
implementation. The integration gate remains closed. This request does not
authorize changing source, package metadata, `uv.lock`, CI, tests, another task
record, or a linked worktree. It also does not authorize cherry-pick, merge,
rebase, commit, push, public API promotion, external owner adoption, upload,
tag, release, or deployment.

## Why this request exists

Slice 1 commit `181a42d5e9e686fd64aa7927aef27ae3dad78bd7` is valid as a standalone
SDK candidate, but applying it alone to current primary produces this package
version contradiction:

```text
SDK workspace distribution:       projectkoios-workflow-sdk==0.2.0a1
Workflow runtime requirement:      projectkoios-workflow-sdk==0.1.0a1
current lock and CI wheel pattern:  projectkoios-workflow-sdk==0.1.0a1
```

Exact CI synchronization then rejects the stale lock. Refreshing only the lock
installs SDK `0.2.0a1`, after which `pip check` rejects the Workflow wheel's
exact `0.1.0a1` requirement. Design A closes all three declarations together.

## Gate state and entry conditions

**Gate state: closed.** Implementation may be requested only after all of these
conditions are recorded:

1. A public-API promotion decision explicitly permits Workflow to depend on the
   `0.2.0a1` distribution and decides supported candidate imports, module
   `__all__` policy, root version nomenclature, final codec exposure, and
   compatibility language.
2. If that promotion decision requires any SDK source change beyond exact Slice
   1 commit `181a42d5e9e686fd64aa7927aef27ae3dad78bd7`, this request is revised and
   reviewed rather than silently widened.
3. Workflow self-consumption review accepts replacing its exact runtime
   requirement `projectkoios-workflow-sdk==0.1.0a1` with
   `projectkoios-workflow-sdk==0.2.0a1` while preserving the carried alpha
   behavior it currently uses.
4. The frozen
   [Slice 0 alpha witness](task_workflow_slice_0_frozen_alpha_witness.md)
   remains unchanged; no changed candidate source is represented or rebuilt as
   `0.1.0a1`.
5. Current primary and Slice 1 are re-reviewed for ancestry, SDK conflicts, and
   exact changed-file scope. Any primary SDK change after
   `master@4bf693af0967455a6625fc633ffc2ff7dd5a30b8` requires refreshing this
   request's evidence.
6. The operator separately authorizes the exact implementation operation and
   separately decides any later commit or push.

Opening this gate does not authorize Simulations, Ingestion, KSD, or another
owner repository to depend on SDK `0.2.0a1` or use the new candidate records.

## Exact future operation

After the gate opens and separate implementation authorization is granted,
perform only this coherent integration:

1. apply the exact Slice 1 commit diff to the then-authorized primary target;
2. change Workflow's runtime requirement in root `pyproject.toml` from exact
   SDK `0.1.0a1` to exact SDK `0.2.0a1`;
3. refresh `uv.lock` with the repository-pinned `uv==0.11.25`, admitting only
   the expected workspace SDK version change;
4. change the CI SDK wheel selection from `0.1.0a1` to `0.2.0a1`;
5. make the installed-wheel smoke check assert both:
   - distribution metadata is `projectkoios-workflow-sdk==0.2.0a1`; and
   - the carried frozen root constant remains
     `WORKFLOW_SDK_VERSION == "0.1.0a1"`;
6. run the complete validation in this request; and
7. stop for review without committing or pushing unless those Git operations
   receive separate authorization.

The two version assertions are intentionally different. Distribution metadata
identifies the candidate package; the embedded root constant remains part of
the carried frozen-alpha contract and is not rewritten by this integration.

## Exact file scope

### Exact Slice 1 files to integrate

```text
sdk/README.md
sdk/pyproject.toml
sdk/src/python/projectkoios/workflow_sdk/_task_contract_serialization.py
sdk/src/python/projectkoios/workflow_sdk/_task_contract_validation.py
sdk/src/python/projectkoios/workflow_sdk/identities.py
sdk/src/python/projectkoios/workflow_sdk/payloads.py
sdk/tests/fixtures/workflow_sdk_0_1_0a1_vectors.json
sdk/tests/test_sdk_alpha_compatibility.py
sdk/tests/test_task_contract_slice_1.py
```

These files must match the reviewed Slice 1 commit unless an entry-gate review
explicitly revises this request.

### Additional existing files allowed to change

| File | Exact permitted change |
| --- | --- |
| `pyproject.toml` | Change only the runtime requirement from `projectkoios-workflow-sdk==0.1.0a1` to `projectkoios-workflow-sdk==0.2.0a1`. Do not change the root package version, Python floor, build backend, optional dependencies, or workspace topology. |
| `uv.lock` | Refresh from the authorized tree with `uv==0.11.25`. Under the reviewed current tree, the expected semantic change is only the editable `projectkoios-workflow-sdk` package version from `0.1.0a1` to `0.2.0a1`; unrelated package upgrades or resolution changes require stopping. |
| `.github/workflows/ci.yml` | Change the standalone SDK wheel glob to `projectkoios_workflow_sdk-0.2.0a1-*.whl` and add an installed-distribution metadata assertion for `0.2.0a1` while retaining the embedded root-constant assertion for `0.1.0a1`. Do not weaken locked sync, tests, typing, lint, license inspection, isolated installation, or `pip check`. |

### Files forbidden in this integration

Every other file is forbidden unless this request is revised and reviewed. In
particular, do not change:

```text
sdk/src/python/projectkoios/workflow_sdk/__init__.py
sdk/src/python/projectkoios/workflow_sdk/_validation.py
sdk/src/python/projectkoios/workflow_sdk/firing.py
sdk/src/python/projectkoios/workflow_sdk/integration.py
sdk/src/python/projectkoios/workflow_sdk/serialization.py
sdk/src/python/projectkoios/workflow_sdk/py.typed
sdk/tests/test_sdk_alpha.py
src/python/**
tests/**
```

Do not modify the unapproved `work/sdk-boundary-remediation` worktree or the
Slice 2, 3, and 4 worktrees or request drafts.

## Exact compatibility effect

If later authorized and completed:

- Workflow and the workspace SDK install as a consistent pair using SDK
  distribution `0.2.0a1`;
- Workflow continues to exercise only the carried alpha contract unless a
  separately accepted source change says otherwise;
- the existing `projectkoios.workflow.sdk` import root remains unchanged;
- `WORKFLOW_SDK_VERSION` remains exactly `0.1.0a1` until the public-API decision
  explicitly replaces its meaning;
- frozen alpha classes, codecs, canonical bytes, validation, root exports, and
  module exports remain exact under the Slice 1 profile;
- the new candidate payload records remain unused by Workflow runtime and
  external owners; and
- no release or owner adoption follows from repository integration.

The Workflow wheel's `Requires-Dist` metadata must name exact SDK `0.2.0a1`, so
an isolated installation and `pip check` agree with the actual SDK wheel in the
same build.

## Required validation

Run validation on a clean authorized integration or a scratch archive that
contains the exact proposed tree.

### Source and workspace

- verify the authorized primary and Slice 1 commit identities;
- verify exact changed-file scope and `git diff --check`;
- run `uv sync --locked --all-packages --all-extras` without rewriting the
  lockfile;
- require the root dependency, lock entry, built SDK metadata, and CI wheel
  expectation all identify SDK `0.2.0a1`; and
- require the embedded `WORKFLOW_SDK_VERSION` to remain `0.1.0a1`.

### Static and behavioral checks

- run maintained Ruff formatting for root and SDK paths;
- run Ruff lint for all root and SDK source/tests;
- run root Mypy and strict SDK Mypy;
- run complete root tests;
- run complete SDK tests, including the unchanged 14-test frozen-alpha suite;
  and
- require all Slice 1 canonical, nominal-type, import-closure, malformed-input,
  and frozen-vector checks to pass.

### Packaging and installation

- build root and SDK source distributions and wheels;
- build the SDK candidate wheel twice from clean fixed inputs and require exact
  byte equality;
- inspect every SDK wheel member and every `RECORD` row;
- verify the packaged Apache-2.0 license and `License-Expression`;
- verify no unconditional SDK runtime dependency;
- install all runtime wheels into a fresh Python 3.14 environment without
  selecting an external SDK version;
- run `pip check` and require no incompatibility;
- under `python -I`, verify Workflow imports, SDK imports, installed SDK
  distribution `0.2.0a1`, and embedded carried contract `0.1.0a1`; and
- label every resulting artifact local, unreleased, and noncanonical.

No network owner, artifact store, calculator, service runtime, child effect, or
deployment is invoked by this validation.

## Stop conditions

Stop without repair or scope widening when:

- the public-API or Workflow self-consumption prerequisite remains unresolved;
- current primary changes any SDK file after the reviewed target;
- Slice 1 no longer applies cleanly;
- lock refresh changes anything beyond the expected SDK workspace version under
  otherwise fixed inputs;
- root wheel metadata and installed SDK version differ;
- any frozen-alpha test, byte vector, export inventory, or validation outcome
  changes;
- implementation requires another file;
- `pip check` fails;
- a test requires weakening or skipping; or
- an owner adoption, release, commit, or push is proposed as an implied part of
  this integration.

Return a revised documentation request instead of widening the operation.

## Reversibility

Before release or external adoption, the integration is reversible by restoring
the three integration files, removing the exact Slice 1 additions, and
restoring the four allowed existing SDK files to their pre-Slice-1 bytes. The
frozen `0.1.0a1` artifact remains independently identified and is not rebuilt.
There is no database, retained-record, network, owner-repository, or deployment
rollback.

## Requested authorization

No implementation authorization is requested yet because the entry gate is
closed. The current state is:

```text
SelectedDesign: A
GateState: CLOSED
IntegrationReadiness: NOT_READY
OperatorRequest: NONE
```

When all entry conditions are recorded, a future operator request may ask for
only the exact local integration and validation above. Commit and push remain
separate protected operations.

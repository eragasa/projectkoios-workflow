# WF-ISSUE-0019 — Mothership Task subclass dependency artifact

- **Kind:** dependency
- **Status:** BLOCKED_BY_DEPENDENCY
- **Workflow-local scope:** SDK Task nominal inheritance and canonical serialization
- **Authoritative owner:** Mothership `projectkoios`

## Problem or question

Which exact immutable Mothership artifact supplies the accepted `projectkoios.tasks.base.Task` nominal root required by the proposed concrete Workflow SDK `Task` and its `Workflow` specialization?

## Current evidence

The prior Workflow workspace source pin, `eef4c16a32b8e2acc2ffef8724ea81cad4566c03`, contained `projectkoios.tasks` document support but no `projectkoios.tasks.base` module. With explicit operator authorization, the development workspace, SDK workspace, lockfile, and CI source-install check were repinned to Mothership commit `95d44ffaa8cb03700120c92b395cbc2bc8e6367e`, tree `17cf61198ac17b560fd68f3978132f7b1720ddf3`, which retains the frozen slotted `projectkoios.tasks.base.Task` foundation, moves Mothership Python sources/tests to `python/src` and `python/test`, and supplies the owner-controlled `projectkoios.json_schema` model-first DataObject JSON Schema generation contract without a legacy alias.

`uv lock` and `uv sync --all-packages --all-extras` fetched and built that exact Git source successfully. An isolated in-memory feasibility probe demonstrated a frozen slotted concrete SDK Task subclass that also inherits `BaseTypedRecord`, a `Workflow` specialization, canonical typed-JSON round trip, inherited Mothership validation, nominal membership, and explicit pickle rejection.

This proves development-source compatibility only. The Git source pin is not a designated SDK dependency artifact, Mothership release, or external-owner adoption statement. Workflow does not own Mothership versioning, tagging, release, or artifact policy.

## Consequence

The development workspace can now import and validate the proposed nominal Task hierarchy without a duplicate Task root or compatibility shim. Publication, reproducible artifact validation, and external adoption remain blocked because the SDK still lacks an exact owner-supplied Mothership artifact statement corresponding to the development source pin.

## Alternatives and recommendation

Keep the subclass architecture as an unreleased candidate and use the exact development source pin only for separately authorized local implementation and validation. Do not prescribe a Mothership version or tag, copy the Task implementation into Workflow, designate the Git checkout as a release artifact, or claim external adoption. Before artifact designation, repeat subclass, serialization, no-pickle, sdist, wheel, and isolated-install validation against the exact owner-supplied dependency artifact.

Composition rather than inheritance remains an architecture fallback only if the Mothership owner rejects subclassing or the supplied nominal type cannot satisfy the reviewed immutable serialization boundary. Selecting that fallback requires a separate architecture decision rather than an implementation convenience.

## Resolution gate

The Mothership owner supplies an exact immutable artifact/source statement containing the accepted `projectkoios.tasks.base.Task` contract. Workflow records the supplied evidence without changing Mothership policy, installs that exact artifact in isolation, proves the reviewed subclass and serialization invariants, updates its dependency declaration to the owner-supplied requirement, and obtains fresh technical review before implementation adoption.

## Affected architecture

The SDK package architecture under [`../sdk/task/`](../sdk/task/), concrete `Task` under [`../sdk/task/Task/`](../sdk/task/Task/), `Workflow` under [`../sdk/workflow/Workflow/`](../sdk/workflow/Workflow/), SDK serialization, distribution provenance, and the broader adoption gate are affected.

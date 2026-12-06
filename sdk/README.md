# projectkoios-workflow-sdk

Consumer integration SDK candidate for the Project Koios CPN workflow platform.

This unreleased `0.2.0a1` source candidate carries the exact frozen
`0.1.0a1` pure-firing contract and begins a separately gated Task/Workflow
contract. The first bounded candidate slice adds only role-free Task payload
metadata and the exact six-field domain payload reference. The second bounded
candidate slice adds closed immutable Task/Workflow definition snapshots,
content-derived definition identities, and sealed owner source bases. The third
bounded candidate slice adds only direct-module plan/link identity types used by
a Workflow-owned deterministic, non-executing compiler. The fourth bounded
candidate slice adds direct-module-only admitted-input/export records, narrow
child-run create/observe DTO variants, private deterministic codecs, and nominal
creator/observer validation ABCs. It does not invoke an owner, create or observe
a child run, issue authority, resolve payloads, or add orchestration/persistence.
Model-originated intent remains untrusted declarative definition data: no
model-supplied code,
callbacks, imports, expressions, paths, registries, resources, or deployment
authority are accepted or executed. It does not add execution, effects,
persistence, child runtime behavior, or owner adapters. These candidate types
are not root-exported, promoted, released, or adopted by an owner.

The frozen `0.1.0a1` surface retains its exact root constants, immutable
standard-library records, nominal runtime-enforced abstract base classes,
validation, and strict canonical JSON bytes. In particular,
`WORKFLOW_SDK_VERSION == "0.1.0a1"` remains the embedded version of that carried
contract; installed candidate distribution metadata is separately
`0.2.0a1`.

The unreleased `0.2.0a1` Task/Workflow candidate depends on
`projectkoios==0.0.0`, with the workspace and standalone SDK `uv` source pinned
to Mothership revision `eef4c16a32b8e2acc2ffef8724ea81cad4566c03`, and
delegates typed canonical mapping serialization to the Mothership
`projectkoios.serialization` foundation. Candidate identity
preimages and full child-run records therefore use that foundation's sorted,
indented UTF-8 representation with a terminal newline, while retaining their
own closed fields, byte/depth bounds, semantic validation, and exact canonical
re-encoding checks. Candidate objects explicitly reject Python pickle; canonical
JSON is their only supported identity-bearing persistence and transport format.
The frozen `0.1.0a1` codec and bytes are unchanged.

## Candidate compatibility and use

### Child-run candidate guide

The [child-run candidate guide](docs/child_run_candidate.md) contains executable
conformance evidence for **unreleased candidate direct imports**. It is not a
supported public API or production integration recommendation and does not
authorize owner adoption. SDK-root and child-run-package-root discovery remain
unchanged; candidate names remain available only from their explicit leaf
modules.

Every candidate surface may change or be removed before public API promotion or
a stable release. The package provides no effect lifecycle, scheduler, worker
daemon, registry database, persistence, authority issuance, artifact resolution,
or production compatibility promise.

This package is for local integration development and conformance fixtures only.
It must not be used for production execution, external effects, credential or
authority transfer, private payload transfer, or as a substitute for
authoritative CPN marking and occurrence history. Source visibility does not
authorize owner adoption.

The authoritative architecture and gate evidence are maintained in
`docs/architecture/projectkoios/workflow/sdk/` and
`docs/tasks/integrations/` in the parent repository.

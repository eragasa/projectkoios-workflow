# Historical `projectkoios.workflow.sdk.source` implementation proposal

> **Status:** superseded and non-normative.

## Responsibility

The earlier implementation proposal used separate execution-role ABCs that referenced Mothership Tasks. The accepted direction instead uses nominal inheritance from `projectkoios.tasks.base.Task`, so this path must not be implemented or retained as a shim.

Implementation work should follow the active package documents under `../task/`, `../task/child/`, `../task/boundary/`, `../workflow/`, and `../workflow/child/`. Those packages preserve Mothership Task semantics while adding immutable CPN fragment authoring, composition, and child-run boundary contracts.

This historical document supplies no authorization for reflection, metaclass discovery, aggregate exports, compatibility imports, or duplicate Task records.

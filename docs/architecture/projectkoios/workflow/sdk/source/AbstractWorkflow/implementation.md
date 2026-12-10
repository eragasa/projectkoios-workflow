# Historical `AbstractWorkflow` implementation proposal

## Responsibility

The earlier proposal used an abstract execution-role hierarchy separate from Mothership Tasks. The implementation target is now the nominal `sdk.workflow.Workflow` Task specialization described under `../../workflow/`.

Workflow construction uses the inherited immutable named child Task mapping, while the service compiler owns flat CPN lowering and child-plan bindings. No implementation should provide `AbstractWorkflow`, inherit from the historical `AbstractTask`, or decode historical names as compatibility variants.

# `projectkoios.workflow.compilation.definitions` architecture

## Responsibility

The definitions module owns frozen Workflow execution snapshots produced from external role declarations. It erases live Python ownership while retaining exact external Mothership Task references, Workflow execution identities, routes, composition, and compiler inputs. It does not own or reproduce Task objective, inputs, outputs, acceptance, non-goals, or graph semantics.

`TaskDefinition` is a legacy candidate name for the parent-visible execution-role projection root. An atomic variant names one pure or effectful execution route. `WorkflowDefinition` is the composite execution variant and retains ordered role instances plus explicit child input/export contracts. Definitions are compiler inputs, not canonical Tasks, markings, runs, deployment bindings, handlers, or providers.

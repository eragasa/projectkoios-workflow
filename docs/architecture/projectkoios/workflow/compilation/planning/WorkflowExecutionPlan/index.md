# `WorkflowExecutionPlan`

## Responsibility

`WorkflowExecutionPlan` is the immutable declaration of one compiled SDK
`Workflow`. It closes the Workflow content identity, canonical flat
`CpnDefinition`, execution profile, flattened Task occurrence and method
bindings, separately compiled child-Workflow plan references, retained domain
payload bindings, and compiler evidence.

It contains no live owner Task, handler, provider, effect, authority, repository,
run, marking, or process-local handle. Selected pure firer descriptors and their
integration manifests are immutable semantic records, not live implementations.
A child Workflow plan remains a separate run target; deployment binding is also
separate.

## Current bounded candidate

`ExperimentalWorkflowPureActionExecutionPlan` and its input/CPN extensions close
only one pure Task route under the existing `pure-action` terminology.
They retain selected-binding, source-mapping, output-mapping, definition, and
candidate execution-profile evidence. Their schemas and identities remain
unchanged compatibility evidence.

These records do not implement Task-definition closure, Workflow composition,
workflow-backed Tasks, child delivery, complete CPN profile closure, or the full
CPN-bindings contract.

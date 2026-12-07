# `projectkoios.workflow.sdk.source` implementation

## Responsibility

Provide nominal runtime-enforced source ABCs, not structural protocols. The
candidate relationship is `AbstractWorkflow(AbstractTask)`: every Workflow execution role can occupy one role position in a parent composition, while an atomic role cannot claim Workflow composition behavior. The names do not transfer canonical Task ownership from `projectkoios.tasks`.

A final definition constructor validates exact built-in fields, exact external Task references, immutable role-instance order, unique identities, route closure, and child definition references. It returns frozen Workflow execution definitions and retains no owner object,
callable, handler, firer, repository, provider, path, or payload body.

Atomic role declarations distinguish pure `Firer` execution from effectful lifecycle execution. Workflow declarations instead provide composition and
child export contracts. They do not pretend that a complete child Workflow is
an atomic provider call. Direct and indirect self-nesting are rejected.

Historical `ksdft2effmass` Task/Workflow source patterns are migration evidence,
not a class layout to copy. Simulations' nominal QE/VASP Task records and
handlers are provider-specialization evidence. Exact APIs are accepted only
after both owner shapes pass adapters and dependency checks.

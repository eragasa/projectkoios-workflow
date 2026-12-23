# `WorkflowEffectfulRunResult`

## Responsibility

`WorkflowEffectfulRunResult` is the immutable ephemeral result of one engine
coordination call. Its `WorkflowEffectfulRunResultKind` separates Workflow
settlement and progress from linked owner outcomes, waiting, repository
conflict, repository indeterminacy, incompatibility, and technical error.

A paused result carries the exact non-success SDK outcome kind and compact owner
reference without renaming that outcome. A failed technical result carries a
failure reference and stable code but no owner-state claim. A progressed result
names only routing or effectful-success history commitment.

The result is not generic history, owner evidence, a deployment status, or an
authorization token. Durable truth remains in `RunHistory` and the owner journal.

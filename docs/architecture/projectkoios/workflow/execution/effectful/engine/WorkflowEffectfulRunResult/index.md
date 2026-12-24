# `WorkflowEffectfulRunResult`

## Responsibility

`WorkflowEffectfulRunResult` is the immutable ephemeral result of one engine
coordination call. Its `WorkflowEffectfulRunResultKind` separates Workflow
settlement and progress from linked owner outcomes, waiting, repository
conflict, repository indeterminacy, incompatibility, and technical error.

A paused result carries the exact non-success SDK outcome kind and compact owner
reference without renaming that outcome. A pre-start waiting result may carry
the exact `TaskMethodPreparationDisposition` and
`StartAuthorizationAdmissionKind` observed by the current call. Those fields
explain why no public start occurred; they are not durable grants or owner
outcomes.

The result is not generic history, owner evidence, a deployment status, or an
authorization token. Durable truth remains in `RunHistory`, current application
grants, and the owner journal.

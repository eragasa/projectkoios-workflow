# `TaskMethodPreparationResult`

## Responsibility

`TaskMethodPreparationResult` is the nominal Workflow-owned record returned by
`TaskMethodHost.prepare`. It carries the exact owner-retained SDK intent and one
closed `TaskMethodPreparationDisposition` derived by the operation owner from
its durable attempt journal.

The result separates retention from start eligibility. Only
`NEWLY_REGISTERED_PRISTINE` can contribute to the current call's pre-start
fence. Duplicate registration, prior claim, prior effect entry, prior outcome,
and indeterminate evidence are affirmative reasons to stop with zero public
starts. The result does not confer application authorization or owner authority.

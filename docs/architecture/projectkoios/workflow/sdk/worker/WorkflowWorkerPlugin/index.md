# `WorkflowWorkerPlugin`

## Responsibility

`WorkflowWorkerPlugin` is the existing nominal composition root for pure
`Firer` implementations loaded in an isolated optional worker environment. It
supplies one canonical manifest source and the exact pure implementations named
by that manifest.

It is not the effectful Task-method host. It cannot register arbitrary commands,
discover other plugins, mutate plans or markings, dispatch effects, persist
intents, schedule work, mint authority, or select work outside its advertised
pure capability scope.

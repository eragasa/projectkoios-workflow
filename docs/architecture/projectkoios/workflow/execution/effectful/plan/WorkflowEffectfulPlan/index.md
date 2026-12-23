# `WorkflowEffectfulPlan` architecture

## Responsibility

`WorkflowEffectfulPlan` is the nominal effectful-only admission boundary for one
exact compiler closure. Its `execution_plan` property resolves the declared root
member, `definition` and `execution_profile` expose exact retained compiler
artifacts, and `effectful_task_method_binding()` maps one selected binding to an
exact compiler-owned implementation object.

A `None` binding lookup means internal routing because unsupported pure and
child routes were rejected during construction. The class grants no permission
to prepare or start an owner operation and carries no mutable execution state.

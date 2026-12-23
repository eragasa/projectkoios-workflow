# `WorkflowEffectfulPlan` implementation

## Responsibility

Construction is the only admission operation. It uses exact nominal type checks,
canonical terminal-place ordering, closure-root lookup, profile correlation, and
literal route partition checks. The derived binding index uses the root plan's
existing objects rather than reconstructing equal values.

`effectful_task_method_binding()` requires an exact `CpnBinding` and performs a
transition-name lookup over the immutable index. It returns no adapter, host, or
callable. The class is a runtime view and does not duplicate the compiler plan's
standard serialization contract.

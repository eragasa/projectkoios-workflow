# Historical `AbstractTask` implementation proposal

## Responsibility

The earlier proposal called for a separate nominal ABC with an external Task reference. That approach is no longer the implementation target because it would preserve an unnecessary parallel execution-role root beside the Mothership Task family.

The active implementation must subclass `projectkoios.tasks.base.Task`, validate inherited semantic fields through the owner type, and add only Workflow SDK CPN fragments and canonical boundaries. No `AbstractTask` class, import alias, decoding alias, or compatibility constructor should be implemented.

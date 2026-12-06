# `SnakesExecutionEngine` implementation

## Responsibility

Implement `SnakesExecutionEngine` as a nominal final service over a restricted adapter, not as a subclassable domain extension point. Construction receives the closed profile and factory dependencies through runtime-enforced abstract base classes.

Every operation validates canonical inputs, reconstructs a fresh ephemeral net, performs no persistence or scheduling, projects canonical outputs, and releases the live net. Failures use closed Workflow-owned categories for invalid profile input, incompatible SNAKES behavior, unavailable binding, firing failure, and projection failure.

The first tests compare enablement and firing with the existing native conformance oracle and one trusted Simulations net. No production reliance is allowed until the pinned fork and license gates close.

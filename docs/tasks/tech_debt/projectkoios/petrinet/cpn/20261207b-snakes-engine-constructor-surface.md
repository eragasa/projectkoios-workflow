# Simplify the SNAKES engine constructor surface

- **Task identity:** `20261207b-snakes-engine-constructor-surface`
- **Status:** queued after `20261207a-identifier-module-and-field-layout`
- **Owner:** `projectkoios-workflow`
- **Scope:** `projectkoios.petrinet.snakes.engine`

## Problem

`SnakesExecutionEngine.__init__` accepts a profile validator, net converter, mode converter, firing converter, and conformance checker, but immediately rejects any object whose exact type is not the built-in final spike class. The parameters advertise extension points that the reviewed restricted profile intentionally does not support.

## Required outcome

Keep only the nominal runtime-loader boundary as a caller-supplied dependency:

```python
SnakesExecutionEngine(runtime_loader=...)
```

Construct the final restricted-profile collaborators internally. Tests may inspect the collaborators through behavior, but production construction must not imply unsupported validator, converter, or checker interchangeability.

Do not replace the runtime-loader ABC with `typing.Protocol`. Do not add a generic factory, service locator, plugin registry, or package-initializer exports.

## Preservation boundary

Preserve exact enablement, firing, audit, provenance, optional-dependency, and fail-closed behavior. This task changes only the Python construction surface and internal wiring.

## Validation

- constructor boundary and nominal runtime-loader tests;
- complete restricted-boundary and real-SNAKES vectors;
- full Workflow and SDK suites;
- Ruff, mypy, build, clean-wheel tests, and `git diff --check`.

## Closure condition

The public constructor exposes only genuine interchangeable dependencies, and the exact restricted-profile collaborators remain final internal policy owners.

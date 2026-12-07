# Add canonical firing-input construction from selection

- **Task identity:** `20261207f-firing-input-from-selection`
- **Status:** queued after `20261207e-keyword-only-complex-records`
- **Owner:** `projectkoios-workflow`
- **Scope:** `CpnFiringInput`

## Problem

Callers constructing `CpnFiringInput` must repeat the selected transition, selected binding, directive reference, enablement result, and selection result. Those values are already related by the closed selection result, so repetition creates avoidable mismatch states and fixture boilerplate.

## Required outcome

Provide one canonical construction path such as:

```python
CpnFiringInput.from_selection(
    definition=definition,
    predecessor_marking=marking,
    enablement_result=enablement,
    selection_result=selection,
    external_output_binding=external_outputs,
)
```

The constructor derives the transition identifier, selected binding, and optional directive content identity from the validated selection result. It fails closed when the enablement, selection, definition, or predecessor marking do not agree.

Do not add a mutable builder, generic dictionary input, implicit binding selection, external effect, or fallback firing behavior.

## Preservation boundary

Preserve the immutable `CpnFiringInput` record, canonical firing-result identities, validation order, failure codes, and SNAKES/native conformance. The new path removes caller repetition; it does not weaken revalidation by the firer.

## Validation

- successful deterministic and directed-selection construction vectors;
- mismatched definition, marking, enablement, selection, and external-output rejection;
- migration of production callers and fixtures;
- full Workflow, SDK, and SNAKES suites plus static and packaging checks.

## Closure condition

Production callers no longer manually repeat values already owned by the selection result, and impossible combinations fail before firing.

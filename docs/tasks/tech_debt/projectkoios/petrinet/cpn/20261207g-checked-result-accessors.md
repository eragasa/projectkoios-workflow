# Add checked accessors for closed CPN results

- **Task identity:** `20261207g-checked-result-accessors`
- **Status:** queued after `20261207f-firing-input-from-selection`
- **Owner:** `projectkoios-workflow`
- **Scope:** enablement, selection, and firing result records

## Problem

Closed result variants correctly retain optional payload fields, but callers repeatedly perform `None` checks and local assertions before using successful bindings, selected bindings, successor markings, or firing audits. This obscures the domain operation and duplicates failure handling.

## Required outcome

Add explicit checked accessors with narrow return types:

- `CpnEnablementResult.require_bindings()`;
- `CpnSelectionResult.require_selected_binding()`;
- `CpnFiringResult.require_successor()`; and
- `CpnFiringResult.require_audit()`.

Each accessor returns the exact nonoptional payload for the successful variant and raises one closed, documented API exception for the wrong variant. It must not change the stored result shape, convert a failure into success, or discard structured failure information.

The exception name and owning module must be specific to closed outcome access rather than a generic utility error. Package initializers remain free of re-exports.

## Preservation boundary

Preserve result construction, canonical bytes, content identities, failure records, outcome enums, and replay semantics. Existing explicit field access remains available unless a later separately reviewed task removes it.

## Validation

- success and wrong-variant accessor tests;
- static return-type evidence without caller casts;
- full Workflow, SDK, and SNAKES suites;
- Ruff, mypy, build, clean-wheel imports, and `git diff --check`.

## Closure condition

Successful result consumption is concise and statically nonoptional, while failure access remains explicit and structured.

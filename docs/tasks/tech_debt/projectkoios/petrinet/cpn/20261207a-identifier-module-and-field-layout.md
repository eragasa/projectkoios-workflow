# Refactor CPN identifier modules and field vocabulary

- **Task identity:** `20261207a-identifier-module-and-field-layout`
- **Status:** queued; first item in the CPN API refactoring sequence
- **Owner:** `projectkoios-workflow`
- **Scope:** `projectkoios.petrinet.cpn`

## Problem

The concrete classes now distinguish owner-scoped identifiers, content identities, names, and semantics versions, but their owning modules and record fields still retain the earlier generic identity layout. For example, `CpnPlaceIdentifier` is declared in `markings.py`, while records still expose fields such as `place_identity`. This makes the corrected class vocabulary harder to discover and causes annotations such as `firer_identity: CpnTransitionFirerVersion` to contradict themselves.

## Required outcome

Organize each subject-specific identifier beneath a subject package and focused leaf module. Representative targets are:

- `cpn/definition/identifier.py`;
- `cpn/marking/identifier.py`;
- `cpn/arc/identifier.py`;
- `cpn/color/identifier.py`;
- `cpn/place/identifier.py`;
- `cpn/transition/identifier.py`;
- `cpn/token/identifier.py`; and
- `cpn/binding/variable/name.py`.

An owning object exposes `.identifier`; a reference to another subject uses `<subject>_identifier`. A transition-local variable exposes `.name`, while references use `variable_name`. Content-derived identities and semantics versions must likewise live under their semantic owner rather than a generic registry module.

Every new package initializer remains documentation-only. Callers import from the owning leaf module; no `__all__`, bulk re-export, compatibility alias, or root registry is introduced.

## Preservation boundary

Preserve canonical JSON bytes, historical represented-state labels, content-identity domains and values, validation behavior, ordering, and semantic results. Python module, class, parameter, and attribute names may change. Explicit codecs and stable preimage-field mappings must retain historical canonical field labels where Python attribute names change.

The frozen Workflow SDK is outside this task and remains byte-for-byte unchanged.

## Validation

- focused nominality and package-boundary tests;
- canonical vector and content-identity parity;
- full Workflow and SDK suites;
- Ruff, mypy, compileall, build, clean-wheel imports, and `git diff --check`;
- source-mirrored architecture updates and Mermaid rendering.

## Closure condition

The code reads in subject terms such as `definition.identifier`, `arc.place_identifier`, and `binding_assignment.variable_name`; every declaration has one focused owning module; and no canonical byte or identity changes.

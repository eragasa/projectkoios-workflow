# Correct CPN name, identifier, and field vocabulary

- **Task identity:** `20261207b-identifier-field-vocabulary`
- **Status:** complete; awaiting separate commit authorization
- **Owner:** `projectkoios-workflow`
- **Scope:** Python record, parameter, and diagnostic vocabulary under `projectkoios.petrinet.cpn`

## Problem

The concrete classes distinguish owner-scoped lexical names, runtime identifiers, content identities, and semantics versions, but earlier record fields retained generic identity or identifier vocabulary. Examples include `place_identity: CpnPlaceName`, `variable_identity: CpnBindingVariableName`, and `firer_identity: CpnTransitionFirerVersion`. These annotations contradict their field names and make call sites harder to read.

## Required outcome

A lexical CPN declaration exposes `.name`; a reference to it uses `<subject>_name`. Runtime objects such as markings and identified tokens expose `.identifier`, and references to them use `<subject>_identifier`. A transition-local symbol uses `variable_name`. A bound variable/value pair is modeled as `CpnBindingVariable(name, value)` and exposed through `binding.variables`.

Representative corrections include:

- `CpnDefinition.identity` → `name`;
- `CpnMarking.identity` → `identifier`;
- lexical definition-member `identity` fields → `name`;
- `definition_identity` → `definition_name`;
- `marking_identity` → `marking_identifier`;
- `place_identity` → `place_name`;
- `transition_identity` → `transition_name`;
- `arc_identity` → `arc_name`;
- `color_identity` → `color_name`;
- `token_identity` → `token_identifier`;
- `variable_identity` → `variable_name` for transition-local symbol references;
- `CpnBindingAssignment` → `CpnBindingVariable`;
- `CpnBinding.assignments` → `CpnBinding.variables`;
- bound-variable fields become `name` and `value`;
- semantic implementation fields ending in `_identity` → `_version`; and
- failure-record `identity` fields → `result_identity`.

Fields that genuinely contain canonical content identities retain `identity`, including result identities and references such as `enablement_result_identity` and `directive_identity`.

Update Python enum-member and diagnostic terminology where needed, but retain stable serialized enum values when they participate in canonical records.

## Preservation boundary

Preserve validation behavior, ordering, and semantic results. The bounded lexical-name correction intentionally changes typed canonical JSON field names and therefore refreshes affected content identities and exact byte oracles. In particular, existing canonical binding representations retain their established `assignments`, `variable`, and `value` keys and historical digest preimages.

Add no compatibility properties, aliases, duplicate fields, alternate encodings, or package-initializer exports. The frozen Workflow SDK remains byte-for-byte unchanged.

Do not repeat or alter the package topology completed by the preceding task. Keyword-only constructors, firing-input factories, checked-result accessors, and SNAKES surface changes remain separately queued.

## Validation

- focused nominality and field-vocabulary tests;
- refreshed canonical vectors and deterministic content identities;
- absence of obsolete Python field and parameter names outside explicit historical-label maps;
- full Workflow and SDK suites;
- focused canonical CPN and real-SNAKES suites;
- Ruff, mypy, compileall, builds, clean-wheel imports, Mermaid rendering, and `git diff --check`.

## Validation evidence

- Workflow suite: 598 passed.
- Frozen SDK suite: 176 passed, including a clean self-contained sdist run.
- Canonical CPN suite: 211 passed.
- Restricted real-SNAKES suite: 48 passed.
- Installed-wheel real-SNAKES engine vectors: 35 passed.
- Ruff format and lint passed.
- Mypy passed for 172 Workflow source files and 41 SDK source files.
- Compileall, distribution builds, wheel/sdist semantic inventory, clean base-wheel import without SNAKES, SDK wheel metadata, architecture tests, 33 Petri-net Mermaid renders, and `git diff --check` passed.

## Closure condition

The code reads in subject terms such as `definition.name`, `arc.place_name`, `binding.variables`, `variable.name`, and `firing_audit.firer_version`; runtime markings and identified tokens retain identifier vocabulary.

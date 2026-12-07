# Correct CPN identifier and field vocabulary

- **Task identity:** `20261207b-identifier-field-vocabulary`
- **Status:** complete; awaiting separate commit authorization
- **Owner:** `projectkoios-workflow`
- **Scope:** Python record, parameter, and diagnostic vocabulary under `projectkoios.petrinet.cpn`

## Problem

The concrete classes distinguish owner-scoped identifiers, content identities, names, and semantics versions, but many record fields still retain the earlier generic identity vocabulary. Examples include `place_identity: CpnPlaceIdentifier`, `variable_identity: CpnBindingVariableName`, and `firer_identity: CpnTransitionFirerVersion`. These annotations contradict their field names and make call sites harder to read.

## Required outcome

An owning object exposes `.identifier`; a reference to another subject uses `<subject>_identifier`. A transition-local symbol uses `variable_name`. A bound variable/value pair is modeled as `CpnBindingVariable(name, value)` and exposed through `binding.variables`.

Representative corrections include:

- `CpnDefinition.identity` → `identifier`;
- `CpnMarking.identity` → `identifier`;
- definition-member `identity` fields → `identifier`;
- `definition_identity` → `definition_identifier`;
- `marking_identity` → `marking_identifier`;
- `place_identity` → `place_identifier`;
- `transition_identity` → `transition_identifier`;
- `arc_identity` → `arc_identifier`;
- `color_identity` → `color_identifier`;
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

Preserve the Project Koios typed canonical JSON established by the package-decomposition task, its content-identity domains and values, validation behavior, ordering, and semantic results. Explicit semantic mappings must keep serialized field names stable where Python attribute names change. In particular, existing canonical binding representations retain their established `assignments`, `variable`, and `value` keys and historical digest preimages.

Add no compatibility properties, aliases, duplicate fields, alternate encodings, or package-initializer exports. The frozen Workflow SDK remains byte-for-byte unchanged.

Do not repeat or alter the package topology completed by the preceding task. Keyword-only constructors, firing-input factories, checked-result accessors, and SNAKES surface changes remain separately queued.

## Validation

- focused nominality and field-vocabulary tests;
- canonical vector and content-identity parity;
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

The code reads in subject terms such as `definition.identifier`, `arc.place_identifier`, `binding.variables`, `variable.name`, and `firing_audit.firer_version`, while every historical canonical byte and content identity remains unchanged.

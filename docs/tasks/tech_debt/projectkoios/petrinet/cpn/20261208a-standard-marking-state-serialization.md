# Use standard Project Koios serialization for CPN marking state

- **Task identity:** `20261208a-standard-marking-state-serialization`
- **Status:** complete; awaiting separate commit authorization
- **Owner:** `projectkoios-workflow` during CPN incubation
- **Source scope:** `projectkoios.petrinet.cpn.marking.state` and the experimental Workflow marking-profile adapter

## Concrete consumer pressure

The first task-automation consumer requires durable CPN markings without depending on the internal `pure_action` compilation representation. The former marking codec combined generic CPN state mapping, Workflow profile ownership, custom canonical JSON, bounds, and reconstruction in one module.

No released or retained consumer depends on the unreleased v0 marking mapping. This task therefore selects the current `identifier` vocabulary and standard Project Koios typed JSON rather than preserving legacy field names or bytes.

## Implemented boundary

- Add `CpnMarkingState` as the generic typed mapping for one `CpnMarking`.
- Use current fields such as `identifier`, `definition_identifier`, `place_identifier`, `color_identifier`, and `token_identifier`.
- Preserve anonymous multiplicity, identified tokens, all closed `CpnValueKind` values, canonical marking order, and bounded collection reconstruction.
- Delegate JSON normalization, tuple representation, duplicate-key rejection, and canonical formatting to `BaseTypedRecord` and Project Koios serialization.
- Keep the Workflow profile identity and size bound in a thin profile adapter.
- Advance the unreleased Workflow profile from `experimental-cpn-marking-json:0` to `experimental-cpn-marking-json:1`.
- Reject retired v0 field names rather than adding aliases or compatibility maps.

## Exclusions

- No definition-codec migration.
- No generic serializer hierarchy, registry, or service locator.
- No frozen SDK change.
- No production SNAKES adoption.
- No task-automation coordinator implementation in this task.
- No commit, push, release, or deployment authorization.

## Validation

- Exact standard Project Koios JSON vector for current-vocabulary marking state.
- Exact reconstruction of anonymous and identified tokens, scalar values, and tuple-backed string sequences.
- Closed-schema rejection for retired names and unknown token fields.
- Existing Workflow representation, replay, and safety tests.
- Full Workflow, Ruff, mypy, compileall, architecture, package, and clean-install checks before commit authorization.

## Validation evidence

- Full Workflow suite: 602 passed.
- Frozen SDK suite and clean self-contained SDK sdist: 176 passed.
- Ruff lint and formatting passed for production and tests.
- Mypy passed for 173 Workflow source files and 41 SDK source files.
- Compileall and architecture documentation checks passed.
- All 33 Petri-net Mermaid diagrams rendered.
- Workflow and SDK wheels and source distributions built successfully.
- Wheel and sdist inventory included `projectkoios/petrinet/cpn/marking/state.py`.
- A clean base-wheel environment round-tripped generic and Workflow-profile marking state without installing SNAKES.
- `git diff --check` passed and frozen SDK source remained unchanged.

## Completion condition

Task automation can persist generic CPN marking state through `CpnMarkingState` without importing a `pure_action` representation implementation, while the Workflow profile adapter contains only profile ownership, a byte bound, and delegation to the standard typed serialization boundary.

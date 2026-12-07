# Decompose the canonical CPN API into semantic packages

- **Task identity:** `20261207a-semantic-package-decomposition`
- **Status:** semantic package decomposition committed at `49049fb`; shared semantic-base consolidation committed at `d2ca723`; owner-scoped base path correction validated locally with commit authorization pending
- **Owner:** `projectkoios-workflow`
- **Scope:** Python module topology under `projectkoios.petrinet.cpn`

## Problem

The canonical CPN implementation is distributed across broad modules such as `enablement.py`, `selection.py`, and `firing.py`. Those modules combine result identities, records, failures, semantic versions, services, audits, and construction inputs. The flattened layout hides semantic ownership and prevents direct paths such as `enablement.result.identity`.

The API is unreleased, so preserving this topology would create avoidable later migration cost.

## Required outcome

Replace compound or mixed-responsibility modules with semantic package paths. Representative required paths are:

- `identifier/owner_scoped.py`;
- `definition/identifier.py`;
- `marking/identifier.py`;
- `arc/identifier.py`;
- `color/identifier.py`;
- `place/identifier.py`;
- `transition/identifier.py`;
- `token/identifier.py`;
- `binding/variable/name.py`;
- `enablement/result/identity.py`;
- `enablement/result/record.py`;
- `selection/directive/identity.py`;
- `selection/directive/record.py`;
- `selection/result/identity.py`;
- `selection/result/record.py`;
- `firing/result/identity.py`;
- `firing/result/record.py`;
- `firing/input.py`;
- `firing/audit.py`;
- `expression/evaluator/version.py`;
- `expression/evaluator/service.py`;
- `ordering/policy/version.py`;
- `transition/enabler/version.py`;
- `transition/enabler/service.py`;
- `binding/selector/version.py`;
- `binding/selector/service.py`;
- `transition/firer/version.py`; and
- `transition/firer/service.py`.

Failure records and other cohesive operation-specific declarations must receive similarly explicit owning paths. Avoid generic `models.py`, `records.py`, `utils.py`, or compatibility modules that become replacement dumping grounds. A leaf named `record.py` is permitted only beneath an already specific semantic path such as `enablement/result/record.py`.

Every package initializer is documentation-only. Callers import declarations directly from owning leaf modules. Do not add `__all__`, bulk re-exports, compatibility aliases, dynamic imports, or public import registries.

## Bounded change

Preserve every public class name, field name, constructor signature, enum member and value, validation result, ordering decision, and semantic result.

The unreleased spike has no retained consumers. Content-identity preimages therefore migrate from private raw `json.dumps` helpers and historical `ksdft2effmass` labels to `projectkoios.serialization` typed canonical JSON and `projectkoios.petrinet.cpn` domains. Deterministic identities and dependent experimental Workflow vectors are regenerated; no compatibility hash layer is retained.

Do not perform the queued field-vocabulary correction, keyword-only conversion, firing-input factory, checked-result accessors, SNAKES collaborator renaming, or engine-constructor simplification in this task.

The frozen Workflow SDK is outside scope and remains byte-for-byte unchanged.

## Implementation sequence

1. Record the clean baseline, canonical vectors, package inventory, and frozen SDK hashes.
2. Introduce focused packages and documentation-only initializers.
3. Move shared semantic bases, identifiers, names, content identities, semantic versions, records, and services without renaming them.
4. Update production imports one semantic area at a time: definitions and values, enablement, selection, firing, validation, SNAKES adaptation, then Workflow consumers.
5. Update maintained tests to import every declaration from its owning leaf while preserving evidence identifiers and assertions.
6. Update source-mirrored architecture and direct-import examples.
7. Prove that no legacy module or compatibility alias remains.

## Validation

- deterministic typed canonical JSON and regenerated content-identity vectors;
- public class-name, field-name, constructor-signature, and enum parity;
- direct owning-module import tests and legacy-module absence tests;
- dependency-direction and documentation-only initializer tests;
- full Workflow and frozen SDK suites;
- focused canonical CPN and real-SNAKES integration suites;
- Ruff, mypy, compileall, sdist and wheel builds, clean base import without SNAKES, clean installed-wheel SNAKES vectors, and `git diff --check`;
- source-mirrored architecture validation and Mermaid rendering.

## Validation evidence

- Workflow suite: 598 passed.
- Frozen SDK suite: 176 passed.
- Focused canonical CPN suite: 211 passed.
- Focused SNAKES adapter suite: 48 passed.
- Clean installed-wheel SNAKES engine vectors: 35 passed.
- Ruff passed for production and maintained tests.
- mypy passed for 172 production source files.
- `compileall`, sdist, wheel, wheel inventory, clean base-wheel import without SNAKES, architecture tests, and `git diff --check` passed.
- All 17 CPN architecture Mermaid diagrams rendered successfully.

## Closure condition

The canonical CPN API is navigable through semantic package paths such as `enablement.result.identity`, all initializers remain documentation-only, shared base dataclasses own their common lexical fields, validation, domains, and semantic keys, content identities use Project Koios typed-record serialization and Project Koios domains, semantic behavior remains unchanged, and the next field-vocabulary task can operate without another module-topology migration.

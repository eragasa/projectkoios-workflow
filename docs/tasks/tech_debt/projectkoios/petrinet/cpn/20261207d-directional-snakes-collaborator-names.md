# Make SNAKES collaborator direction explicit

- **Task identity:** `20261207d-directional-snakes-collaborator-names`
- **Status:** queued after `20261207c-snakes-engine-constructor-surface`
- **Owner:** `projectkoios-workflow`
- **Scope:** `projectkoios.petrinet.snakes`

## Problem

Several collaborator names do not state their source and target. `SnakesNetTranslator` does not say that it converts canonical CPN records into an ephemeral SNAKES net, and `SnakesConformanceOracle` is a checker rather than the semantic oracle itself. The native CPN implementation supplies the comparison oracle.

## Required outcome

Adopt directional names with explicit semantic ownership. The current recommendation is:

- `SnakesNetTranslator` → `CpnToSnakesNetConverter`;
- `SnakesExpressionCompiler` → `CpnToSnakesExpressionCompiler`;
- `SnakesProfileValidator` → `CpnSnakesProfileValidator`; and
- `SnakesConformanceOracle` → `CpnSnakesConformanceChecker`.

Place each declaration in a focused subject module or package. Package initializers remain documentation-only and callers import directly from the owning leaf module. Add no compatibility aliases because the surface is unreleased.

## Preservation boundary

Preserve the exact optional SNAKES revision, restricted expression globals, profile rejection behavior, canonical conversion, complete audit comparison, and clean base installation without SNAKES.

## Validation

- exact class/module ownership tests;
- absence of legacy names and aliases;
- full adapter, Workflow, and SDK suites;
- Ruff, mypy, build, clean-wheel imports, Mermaid rendering, and `git diff --check`.

## Closure condition

Every collaborator name states either the conversion direction or the exact comparison responsibility without implying unsupported authority or extensibility.

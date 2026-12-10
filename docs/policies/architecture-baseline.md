# Architecture Baseline

## Purpose

This document records the current observed architecture.

It is not a list of decisions.

It is not a refactor plan.

It is a baseline for future reviews.

## Observed modules

| area | modules/files | notes |
|---|---|---|
| core/schema | — | Not implemented; the current Petri-net pilot is not Project Koios core schema. |
| runtime | — | Workflow-run runtime, persistence, and dispatch are not implemented. |
| UI | — | Not implemented or owned here. |
| Petri-net/backend | `python/src/projectkoios/petrinet/cpn/` | Unreleased canonical pure CPN kernel shipped by the standalone Workflow SDK distribution with actual `Cpn*` declarations in focused modules. |
| adapters | `src/python/projectkoios/petrinet/snakes/` | Optional experimental exact-revision SNAKES adapter; production adoption is not authorized. |
| tests | `python/tests/projectkoios/petrinet/cpn/`, `tests/projectkoios/petrinet/snakes/`, `tests/test__CpnNamingMigrationProvenance.py` | Canonical behavior, naming migration, restricted adapter, real-SNAKES parity, and historical provenance checks. |

## Observed dependency edges

| source | target | status |
|---|---|---|
| `projectkoios.petrinet.cpn` modules | sibling canonical CPN modules | intended internal relative imports |
| `projectkoios.petrinet.cpn` | Python standard library | intended |
| `projectkoios.petrinet.cpn` | Workflow runtime/adapters/applications | prohibited and tested absent |
| `projectkoios.petrinet.snakes` | canonical CPN modules and optional exact SNAKES runtime | experimental, fail closed |

## Known problems

| id | area | issue | status | next action |
|---|---|---|---|---|
| D-001 | identity | Canonical `Cpn*` classes retain the historical `ksdft2effmass.petrinet.colored.*` content-identity domains. | intentional migration compatibility | Decide any future domain-version migration separately from the Python naming migration. |
| D-002 | core boundary | No Petri-independent Project Koios core schema exists. | open | Define and accept the core contract before adding an adapter. |
| D-003 | consumer migration | No managed research project consumes the shadow package. | open | Build a separately reviewed adapter and shadow replay before transfer. |

## Current target assumption

The working assumption is:

Core schema should remain independent of runtime, UI, Petri-net backends, process-mining libraries, and external adapters.

This assumption can be changed only by human decision.

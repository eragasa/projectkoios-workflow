# Harden the Project Koios SNAKES fork for Workflow consumption

- **Task identity:** `20261206b-projectkoios-fork-hardening`
- **Status:** deferred pending cross-repository task routing
- **Implementation owner:** `projectkoios-snakes`
- **Recording repository:** `projectkoios-workflow`
- **Source scope:** `projectkoios.petrinet.snakes` consuming the external `snakes` namespace
- **Observed branch:** `dev/python-3.14-baseline`
- **Observed revision:** `c959528c3b35c12563b7ba291ca036e1ebb58f7e`

## Current debt

Workflow has selected a restricted SNAKES adapter as the candidate production colored-Petri-net firing boundary, but the maintained fork currently has only a narrow Python 3.14 regression baseline. Workflow must not rely on the fork in production until its maintained revision, regression scope, packaging, licensing, and release boundary are independently reviewable.

The owner repository currently has `PROJECTKOIOS.md` maintenance instructions but no `AGENTS.md`. Future delegated work must read the applicable repository instructions and must not infer missing policy.

## Objective

Prepare `projectkoios-snakes` as a reviewable exact dependency for the restricted `projectkoios.petrinet.snakes` adapter while preserving upstream SNAKES semantics and the `snakes` import namespace.

This record is a deferred cross-repository task pointer. Implementation belongs in `projectkoios-snakes`, not in Workflow. It must be adopted or replaced by the owner repository once cross-repository task routing is defined; it must not become a second mutable task authority.

## Required owner work

- [ ] Establish the tracked owner task and repository-local instruction boundary before implementation.
- [ ] Register `projectkoios-snakes` in the Project Koios repository map with non-adoption wording.
- [ ] Record the maintained branch, upstream baseline, compatibility policy, and release policy.
- [ ] Expand regression coverage for typed tokens, enabled modes, cyclic firing, independent branches, joins, guards, read arcs, inhibitor behavior where supported, and failure cases exercised by Workflow.
- [ ] Preserve SNAKES semantics unless a concrete Project Koios compatibility defect justifies a documented adjacent source change.
- [ ] Verify wheel and sdist contents, distribution identity `projectkoios-snakes`, import namespace `snakes`, and inclusion of required LGPL notices.
- [ ] Review dynamic expressions, declarations, plugins, PNML, and pickle as trusted-code facilities; do not claim that the fork itself makes untrusted inputs safe.
- [ ] Produce one exact reviewed revision for Workflow to pin.
- [ ] Run independent technical and licensing/package-boundary review before Workflow dependency adoption.

## Production consumption gate

An optional exact experimental spike pin may precede this task, but Workflow may rely on the fork in production only after the owner work provides:

- an exact immutable revision;
- passing maintained regression evidence;
- documented maintained branch and release policy;
- reviewed LGPL packaging treatment;
- repository-map registration;
- confirmation that live SNAKES objects, pickle, plugins, arbitrary imports, unrestricted expressions, and untrusted PNML remain outside Workflow persistence and ingestion boundaries; and
- parity evidence for at least one trusted Simulations net.

## Validation expected in the owner repository

- Maintained Python test suite on the supported Python baseline.
- Wheel and sdist build plus clean-install import smoke tests.
- Artifact inspection for distribution metadata, package contents, and license notices.
- Exact origin, branch, upstream baseline, and revision checks.
- Diff review proving that inherited-source edits carry the required Project Koios rationale.

## Non-goals

- Harden SNAKES by adding fork implementation code in `projectkoios-workflow`.
- Port SNAKES to TypeScript.
- Treat arbitrary Python expressions, plugins, pickle, or PNML as safe untrusted formats.
- Move Workflow scheduling, persistence, effects, restart, or replay into SNAKES.
- Authorize production dependency adoption, commit, push, release, deployment, or owner migration.

## Transfer condition

When cross-repository tasking is established, the `projectkoios-snakes` owner must adopt this scope into one tracked owner task or explicitly replace it with an equivalent bounded task. Workflow then retains only the stable owner-task reference and dependency evidence; this deferred pointer is marked superseded rather than maintained as a competing active task.

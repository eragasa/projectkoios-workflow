# `projectkoios.workflow.cpn.snakes` implementation

> **Status: architecture phase; no dependency or migration authorization.**

## Responsibility

Implement the adapter as a narrow Workflow-owned layer over the pinned
`projectkoios-snakes` distribution. Do not fork SNAKES behavior into Workflow
or expose live SNAKES classes through public Workflow contracts.

The first implementation slice must provide:

1. a closed restricted-profile validator;
2. deterministic reconstruction from one canonical net definition and marking;
3. canonical enumeration of enabled transition bindings;
4. firing of one explicitly selected binding;
5. projection of the exact consumed, read, and produced token occurrences;
6. canonical successor-marking reconstruction; and
7. parity tests against one existing trusted Simulations net.

Runtime-enforced adapter and repository boundaries use nominal abstract base
classes rather than structural protocols.

The first slice excludes:

- untrusted PNML;
- pickle or live-object persistence;
- arbitrary Python guard or arc evaluation;
- dynamic imports, plugins, or user callables;
- SNAKES-owned scheduling, persistence, effects, retries, or child runs;
- distributed marking locks; and
- retirement of the native kernel before conformance evidence exists.

Dependency adoption remains gated on broader `projectkoios-snakes` regression
coverage, exact revision pinning, repository registration, maintained
branch/release policy, and LGPL packaging review.

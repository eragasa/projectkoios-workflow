# `projectkoios.workflow.persistence` architecture

## Responsibility

Persistence owns durable append-only events, canonical definition and plan bytes, canonical marking revisions, selected SNAKES binding evidence, token reservations, phase occurrences, attempts, dispatch outbox records, retained effect results, technical review results, independently issued human decision references and their admission firings, provenance projections, and integrity verification. It preserves uncertainty rather than converting an acknowledgement failure into absence.

Owner artifacts, private payloads, and private locators remain outside this
store. Workflow retains only bounded typed references and content identities.

The experimental SQLite pure-action repository is a purpose-built durable candidate for predecessor reservation and atomic pure-firing commit. The iterative development slice requires a separate bounded schema that atomically commits each canonical SNAKES firing and marking, retains external results before admission, and replays without reinvoking effects. It must not store live SNAKES objects or Pi transcripts.

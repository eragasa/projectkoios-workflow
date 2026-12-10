# `WorkflowEngine` implementation

## Responsibility

Implement a deterministic library coordinator over one exact plan, selected CPN
binding, and immutable runtime values. Historical pure-action services remain
bounded evidence, but a database-backed engine service is not required by the
generic architecture.

The engine branches first on `TaskMethodRouteKind`. A `PURE` method validates
one exact pure binding and admitted `Firer` result. An `EFFECTFUL` method
constructs an immutable intent from the exact effectful plan binding and later
validates one correlated `EffectfulTaskMethodOutcome`. A child `Workflow`
remains a separately compiled and correlated boundary rather than another enum
member.

For effectful methods, the engine performs no owner effect. A consuming host may
persist and transfer the intent, execute under its own authority, and return an
outcome. The engine admits `SUCCEEDED` to the declared result path; retains
rejected, known-not-applied, or failed-after-apply evidence without fabricating
success; and blocks automatic redispatch for `AMBIGUOUS`. Replay consumes the
retained outcome and never calls the host again. The bounded library functions
in `projectkoios.workflow.runtime.effectful_task_methods` construct intents from
exact semantic plan bindings, reject substituted binding or runtime
correlation, validate descriptor-compatible outcomes, and admit only a
validated success payload or unit result. They contain no effect executor,
dispatcher, repository, or retry decision.

For child Workflows, retain exact child intent and plan correlation, preserve
separate state and replay, and admit only an exact terminal delivery. Parent and
child transitions remain separate.

The implemented experimental path below is compatibility evidence for one pure
method and retains its existing `pure-action` names and bytes. It does not define
the effectful host boundary or make Workflow persistence, scheduling, or worker
services mandatory. Owner-specific executables, credentials, resources, native
requests, arrays, and private evidence stores remain outside plans and compact
state.

## Experimental predecessor-reservation candidate

`ExperimentalWorkflowPureActionReservationService` is a bounded candidate for
the pre-invocation and post-invocation current-state checks. It accepts only an
exact reconstructed, repository-authorized input aggregate rather than
independently supplied raw inputs. Immediately before reservation it reloads
each opaque source reference and compares its source-owner revision, evidence,
and exact payload. It content-identifies the current v0 reservation shape over
the plan, deployment binding, selection evidence, input admission, source
authorization, request, predecessor marking/revision, occurrence, and attempt.
Earlier v0 experimental reservation shapes remain reconstructable. A nominal
repository ABC owns atomic predecessor reserve and revalidate operations.

The included in-memory repository is thread-safe, non-durable software evidence.
It admits at most one distinct reservation per net-instance predecessor, treats
an exact replay as idempotent, and rejects stale, conflicting, absent, or known
consumed reservations. Its whole-predecessor lock granularity is deliberately
conservative. A separate nominal source-repository ABC preserves owner storage
ownership and closed uncertainty outcomes; Workflow retains only bounded
references and content identities. A production owner adapter, CPN firing,
atomic reservation consumption, successor persistence, and replay remain outside
this candidate. In particular, the candidate exposes no standalone consume
operation: reservation consumption must later share the accepted atomic boundary
with CPN firing and persistence.

## Experimental owner-invocation candidate

`ExperimentalWorkflowPureActionInvocationService` bounds the next phase. It
accepts only the exact repository-authorized aggregate and successful
reservation result. Before invoking an owner it reloads all source observations,
revalidates the predecessor, validates the nominal worker integration against
its retained manifest, resolves the exact request-selected firer, and repeats
both current-state checks after that live integration lookup.

The service invokes the SDK's concrete `Firer.fire()` boundary, canonically
round-trips the closed result, contains worker and provider exceptions, and
repeats source and predecessor revalidation after every owner call, including a
call that raises. The owner receives a separate canonical request copy, and an
attempt to mutate it is contained as an invocation error. Owner rejection,
owner failure, pre-invocation staleness,
post-invocation staleness, worker rejection, invocation error, mapping rejection,
and current mapped success remain distinct content-identified outcomes. Only a
current SDK success reaches the exact plan-selected output mapper.

This v0 invocation candidate produces a candidate external CPN binding only. It
does not claim invocation durability or exactly-once dispatch. The compiled
transition is still supplied to the service and must be closed authoritatively
by the eventual complete execution plan.

## Experimental pure-CPN-firing candidate

`ExperimentalWorkflowPureActionFiringService` correlates a mapped invocation
outcome with the exact authorized inputs, active reservation, selected-binding
evidence, supplied flat definition, and supplied predecessor marking. It repeats
source and predecessor revalidation before constructing
`CpnFiringInput`, invokes the provenance-bound pure
`CpnTransitionFirer`, and revalidates again after computation.

The CPN firer remains authoritative for definition and marking validation,
enablement and selection replay, external-output assignment and color
validation, token-occurrence reconstruction, output evaluation, audit, and
successor derivation. A CPN rejection, unexpected firing exception,
pre-computation stale state, post-computation stale state, and current candidate
success remain distinct outcomes. Direct outcome reconstruction replays the pure
firing and requires an exact result.

This candidate does not consume the reservation or advance an authoritative
marking. A bounded CPN plan extension now binds canonical flat-definition bytes,
their profile and digest, and an exact candidate execution-profile identity; the
reservation binds that CPN-plan identity and firing verifies the supplied
definition byte-for-byte. The candidate profile still omits several
representations and semantic sections required by the complete umbrella
contract, and the predecessor marking remains a correlated runtime argument.
Durable persistence, compact replay, CPN refiring, lifecycle replay, and bounded
committed safety-state reconstruction now exist. Complete plan/profile closure
and global scheduler replay remain future work.

## Experimental atomic-commit candidate

`ExperimentalWorkflowPureActionDurableCpnCommitService` is the canonical write
path for new supported experimental pure-action commits. It constructs the
compact content commitment and canonical CPN replay bundle internally, then
atomically retains compact state, replay evidence, lifecycle transition,
reservation consumption, and marking advancement through one repository.

`ExperimentalWorkflowPureActionCommitService` is a compact-only compatibility
writer retained for legacy-history, migration, and conflict evidence. No
production execution module calls it. It must not be selected by new supported
orchestration and cannot be used to attach replay evidence after commit.

Both paths construct the same compact, content-identified commit from the exact
CPN plan, repository-authorized source observations, reservation, mapped owner
result, pure CPN firing result, and predecessor/successor marking coordinates.
Compact state retains identities only and does not move inline owner payload
bodies or private locators across the persistence boundary.

The nominal reservation repository owns one atomic `commit` operation. The
in-memory reference implementation uses the reservation lock to verify the
active current predecessor, retain the commit identity and marking coordinates,
consume the reservation, and advance the current marking revision together.
Exact replay is idempotent, a distinct commit conflicts, and stale state cannot
commit. State is prepared on copies and swapped only at the final commit point,
so a pre-swap exception leaves repository state unchanged. No standalone consume
operation exists.

A purpose-built experimental SQLite repository now persists the complete compact
commit record, ordered source-authority reference/revision/evidence identities,
reservation consumption, and successor coordinate under one transaction. It
supports exact replay idempotence, reopen reconstruction, concurrent
single-winner commit, injected precommit rollback, and recovery from a separate
process exiting with an uncommitted marking update. Format version 4 also
retains canonical identity-only reserved and committed lifecycle events at their
respective atomic boundaries. Structural lifecycle replay reconstructs the full
reservation for new histories without invoking owners, sources, or the CPN
firer; older consumed histories remain explicitly partial. Owner payload bodies
and private locators do not enter its schema.

A strict canonical JSON codec now retains exact identity-only committed-event
bytes, including net instance, beside the typed compact columns. One closed
snapshot read returns coordinates, record, and exact bytes atomically while
preserving absent, incompatible, corrupt, and error outcomes. A read-only replay
service verifies the snapshot, reconstructs the compact commit and full
coordinates, and does not call an owner firer, source repository, owner codec,
or CPN firer. This remains bounded structural replay only.

A separate in-memory `ExperimentalWorkflowPureActionCpnReplayBundle` now binds
one exact candidate CPN plan and retained execution profile to canonical
definition, predecessor-marking, and successor-marking bytes, selected and
external-output bindings, directed-selection identity or absence, and the
expected firing-result identity. Its strict canonical codec verifies the
complete candidate plan identity and exact bytes. The pure replay service
rebuilds enablement and selection, invokes only
`CpnTransitionFirer`, and compares the complete result identity and
successor. Unsupported but internally consistent retained profiles remain
`INCOMPATIBLE`; transcript corruption remains distinct from unexpected replay
errors.

Replay-bundle records and construction, canonical transcript serialization,
evidence records/factory, the nominal durable repository port, and pure/durable
refiring orchestration are implemented in separate execution modules. Runtime
reservation records, the nominal repository port, in-memory implementation, and
service orchestration are likewise separated behind their existing compatibility
exports. The public experimental imports and canonical bytes remain unchanged.

The SQLite format-version-3 candidate durably retains the canonical transcript
in a content-addressed table and links it to the compact commit in the same
reservation-consuming transaction. Its nominal evidence port admits only a
bundle already correlated with the compact commit. The dedicated durable CPN
commit service constructs that bundle internally from the reconstructed plan
and successful CPN firing result, requires the reservation service and evidence
port to own the same repository instance, revalidates source observations, and
then calls the single atomic operation. It exposes no caller-supplied transcript
parameter and cannot attach evidence after an earlier compact-only commit.
Atomic reads verify bundle
and association digests and recheck plan, firing-result, predecessor, and
successor identities against the compact row before pure refiring. Legacy
version-2 commits migrate without fabricated links and return a closed absent
evidence outcome. Definitions and marking bodies remain absent from the compact
commit event itself.

A bounded committed safety-state replay now correlates durable predecessor
coordinates, complete reservation lifecycle, compact commit, CPN transcript,
and decoded predecessor/successor markings from one database observation. It is
structural and invokes no owner, source repository, or CPN firer.

Complete request/result payload history, multi-occurrence scheduler-state
reconstruction, and complete CPN-bindings replay remain unimplemented.

Source resolution and predecessor commit also remain sequential across nominal
repositories rather than one distributed transaction; production source
revision immutability must close that remaining observation race.

## Internal validation ownership

The execution package's private `_validation` module owns reconstruction of
repository-authorized inputs, successful-reservation correlation, canonical SDK
request cloning at execution trust boundaries, and CPN-plan reconstruction.
Invocation and firing outcome reconstruction remain with their defining phase
modules. Invocation, firing, and commit reuse these helpers; they do not carry
phase-local copies of the same reservation and plan checks. This organization
changes neither identity preimages nor public experimental records.

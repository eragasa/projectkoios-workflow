# `_scheduling` implementation

## Responsibility

`WorkflowSequentialSchedulingKernel` validates exact `CpnDefinition`,
`CpnMarking`, enablement, optional directive, and compiler-route collection
types. `enable()` invokes the canonical `CpnTransitionEnabler`; `select()`
invokes the canonical `CpnBindingSelector`. Those split methods preserve the
historical directed-selection replay path, which derives its directive from the
exact enablement identity before selecting.

Live `execute()` owns the common one-observation policy. It stops immediately on
enablement failure, so the selector is not invoked against failed enablement.
It then returns one immutable internal variant:

- `WorkflowSequentialSchedulingFailed` for enablement, selection, or unknown
  route failures;
- `WorkflowSequentialSchedulingSettled` for successful empty selection; or
- `WorkflowSequentialSchedulingSelected` for one selected binding plus its
  exact compiler route category.

Pure and effectful wrappers only translate these variants to their distinct
public decision records and resolve the exact implementation binding retained
by their admitted plan. The deterministic development coordinator also consumes
the kernel rather than importing the canonical services directly. A
Workflow-wide structural test proves that `_scheduling.py` is the sole
Workflow importer.

`validate_execution_profile()` compares the complete retained
`WorkflowCpnExecutionProfile` against the immutable versioned
`WORKFLOW_CPN_EXECUTION_PROFILE_V1` descriptor. The descriptor lives with the
Workflow profile owner and consumes the scheduling component identities from
`projectkoios.petrinet.cpn.semantics.installed`, the canonical CPN-owner source.
Compilation fixtures consume the same descriptor instead of repeating version
strings. All twenty profile components, the semantic version, and the contract
version are checked before marking observation.

The kernel is closed to subclassing, has no mutable state, and performs no CPN
firing, history mutation, owner entry, persistence, retry, or engine loop.

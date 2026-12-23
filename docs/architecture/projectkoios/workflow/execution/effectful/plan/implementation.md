# `effectful.plan` implementation

## Responsibility

`WorkflowEffectfulPlan` is a frozen, slotted, keyword-only admitted view. It
validates exact closure type and root membership, compatible root/compiled/profile
contract versions, CPN representation-profile agreement, canonical bounded
terminal places, and transition membership for every effectful binding.

Admission also asks the shared kernel to validate the complete exact installed
execution profile before any marking observation. The installed descriptor uses
canonical CPN-owner scheduling identities and Workflow-owner representation
identities; all profile components and versions must match. Admission rejects
missing effectful bindings, any pure binding, any child-plan binding, duplicate
transition bindings, task-path/transition mismatch, incomplete compiled route
coverage, and compiler-declared routing transitions that require external
outputs. Its derived
`effectful_binding_index` retains the exact objects already present in the root
plan and is ordered by transition name.

The private admission contract version is retained on the view. It is Workflow
architecture state, not an SDK wire version or owner authorization.

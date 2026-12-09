# `WorkflowCompiler` implementation

## Responsibility

Implement `WorkflowCompiler` as a final stateless class with one static
`compile()` operation:

```python
WorkflowCompiler.compile(
    workflow=workflow,
    implementation_selections=selections,
    cpn_execution_profile=profile,
    compiler_descriptor=descriptor,
) -> WorkflowExecutionPlanClosure
```

The operation validates exact source membership, route enum values,
implementation selection coverage, child Workflow boundaries, direct and
indirect cycle absence, fragment composition, transition association, exact
payload compatibility, canonical ordering, and flat CPN validity.

It returns the complete closure or raises a closed validation error. It never
returns a partial plan, infers implementations from installed packages, imports
owner callables, invokes a `Firer`, dispatches an effect, or mutates source
values.

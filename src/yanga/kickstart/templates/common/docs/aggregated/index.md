# {{ variant }} aggregated traceability report

The trace items of all builds of the variant, merged into one set, and the findings of the traceability rules on that set. A link that one build has counts for the whole variant.

## Totals

One row per trace item type that a traceability rule asks a link of. Missing counts the trace items with at least one finding. Traced is the total minus missing.

```{traceability-totals}
```

## Findings

The first table counts the findings per rule. The second lists each trace item that breaks a rule. Platforms names the builds that contain the trace item, so you see where a gap comes from. For example, the specification of the greeter has no test in the `host_exe` build, because `host_exe` builds no tests. The `gtest` build tests it, so this report shows no finding.

```{traceability-findings}
:platforms:
```

## Trace graph

The trace items and their links, on a page of its own. Choose a specification or a component there to see everything it traces to, down to the test results.

```{trace-graph}
```

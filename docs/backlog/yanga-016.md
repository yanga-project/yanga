---
status: Done (2026-11-29)
priority: Medium
---

# [YANGA-016] Trace model and Traceability Report page in the kickstart template

## Summary

As someone who starts a product line with `yanga init`, I want the new project to trace its specification to its implementation, its test and the test result, and to show what is missing on a Traceability Report page, so that I see a working trace chain from the first build and extend it instead of building it.

## Description

A project made with `yanga init` loads `sphinx_needs`, but uses it only as a box around text: the specification, the implementation and the test of the `greeter` component are all written as `spec`, connected with the default `links`. There are no types for the levels, no named link types and no rules, so the report cannot say that a specification has no test or that a test did not run. The template also asks for `sphinx-needs` 2, which has no schema rules.

SPLedY has the full chain and a Traceability Report page, and the directives for that page are now in the package `sphinx-needs-trace`. This item gives the template a small version of the same: enough types, links and rules for the one chain the hello project has, and the page that shows the findings and the trace graph.

Terms: a **trace item** is one element of the trace chain; sphinx-needs calls it a "need".

## What exists

- The template: `src/yanga/kickstart/templates/common` (`conf.py`, `index.md`, `docs/`, `pyproject.toml`) and `templates/mini` (the `greeter` component with `greeter.md`, `greeter.c`, `greeter_test.cc`).
- `greeter.md` has `SWDD_G-100` as `spec`; `greeter.c` has `SWIMPL_G-001` as `spec` with `:links: SWDD_G-100`; `greeter_test.cc` has `TEST_G-001` as `spec` with `:links: SWDD_G-100`.
- yanga writes the test results of a build as pages with the directives of sphinx-test-reports (`src/yanga/cmake/sphinx_test_report.py`).
- The package `sphinx-needs-trace`: the directives `traceability-findings`, `traceability-totals` and `trace-graph`, one extension name `sphinx_needs_trace`. It needs sphinx-needs 9.3 or newer.
- The model to copy from, SPLedY's `conf.py`: eleven types, nine link types and sixteen rules. Most of them are about levels the hello project does not have.

## Scope decisions

- **Three types**: `spec` (Specification), `impl` (Implementation), `test` (Test Case). Reason: these are the three levels the hello project has. Rejected: SPLedY's eleven types (customer requirements, hazards, architecture and the like have no content in a hello project, and empty levels teach nothing).
- **Three link types** beside the default one: `implements` (an implementation to its specification), `tests` (a test to its specification), `results` (a test to its test results, filled by the same title rule SPLedY uses: a test titled `Suite.Case` links the results of that gtest case).
- **Five rules**, with SPLedY's names and severities: `test-results-required`, `test-traces-to-spec`, `impl-traces-to-spec`, `spec-is-tested` (warning), `spec-is-implemented` (warning).
- **The greeter's trace items are rewritten to the new types**: `SWIMPL_G-001` becomes `impl` with `:implements: SWDD_G-100`; `TEST_G-001` becomes `test`, titled `GreeterTest.Greeting`, with `:tests: SWDD_G-100`. The IDs stay. A fresh project then has a complete chain and no finding.
- **The page** `docs/traceability.md` holds `traceability-findings` and `trace-graph`, as in SPLedY, in the variant report and in every component report (there the graph opens on the component). It is in the table of contents of both.
- **`needs_build_json = True`** in the template's `conf.py`, so every report build writes `needs.json`. Reason: the variant aggregated report of a later item needs it, and it costs one file.
- **Dependencies of the template**: `sphinx-needs` 9.3 or newer, `sphinx-test-reports`, `sphinx-needs-trace`. Rejected: keeping sphinx-needs 2 (no schema rules).
- **The findings never fail the build**: yanga builds reports without `-W`, as in SPLedY.
- **The complete chain exists on the platform `gtest`.** On `host_exe`, which builds no tests, the page shows the warning `spec-is-tested` for `SWDD_G-100`. This is the case the variant aggregated report of a later kickstart item answers. Decided by the main session of the epic run (2026-11-29).
- **The tests read `schema_violations.json` themselves.** Reason: `sphinx_needs_trace.findings` is not part of the package's public interface (its `__all__` has only the merge functions and `setup`), so a rename inside the package would break yanga's gate. From the architecture review of the epic; decided by the main session of the epic run (2026-11-29).
- **Not released yet.** The test that builds a kickstart project installs `sphinx-needs-trace` as editable from its local folder. The version in the template's `pyproject.toml` is checked against PyPI after the package's first release, as the last step.

## What users see

- **A project made with `yanga init` has three trace item types, three link types and five rules** in its `conf.py`. Breaking: no for existing projects, they are not touched; a new project differs from an old one. UAT: yes, the check below. Why nothing existing does it: the template has only the built-in types and no rules. Approved by the human (2026-11-29)
- **New page "Traceability Report"** in the variant report and in each component report of a new project, with the findings table and the trace graph link. Breaking: no. UAT: yes. Why nothing existing does it: the template has no page that shows what is not traced. Approved by the human (2026-11-29)
- **The greeter's implementation and test are shown as Implementation and Test Case**, not as Specification. Breaking: no. UAT: yes. Why nothing existing does it: one type for all three levels cannot be checked by a rule. Approved by the human (2026-11-29)
- **A new project depends on `sphinx-needs` 9.3 or newer, `sphinx-test-reports` and `sphinx-needs-trace`.** Breaking: no for existing projects. UAT: no, checked by the build. Why nothing existing does it: schema rules came with sphinx-needs 9. Approved by the human (2026-11-29)
- **Every report build of a new project writes `needs.json`.** Breaking: no, a file is added. UAT: no. Approved by the human (2026-11-29)
- **Docs**: the page of yanga's docs that describes the kickstart project names the trace model and the Traceability Report page. Breaking: no. UAT: no. Approved by the human (2026-11-29)

## Out of scope

The SPL pipeline, the SPL report and the SPL overview in the template (the next item); the variant aggregated report in the template (the item after it); more types or levels; a `max` template; changing existing projects.

## Acceptance criteria

- [x] A project made by `KickstartProject` has the three types, the three link types and the five rules in `conf.py`, and loads `sphinx_needs_trace`. Check: a test on the generated `conf.py`.
- [x] The variant report of a freshly made project builds, has the Traceability Report page with the findings table and the trace graph link, and `schema_violations.json` lists no finding. Check: a test that makes a project, builds the report of one variant on `gtest`, and reads the page and the file.
- [x] Removing the `:tests:` link from the greeter's test in such a project gives the findings `spec-is-tested` for `SWDD_G-100` and `test-traces-to-spec` for `TEST_G-001`. Check: the same test with the changed file.
- [x] The test `TEST_G-001` has the result of the gtest case `GreeterTest.Greeting` as its `results` link. Check: the same test, on `needs.json`.
- [x] The component report of `greeter` has the Traceability Report page, and its graph link opens on `greeter`. Check: a test on the built page.
- [x] Every report build writes `needs.json`. Check: the same test.
- [x] yanga's docs describe the trace model of the kickstart project and the page. Check: the `Docs` step, and a read in the review.
- [x] The tests pass with `sphinx-needs-trace` installed as editable. Check: their exit code.
- [x] The template's `pyproject.toml` names a released version of `sphinx-needs-trace`, and `pypeline run` passes. Check: the file and the gate's exit code. Done after the first release of the package.

## UAT

- [x] The human runs `yanga init` in an empty folder, builds the report of one variant, and opens it: the Traceability Report page shows no findings, the trace graph shows the specification, the implementation, the test and the test result of the greeter, and the greeter's component report opens the graph on `greeter`.

## Plan

1. `templates/common/pyproject.toml`: the three dependencies. Check: the environment of a generated project installs.
2. `templates/common/conf.py`: the extensions, the types, the links, the rules, `needs_build_json`. Check: the test on the generated `conf.py`.
3. `templates/mini/src/greeter`: the implementation and the test as `impl` and `test`. Check: the build test, no finding.
4. `templates/common/docs/traceability.md` and the two tables of contents in `index.md`. Check: the build test on the page, the component report test.
5. The test with the removed link. Check: the two findings.
6. yanga's docs. Check: the `Docs` step.
7. The UAT by the human.
8. After the release of `sphinx-needs-trace`: the version in the template, the full gate.

For the builder to settle in code: whether the template's `conf.py` must load `sphinx_test_reports` itself or yanga's report pages already bring what they need; how the build test gets a compiler (the existing tests that build a kickstart project show it, or the test stays on the Sphinx side with a recorded test result); the colours of the three types.

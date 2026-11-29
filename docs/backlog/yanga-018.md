---
status: Done (2026-11-29)
priority: Medium
blocked_by: [YANGA-017]
---

# [YANGA-018] Variant aggregated report in the kickstart template

## Summary

As someone who starts a product line with `yanga init`, I want the new project to build one report per variant that merges the trace items of all its builds, linked on the variant's card in the SPL overview, so that I see whether a variant as a whole is traced, without code of my own.

## Description

A project made with `yanga init` has two platforms: `host_exe` builds the program, `gtest` builds and runs the tests. The Traceability Report page of a `host_exe` build therefore always shows the warning that the greeter's specification is not tested, although the `gtest` build tests it. No page of the project says whether a variant as a whole is traced.

yanga-core has the report kind for this, the variant aggregated report, built by the step `BuildVariantAggregatedReports` from the `needs.json` files of a variant's builds. This item puts it into the template: the step in the SPL pipeline, the pages of the report, the branch in `conf.py`, and the link on the variant's card.

## What exists

- yanga-core: the step, the scope `VARIANT_AGGREGATED`, the `trace-items` entry of the report config, and `reports` on each variant of the overview data (`docs/how-to/spl-report.md`, section "Variant aggregated report").
- `sphinx-needs-trace`: `traceability-totals`, `traceability-findings` with the option `:platforms:`, `trace-graph`.
- The template after YANGA-016 and YANGA-017: the trace model, `needs_build_json = True`, the Traceability Report page, `spl_pypeline.yaml` and `spl_overview.html.jinja`.
- SPLedY's pages `doc/aggregated/index.md` and `doc/aggregated/trace_items.md`, and the branch in its `conf.py`, are the working example.

## Scope decisions

- **The step** `BuildVariantAggregatedReports` goes into the template's `spl_pypeline.yaml`, after `CollectPublishManifests` and before `RenderSplOverview`, with `root_doc: docs/aggregated/index`.
- **Two pages**, as in SPLedY: `docs/aggregated/index.md` with the totals, the findings with the builds of each trace item, and the trace graph link; `docs/aggregated/trace_items.md`, which imports the merged trace items. They are built only in this report.
- **`conf.py`** branches on `report_data.has_variant_aggregated_scope`: it builds only the two pages, imports the entry tagged `trace-items`, and declares the field `platforms`. Without that entry it builds the front page without imported trace items.
- **The overview template** shows `variant.reports` on the variant's card, above its builds.
- **The dependency**: the template asks for `yanga-core[trace]`, which brings `sphinx-needs-trace` for the merge.
- **The README section** of YANGA-017 gets one sentence: build each variant on both platforms to see the aggregated report answer the warning of the `host_exe` build.
- **`conf.py` does not declare the field `platforms`.** `sphinx-needs-trace` declares `platforms` and `conflicting_fields` itself when it is loaded, so the template's own declaration would be a duplicate. This replaces that part of the decision above. From the architecture review of the epic; decided by the main session of the epic run (2026-11-29).
- **The path of the merged file comes from `report_data.files("trace-items")`.** Its first entry is the path from the project folder with a leading `/`, the form `needs_import_keys` needs; the template builds no path by hand. From the architecture review of the epic; decided by the main session of the epic run (2026-11-29).
- **Not released yet.** Built and tested against the local yanga-core and `sphinx-needs-trace`, as the items before.

## What users see

- **A new project builds a variant aggregated report per variant** at `.yanga/build/variants/<variant>/aggregated/reports/`, when its SPL pipeline runs. Breaking: no for existing projects. UAT: yes, the check below. Why nothing existing does it: each variant report sees only its own build. Approved by the human (2026-11-29)
- **The SPL overview of a new project links the aggregated report on each variant's card.** Breaking: no. UAT: yes. Approved by the human (2026-11-29)
- **A new project depends on `yanga-core[trace]`.** Breaking: no for existing projects. UAT: no, checked by the build. Approved by the human (2026-11-29)
- **Docs**: the README sentence, and the page of yanga's docs about the kickstart project names the report. Breaking: no. UAT: no. Approved by the human (2026-11-29)

## Out of scope

More content in the aggregated report than traceability; finding counts on the overview; changes to yanga-core's step or to the package.

## Acceptance criteria

- [x] A project made by `KickstartProject` has the step in `spl_pypeline.yaml`, the two pages, and the branch in `conf.py`. Check: a test on the generated files.
- [x] With `EnglishVariant` built on `host_exe` and on `gtest`, the Traceability Report page of the `host_exe` build lists `spec-is-tested` for `SWDD_G-100`, and the aggregated report of `EnglishVariant` lists no finding. Check: a test on the two `schema_violations.json` files.
- [x] The aggregated report shows the totals, and each imported trace item names the builds that have it. Check: the same test, on the built pages.
- [x] The overview links the aggregated report on the card of each variant that has builds, above the builds, and the link points to an existing file. Check: the same test.
- [x] With only one platform built, the aggregated report is still built. Check: a test.
- [x] The docs name the report. Check: the `Docs` step, and a read in the review.
- [x] The tests pass with the local yanga-core and `sphinx-needs-trace` installed as editable. Check: their exit code.
- [x] The template names released versions, and `pypeline run` passes from the lock file. Check: the files and the gate's exit code. Done after the releases.

## UAT

- [x] The human makes a project with `yanga init`, builds the report of `EnglishVariant` on `host_exe` and on `gtest`, runs the SPL pipeline and opens `.yanga/build/index.html`: the card of `EnglishVariant` links its aggregated report above two builds; the report shows the totals and no finding, while the Traceability Report page of the `host_exe` build shows the warning for `SWDD_G-100`; the trace graph of the aggregated report shows the chain of the greeter.

## Plan

1. `templates/common/pyproject.toml`: `yanga-core[trace]`. Check: the environment of a generated project installs.
2. `templates/common/spl_pypeline.yaml`: the step. Check: the pipeline runs.
3. `templates/common/docs/aggregated/` and `conf.py`: the two pages and the branch. Check: the test on the findings of both reports.
4. `templates/common/spl_overview.html.jinja`: `variant.reports`. Check: the overview test.
5. The README sentence and yanga's docs. Check: the `Docs` step.
6. The UAT by the human.
7. After the releases: the versions in the template, the full gate.

---
status: Done (2026-11-29)
priority: Medium
blocked_by: [YANGA-016]
---

# [YANGA-017] SPL pipeline, SPL report and SPL overview in the kickstart template

## Summary

As someone who starts a product line with `yanga init`, I want the new project to build one entry page for the whole product line, with every variant, its builds and the links to their reports, so that I have the SPL overview from the start and do not have to copy its pipeline and its template from another project.

## Description

yanga-core can render an SPL overview from the publish manifests of the variant builds, and an SPL report with content true for the whole product line (`docs/how-to/spl-report.md` in yanga-core). A project needs four things for it: a step at the end of every variant build that writes the manifest, a pipeline file with the SPL steps, an overview template, and an SPL branch in `index.md`.

A project made with `yanga init` has only the last one. Its variant builds write no manifest, it has no SPL pipeline and no overview template. Whoever wants the overview copies the pieces from SPLedY and removes what is SPLedY's own.

## What exists

- The template's `yanga.yaml` ends its build with `ExecuteBuild`; there is no `WritePublishManifest`.
- The template's `index.md` already has a branch for the SPL scope ("Product Line Report") with an empty table of contents.
- yanga registers the variant report as a published file, so a manifest would list it.
- SPLedY's `spl_pypeline.yaml` and `spl_overview.html.jinja` (131 lines, with SPLedY's styling and its repository links) are the working example.
- The Traceability Report page of the template (YANGA-016) is also built into the SPL report, without a link to it.

## Scope decisions

- **Every variant build writes its publish manifest**: `WritePublishManifest` is the last step of the template's build pipeline.
- **The SPL steps are in their own file, `spl_pypeline.yaml`**, in the project root, with the six steps of yanga-core's how-to: `RegisterSplPaths`, `GenerateSplReportConfig`, `SphinxBuildReport`, `WritePublishManifest`, `CollectPublishManifests`, `RenderSplOverview`. It is run with `pypeline run --config-file spl_pypeline.yaml`. Rejected: a yanga command for it (a new command is its own item; the pipeline file is what SPLedY uses).
- **The overview template `spl_overview.html.jinja`** is a small version of SPLedY's: the product line name, the commit and the build time, the list of product line documentation, and one card per variant with its description and its builds, each build with its report and artifact links. Plain styles in the file itself, no script, no file from another server.
- **The SPL report of a hello project** has its front page and one page that names the variants and what each is for, written by hand in the template. Reason: an empty report teaches nothing, and a generated variant table is content for a later item. The Traceability Report page is not part of the SPL report: findings belong to a build.
- **The project name** in the two steps that need it is the name the project was created with.
- **The README of the template** gets a short section: build the variants, run the SPL pipeline, open `.yanga/build/index.html`.
- **Not released yet.** Built and tested against the local yanga-core, as YANGA-016.

## What users see

- **A project made with `yanga init` has `spl_pypeline.yaml` and `spl_overview.html.jinja`** in its root. Breaking: no for existing projects. UAT: yes, the check below. Why nothing existing does it: the template has no SPL pipeline. Approved by the human (2026-11-29)
- **Every variant build of a new project writes `publish_manifest.json`** into its build folder. Breaking: no, a file is added. UAT: no, covered by a test. Why nothing existing does it: the overview is rendered from these files. Approved by the human (2026-11-29)
- **A new project builds the SPL overview at `.yanga/build/index.html`** and the SPL report at `.yanga/build/spl/reports/`. Breaking: no. UAT: yes. Approved by the human (2026-11-29)
- **The SPL report of a new project has a page about its variants.** Breaking: no. UAT: yes. Approved by the human (2026-11-29)
- **Docs**: the template's README section, and the page of yanga's docs about the kickstart project names the SPL pipeline. Breaking: no. UAT: no. Approved by the human (2026-11-29)

## Out of scope

The variant aggregated report (the next item); publishing the site (collecting it into one folder, a deploy workflow); a yanga command that runs the SPL pipeline; a generated variant or feature table in the SPL report.

## Acceptance criteria

- [x] A project made by `KickstartProject` has `spl_pypeline.yaml` with the six steps and `spl_overview.html.jinja`, and its build pipeline ends with `WritePublishManifest`. Check: a test on the generated files.
- [x] After a report build of `EnglishVariant` and of `GermanVariant` on `gtest`, each build folder has a `publish_manifest.json` that lists the variant report. Check: a test that builds both.
- [x] `pypeline run --config-file spl_pypeline.yaml` in that project exits 0 and writes `.yanga/build/index.html` with one card per variant, each with a link to the report of its build that points to an existing file, and a link to the SPL report. Check: the same test, on the page and the link targets.
- [x] The SPL report has the page about the variants and no Traceability Report page; the variant report still has its Traceability Report page. Check: the same test.
- [x] The overview page loads no script and no file from another server. Check: a test on the page.
- [x] The template's README and yanga's docs describe the three commands. Check: the `Docs` step, and a read in the review.
- [x] The tests pass with the local yanga-core and `sphinx-needs-trace` installed as editable. Check: their exit code.
- [x] `pypeline run` passes from the lock file. Check: the gate's exit code. Done after the releases.

## UAT

- [x] The human makes a project with `yanga init`, builds the report of both variants, runs the SPL pipeline and opens `.yanga/build/index.html`: two variant cards with their description and a build each, the link of each build opens its variant report, and the product line documentation link opens the SPL report with the page about the variants.

## Plan

1. `templates/common/yanga.yaml`: `WritePublishManifest`. Check: the manifest test.
2. `templates/common/spl_pypeline.yaml`. Check: the pipeline runs to the SPL report.
3. `templates/common/spl_overview.html.jinja`. Check: the overview test.
4. `templates/common/index.md`, `conf.py` and the page about the variants: the SPL report's content, without the Traceability Report page. Check: the SPL report test.
5. The template's README and yanga's docs. Check: the `Docs` step.
6. The UAT by the human.
7. After the releases: the full gate.

For the builder to settle in code: where the page about the variants lives (`templates/mini`, because it names the mini template's variants); how the project name reaches `spl_pypeline.yaml` (the template mechanism `KickstartProject` already has, or the folder name default of the steps).

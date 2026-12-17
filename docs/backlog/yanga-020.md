---
status: Done (2026-12-17)
priority: Medium
blocked_by: [YCORE-009]
---

# [YANGA-020] Source docs for the public headers of a component

## Summary

As a reader of a component report, I want the header files of the component documented like its source files, so that a requirement or design item written in a header is in the report and can be traced.

## Description

The report generator writes one source page per file with `clanguru docs`. It takes the files from the component's `sources` and, where test results are registered, from the test sources. A header file is in neither list, so no page is written for it.

The public interface of a component is in its header. A project that writes its sphinx-needs items next to the declarations they describe gets none of them into the report: the items are missing from the component report, from the variant report and from the Traceability Report, and a link to such an item counts as a link to nothing.

spl-core documents the headers of a component since 10.2.0, with clanguru 0.27.0, which renders a header as a page. A project that moves from spl-core to yanga loses this.

## What exists

- [reports.py](../../src/yanga/cmake/reports.py): `create_components_cmake_elements` collects `component.sources` and the test sources of the registered test results, and writes one `clanguru docs` command and one page `<file name>.md` per file.
- clanguru 0.27.0: `clanguru docs` renders a source or a header as the file from top to bottom, with each active doc comment as text or trace item and the rest as code. A header has no compilation database entry of its own; `--header-source` names the sources whose common compile options it uses, and without it the header uses the options common to all entries.
- yanga requires `clanguru>=0.26`.

## Scope decisions

- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer. Reason: python-semantic-release would make a major release from it. The changes listed under What users see as breaking are released in a minor version and named in the commit subject. Confirmed by the human (2026-12-17).
- **The headers to document are the ones the component lists under `sources`**, which yanga-core keeps apart as `header_sources` (YCORE-009). Reason: the same as spl-core, where a header added with `spl_add_source` gets a page. Rejected: every header found in the component's include directories, which also takes headers that belong to nobody's design, and a separate list in the configuration.
- **A header uses the compile options of the component's compiled sources**: yanga passes each C or C++ file of the component's own `sources` as `--header-source`. A component without compiled sources passes none, so its headers use the options common to the variant. Reason: the component's sources give its include paths and defines, so the header's `#if` branches resolve as in the build. The same rule as spl-core. Only the component's own `.c`, `.cc`, `.cpp` and `.cxx` sources count, also for an integration component. Confirmed by the human (2026-12-17).
- **The headers follow the same rule as the C files for integration components and `exclude_productive_code`**: where the C files of a component get no page, its headers get none either.
- **clanguru floor raised to 0.27.** Needed for header pages and `--header-source`. It changes the layout of every source page (see What users see).
- **Every source page is generated with `clanguru docs --jinja-raw-tags`.** clanguru 0.27 keeps inactive `#if` code as code, with placeholders such as `{{ gtest.test }}`, and a report `conf.py` that renders every page with Jinja (`render_with_jinja`, as the one `yanga init` writes) failed on it. Rejected: passing it only for projects that use Jinja, which yanga cannot tell. Confirmed by the human (2026-12-17).
- **A header-only component listed by a variant builds: yanga writes no compile options for an INTERFACE library.** The gtest and pytest generators made an INTERFACE library for a component without compiled sources and gave it `PRIVATE` compile options, so CMake stopped with `target_compile_options may only set INTERFACE properties on INTERFACE targets`. The bug was already on main; the spledy UAT of this item lists header-only components and hits it. Decided by the human (2026-12-17): fix it in this item.

## What users see

- **A header listed under a component's `sources` gets a page in the component report**, next to the pages of the C files. New, nothing breaks for a project that lists no header. UAT: yes, in spledy with a header that holds a trace item. Why nothing existing does it: the report generator documents only compiled sources. Approved by the human (2026-12-17)
- **Every source page has the clanguru 0.27 layout**: the file from top to bottom, doc comments as text and trace items where they stand, the rest as code. The sections per function go away, and a trace item written above a prototype appears only on the header's page. Breaking for a project that keeps trace items above prototypes without listing the header: it must list the header. UAT: yes, in spledy, whose reports document every function (SPLED-011). Why: comes with the clanguru version that renders headers. Approved by the human (2026-12-17)

## Plan

1. `pyproject.toml`: clanguru floor `>=0.27`, the yanga-core floor `>=0.20` (the release with YCORE-009) comes with YANGA-021, which needs it first; relock.
2. `reports.py`: add the component's `header_sources` to the files that get a page, under the same conditions as `sources`; for a header, add one `--header-source` per compiled C or C++ source of the component's own sources. Check: tests in `tests/test_cmake_reports.py` for a component with a source and a header (the header's command has `--header-source` with the source), a header-only component (no `--header-source`), and a component with `exclude_productive_code` (no header page).
3. `docs/reference/cmake.md` and `docs/reference/product.md`: which headers get a page and with which compile options. Check: the docs build.
4. Gate: `pypeline run`. Then a spledy build with a header that holds a trace item, for the UAT.

## Acceptance criteria

- [x] The component report of a component with a header under `sources` has a source page for that header. Check: test in `tests/test_cmake_reports.py`.
- [x] The `clanguru docs` command of a header names each compiled source of the component as `--header-source`, and names none for a component without compiled sources. Check: parametrized test.
- [x] A header of a component whose C files get no page (`exclude_productive_code`) gets no page either. Check: test.
- [x] A sphinx-needs item written in a header is in the component report and in the variant report. Check: UAT in spledy, the item's ID in `needs.json`.
- [x] `docs/reference/cmake.md` says which headers of a component are documented and with which compile options. Check: the docs build.

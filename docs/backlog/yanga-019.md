---
status: Done (2026-12-16)
priority: Medium
---

# [YANGA-019] No merged results for containers, only for integration components

## Summary

As a reader of a variant report, I want merged test, coverage and static analysis results only for the integration components, so that every merged result stands for a subsystem that someone verifies.

## Description

yanga knows two kinds of component that are more than one unit:

- A container is a component with `subcomponents`. It groups components so that a variant can select them by one name.
- An integration component is a component with `integrates`. It defines a subsystem that makes sense as a function, and it has tests of its own.

yanga reports both at the same level. For every container it writes a merged test page, a merged coverage report and a merged static analysis page over the members of the container. The results over "all containers" hold the integration components and also every member of a container.

A container is not a unit anyone verifies, so these results mean nothing to the reader, and the build spends time on them. The name is a second problem: in the C4 model a container is a runnable part of a system, so "all containers" makes a reader expect something else.

## What exists

- [generator.py](../../src/yanga/cmake/generator.py): `report_level` (line 21) returns `container` for a container and for an integration component.
- [sphinx_test_report.py](../../src/yanga/cmake/sphinx_test_report.py): the merged test page per container (lines 73 to 79) and the page `all_containers`, which also takes the members of every container (lines 81 to 86).
- [test_results.py](../../src/yanga/cmake/test_results.py): the coverage report per container (lines 115 to 130) and `all_containers_coverage` over the container members and the integration components (lines 181 to 193).
- [clang_tidy.py](../../src/yanga/cmake/clang_tidy.py): the findings page per container and the page over all containers, with the same two sources (lines 52 to 72).
- [cppcheck.py](../../src/yanga/cmake/cppcheck.py): no report for a container already (line 84).
- [create_executable.py](../../src/yanga/cmake/create_executable.py): the `compile` and `build` targets of a container, which depend on the targets of its subcomponents (lines 122 to 132).
- The kickstart template: the pages [containers.md](../../src/yanga/kickstart/templates/common/docs/containers.md) and [reports.md](../../src/yanga/kickstart/templates/common/docs/reports.md), and their entries in [index.md](../../src/yanga/kickstart/templates/common/index.md). A project made with `yanga init` gets the chapters "Containers" and "Reports" from them.
- [docs/reference/cmake.md](../../docs/reference/cmake.md): the targets of the test, coverage and clang-tidy generators and the section "Report entry tags".
- [Decision record 0001](../../docs/explanation/decisions/0001-report-sections-per-framework-and-coverage-tool.md) names the chapter "all containers".

## Scope decisions

- **A container gets no merged results.** No merged test page, coverage report or static analysis page is written for a component that has only `subcomponents`. Reason: the group has no meaning for the report.
- **The results over all integrations hold only the integration components.** A component no longer counts into them because it is a member of a container.
- **A container stays what it is in the build.** A variant still selects it by name, and its targets still build and test its subcomponents. Only the merged report pages go.
- **The names in targets and titles say "integrations", not "containers"**: the pages, targets, folders and need IDs named `all_containers` today, and their titles.
- **The kickstart template gets the chapters "Integrations" and "Verification Results"** in place of "Containers" and "Reports", with the section "All Integrations". Reason: a new project must not start with pages that read a tag yanga no longer writes. "Verification Results" is the term of Automotive SPICE.
- **The report files of an integration component carry the tag `integration`**, not `container`, and so do the results merged over all integrations. Reason: the tag says what the file is. Rejected: keep `container`, because the name would stay in every project's report pages. This breaks a project that reads the tag `container` in its own report pages: it must read `integration`.
- **Both level tags exist: `integration` and `container`** (2026-12-16, decided by the human after the architecture review of YP-002). `integration` is on the entries of an integration component and on the results merged over all integrations. `container` is the tag of a container's own entries, its documentation and any other entry a container registers itself. No merged entry carries `container`, and a container's own entries do not carry `component`. Replaces "no file carries the tag `container` any more".
- **A container has a chapter only for its own documentation** (2026-12-16, decided by the human after the architecture review of YP-002). The kickstart template has a page "Containers": it lists each selected container that has entries with the tag `container`, with its own pages and the line that names its subcomponents. The page and its entry in the table of contents appear only when at least one selected container has such entries; a project without one has no chapter "Containers" and no built page for it. Rejected: the container's docs page under "Components" (the first implementation), and no report entries at all for a container, because that drops a page the project declared.
- **The chapter "Integrations" is in every variant report of the kickstart template** (2026-12-17, decided by the human). Where no selected component has entries with the tag `integration`, the page shows the sentence "This variant has no integration components on this platform." Reason: the reader sees that there are none, where a missing chapter leaves it open. The component report and the product line report do not show the sentence. Rejected: listing the page only where it has content.
- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer, although the change breaks some users. Reason: the repositories are in alpha development or on 0.x versions, so a breaking change is released as a feature and raises no major version.
- **Out of scope:** how a container or an integration component is configured, and the results per component, over all components and overall.

## What users see

- **A container has no report targets and no merged pages.** The targets `<container>_coverage` and `<container>_lint` and the page `<container>_test_report` are gone. `<container>_compile`, `<container>_build` and `<container>_test` stay. Breaking: yes, for a script that runs one of the two targets or opens one of the pages. UAT: no, covered by the tests. Why nothing existing does it: yanga has no switch for the merged results of a container. Approved by the human (2026-12-16)
- **The targets `all_containers_test`, `all_containers_coverage` and `all_containers_lint` become `all_integrations_test`, `all_integrations_coverage` and `all_integrations_lint`**, with the folders `all_integrations_coverage` and `all_integrations_clang_tidy` and the need IDs `TR_ALL_INTEGRATIONS__<NAME>`. They hold the integration components only. Breaking: yes, for a script that names a target or a folder, and for a link to a need ID. UAT: no, covered by the tests. Why nothing existing does it: the old names say "containers" for results that are about integrations. Approved by the human (2026-12-16)
- **The report entry tag `integration` replaces `container` for integration components and for the merged results.** The tag `container` stays only on a container's own entries, its documentation. Breaking: yes, a report page that reads `report_data.files("container", ...)` for integration results finds nothing and must read `integration`. UAT: no, covered by the tests. Why nothing existing does it: one tag covered two kinds of component. Approved by the human (2026-12-16), both tags kept (2026-12-16)
- **A project made with `yanga init` has the chapters "Integrations" and "Verification Results"**, with the section "All Integrations". The chapter "Integrations" is in every variant report and says so where the variant has no integration components. A chapter "Containers" is shown only when a selected container has documentation of its own, with that documentation and its subcomponents. Breaking: no, an existing project keeps its own pages. UAT: no, covered by the test of `yanga init`. Why nothing existing does it: the template pages read the old tag. Approved by the human (2026-12-16), chapter "Containers" for a container with documentation added (2026-12-16), chapter "Integrations" in every variant report (2026-12-17)

## Acceptance criteria

- [x] A variant with a container that has only `subcomponents` gets no merged test page for the container. Check: a test of the test report generator.
- [x] The same variant gets no merged coverage report for the container. Check: a test of the test results generator.
- [x] The same variant gets no merged static analysis page for the container. Check: a test of the clang-tidy generator.
- [x] With one container and one integration component, the test, coverage and static analysis results over all integrations hold the integration component and no member of the container. Check: one parametrized test over the three generators.
- [x] No merged report entry carries the tag `container`; the files of an integration component and the results merged over all integrations carry the tag `integration`; a container's own entries carry the tag `container`. Check: a test of the tags the generators register.
- [x] The targets of a container still build and test its subcomponents. Check: the existing test of the container targets passes unchanged.
- [x] No generated target, page or title says "all containers". Check: a search of the generated CMake file and pages in a test.
- [x] A project made with `yanga init` has the pages "Integrations" and "Verification Results" and no page "Reports". Its report has the chapter "Containers", with the container's own pages and its subcomponents, only when a selected container has entries with the tag `container`; without one the chapter is not in the table of contents and its page is not built. The chapter "Integrations" is in the table of contents of every variant report; without an integration component its page shows the sentence "This variant has no integration components on this platform." Check: the test of `yanga init`, for both cases of each chapter.
- [x] The documentation of the reports describes the results for integration components with the tag `integration`, the tag `container` for a container's own entries, and says that a container gets no merged results. Check: a search of `docs/reference/cmake.md` and decision record 0001 finds no `all_containers`, and "Report entry tags" names both tags.
- [x] `pypeline run` passes. Check: its exit code.

## Plan

1. `generator.py`: `report_level` returns `integration` for a component with `integrates`, `container` for a component with `subcomponents` and no `integrates`. Check: the tests of the tags in `tests/test_cmake_sphinx_test_report.py` and `tests/test_cmake_test_results.py`, changed to the new tag.
2. `sphinx_test_report.py`: no page per container; the page `all_integrations` from the integration components only. Check: `tests/test_cmake_sphinx_test_report.py` with one container and one integration component.
3. `test_results.py`: no coverage report per container; `all_integrations_coverage` from the integration components only. Check: `tests/test_cmake_test_results.py`.
4. `clang_tidy.py`: no findings page per container; `all_integrations_lint`. Check: `tests/test_clang_tidy.py`.
5. One parametrized test over the three generators for the criterion on all integrations, and the search for "all containers" in the generated files. Check: the new tests.
6. The kickstart template: the two pages renamed and changed, the page "Integrations" in every variant report with its sentence for a variant without integration components, the page "Containers" only for a container with entries of its own, `index.md`, `conf.py`. Check: `tests/test_yanga_init.py`.
7. `docs/reference/cmake.md` and decision record 0001. Check: the search of the criterion.
8. `git add -A`, then `pypeline run`. Check: its exit code.

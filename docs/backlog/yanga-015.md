---
status: Open
priority: Medium
---

# [YANGA-015] Build and test Rust-only product lines with Cargo (yanga.cargo)

## Summary

As a developer of a product line whose components are all Rust crates, I want yanga to build and test each variant and platform with Cargo, so that I get yanga's variants, feature selection and reports without a CMake build.

## Description

yanga builds and tests only C/C++ product lines, through generated CMake. Its build steps (`GenerateBuildSystemFiles`, `ExecuteBuild`) and test generators (gtest, pytest) are CMake-specific. A product line written in Rust has no way to use yanga's variant model, KConfig feature selection or reports today. The Zephyr platform support shows how another build driver plugs in: a `yanga.zephyr` module behind an extra, with its own steps on a platform-scoped pipeline.

## What exists

- [rust-for-yanga-developers.md](yanga-015/rust-for-yanga-developers.md): the Rust and Cargo words used in this item, each next to its yanga and CMake parallel.
- [README.md](../../README.md), [docs/explanation/concepts.md](../explanation/concepts.md) (domain terms and extension points), [docs/explanation/decisions/0001-report-sections-per-framework-and-coverage-tool.md](../explanation/decisions/0001-report-sections-per-framework-and-coverage-tool.md) (the only ADR).
- [src/yanga/zephyr/](../../src/yanga/zephyr/) and [docs/how-to/add-zephyr-platform.md](../how-to/add-zephyr-platform.md): the pattern to follow, a build driver as a module with its steps on the platform's `pipeline:`, and the `zephyr` extra in [pyproject.toml](../../pyproject.toml).
- [src/yanga/cmake/steps.py](../../src/yanga/cmake/steps.py): `GenerateBuildSystemFiles` and `ExecuteBuild`, both CMake-specific.
- [src/yanga/cmake/sphinx_test_report.py](../../src/yanga/cmake/sphinx_test_report.py) (`TestResultFile`), [src/yanga/cmake/gtest.py](../../src/yanga/cmake/gtest.py) and [src/yanga/cmake/pytest.py](../../src/yanga/cmake/pytest.py): how test results are registered for the report.
- [docs/reference/platform.md](../reference/platform.md), [docs/reference/product.md](../reference/product.md), [docs/reference/pipeline.md](../reference/pipeline.md).
- yanga-core at `v0.18.0`: `src/yanga_core/steps/kconfig_gen.py` (writes `autoconf.h`, `autoconf.json`, `autoconf.md` from the variant's selection), `src/yanga_core/domain/components.py` (the component model, with C-shaped fields such as `include_directories`), `src/yanga_core/domain/config.py` (`PlatformConfig.pipeline`), and `docs/explanation/architecture.md` and `design-decisions.md` (the Platform-Scoped Pipeline decision).

## Scope decisions

- **Rust only.** Every component of such a product line is a crate; mixing Rust and C components is not part of this item. Reason: keep the first step small. Rejected for now: Rust components inside the CMake backend, which serves the mixed case and waits for a product line that needs it.
- **Cargo drives the build.** yanga generates what Cargo needs per variant and platform and runs Cargo; no CMake is involved. Reason: a Rust-only product line needs no other build tool.
- **The backend is a module `yanga.cargo` in yanga, behind a `yanga[cargo]` extra.** Reason: it follows `yanga.zephyr` and reuses yanga's CLI, reports and pipeline. Rejected: a new package on yanga-core, which would need its own CLI and a new repository; putting it into yanga-core, which is the build-system-agnostic library.
- **The feature selection reaches Rust code twice, from the same resolved KConfig state:** as `cfg` flags for code that must not compile in a variant, and as a generated `autoconf.rs` with constants for values. Rejected: Cargo features, because the [Cargo features docs](https://doc.rust-lang.org/cargo/reference/features.html) say features should be additive and Cargo builds a shared dependency with the union of all requested features, so options that exclude each other fit badly. The Linux kernel does the same from its Kconfig: `scripts/kconfig/confdata.c` writes `--cfg=CONFIG_X` lines that its `rust/Makefile` passes to rustc.
- **Three increments.** First: `yanga run` builds one variant on one host platform with Cargo, runs `cargo test`, and the feature selection reaches the code. Second: test results and coverage in the yanga reports. Third: embedded targets (`no_std`, cross toolchains). Only the first is refined in this item; the other two stay candidates. Reason: a thin slice the human can try end to end. The variant report is built with Sphinx by CMake code today (`yanga/cmake/reports.py`), and stable `cargo test` writes no JUnit file, so reports need their own design.
- **A component is described in `yanga.yaml` only; yanga generates its `Cargo.toml`.** The user writes the Rust sources and the component entry in `yanga.yaml` (`name`, `sources`, `required_components`), as for a C component today, and no `Cargo.toml`. The `yanga.cargo` module generates one `Cargo.toml` per selected component (a library crate) and one per variant and platform into the build folder, as the CMake backend generates CMake files there. Reason: the yanga SPL is the single description of the product line; build files are its output, whatever the build tool. Rejected: a `Cargo.toml` written by the user in each component folder, which makes Cargo files a second description of the components.
- **`cargo` comes from the PATH.** The user installs Rust with rustup; yanga stops with a message that names `cargo` when it is missing. Rejected: yanga installing Rust through poks or rustup, which makes it a second toolchain installer.
- **No new command or flag.** `yanga run --variant V --platform P` runs it; a platform opts in by listing the `yanga.cargo` steps in its `pipeline:`, as Zephyr platforms do. Rejected: a new `yanga cargo` command.
- **The proof is a `rust` kickstart template.** `yanga init` can create a minimal Rust product line, and an end-to-end test builds it through a fixture like `mini_project` in `tests/conftest.py`. Reason: yanga's end-to-end tests already build a kickstart project this way; `tests/data` holds no sample project. Rejected for now: a Rust port of SPLedY, a later candidate.

- **No `Cargo.toml` in the project root.** yanga runs Cargo on the generated file: `cargo build --manifest-path build/<variant>/<platform>/Cargo.toml`. Reason: the root `CMakeLists.txt` of a yanga project exists only because CMake needs a file in the source folder to start from; it includes the generated `config.cmake` and `variant.cmake`. Cargo has no such split and no way for one `Cargo.toml` to include another, and a root file would put Cargo files back into the source tree next to `yanga.yaml`. Editor support for Rust (rust-analyzer) can be pointed at the generated file with its `linkedProjects` setting, as yanga's IDE support points VS Code at the generated build; that is left to a later increment. Rejected: a root `Cargo.toml` that refers to the generated one.

## Open questions

The scope decisions on these points are proposals until the questions are answered.

- **Q1**: are the three increments the right cut (build, test run and feature selection first; reports second; embedded third)?
- **Q3**: does `cargo` come from the PATH, with no toolchain install by yanga?
- **Q4**: is there no new command or flag, only `yanga run` with the steps on the platform's `pipeline:`, as for Zephyr?
- **Q5**: is the proof a `rust` kickstart template built by an end-to-end test, rather than a sample under `tests/data` or a SPLedY port?

## Acceptance criteria

- [ ] To be written once the scope is settled (idea-to-item step 6).

## Handoff

- **Intent**: refine this item with the idea-to-item workflow until it is ready for the human's decisions (autonomy and Ready). Paused on 2026-11-27 in step 3 (decide with the human): the topic needs more time.
- **Verified**: a throwaway Cargo project (Cargo 1.100.0) confirmed the mechanisms in section 8 of [rust-for-yanga-developers.md](yanga-015/rust-for-yanga-developers.md): generated `Cargo.toml` files in the build folder that point at sources in the source tree, a renamed `path` dependency, `cfg` flags and `--check-cfg` through `build.rustflags`, `autoconf.rs` through `include!(env!(...))`, and `cargo test`.
- **State**: settled with the human: Rust only first, Cargo drives the build, module `yanga.cargo` in yanga, feature selection as `cfg` flags plus `autoconf.rs`, components described in `yanga.yaml` only with every `Cargo.toml` generated, no `Cargo.toml` in the project root. Waiting for the human, see Open questions: Q1 (three increments), Q3 (`cargo` from the PATH), Q4 (no new command or flag), Q5 (a `rust` kickstart template as proof). Also open: whether the level of explanation in the beginner page works, and where `main()` lives.
- **Next step**: get the human's answers to the open questions, write them into Scope decisions, then ask the next round: where `main()` lives, how a variant swaps one implementation for another (renamed dependency), how `required_components` becomes a dependency, what a component's `sources:` means for a crate (the first file, `lib.rs` or `main.rs`), and external crates from crates.io (likely out of the first increment). Then steps 4 to 8 of idea-to-item.
- **Known problems**: none.

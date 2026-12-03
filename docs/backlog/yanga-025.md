---
status: Open
priority: Medium
blocked_by: [YANGA-024]
related: [YANGA-013]
---

# [YANGA-025] Rust unit tests as a yanga test framework

## Summary

As a developer of a Rust component in a yanga product line, I want its Rust unit tests built and run by yanga like gtest and pytest tests, so that their results appear in the component and variant reports next to the C tests.

## Description

Rust unit tests are functions marked `#[test]`, usually in the same file as the code, built and run by `cargo test`. yanga runs tests through `testing:` blocks, one per framework (`gtest`, and `pytest` since YANGA-013); each framework's generator builds the tests, runs them, and registers a JUnit file as a `TestResultFile` for the reports. YANGA-024 builds a Rust component inside the CMake build but runs no Rust tests.

## What exists

- [src/yanga/cmake/gtest.py](../../src/yanga/cmake/gtest.py) and [src/yanga/cmake/pytest.py](../../src/yanga/cmake/pytest.py): how a test framework builds, runs and registers results.
- [src/yanga/cmake/test_results.py](../../src/yanga/cmake/test_results.py): the collector that creates the `_test`, `_coverage` and `_report` targets.
- [YANGA-013](yanga-013.md): how the pytest framework was added.
- [YANGA-024](yanga-024.md): Rust components built by Cargo from the generated CMake.

## Scope decisions

- **A new framework next to `gtest` and `pytest`, read from a component's `testing:` block.** Reason: the test frameworks are per block today; Rust tests are one more framework.

## Out of scope

- Coverage of Rust code: it needs LLVM's coverage (for example cargo-llvm-cov, which writes lcov), not gcov, and gets its own item.
- Testing C code from Rust, or Rust code from gtest.

## Acceptance criteria

- [ ] A Rust component's tests run through its test target and a failing test shows as failed in the component report: an end-to-end test.
- [ ] The results appear in the variant report next to the C tests: an end-to-end test.

## Questions

- What is the framework's name in `testing:` (`cargo`, `rust`)?
- Plain `cargo test` writes no JUnit file on stable Rust. Use the separate runner cargo-nextest, which writes JUnit, or convert `cargo test` output? cargo-nextest is a tool the user must install.
- Do the Rust tests sit in the component's sources (Rust's usual way), or in separate test files listed in the `testing:` block as for gtest?

---
status: Open
priority: Low
blocked_by: [YANGA-024]
related: [YANGA-025]
---

# [YANGA-026] Test a Rust component with gtest and generated mocks

## Summary

As a developer who replaces a C component with a Rust one, I want to run the component's existing gtest tests, with generated mocks for the C functions it calls, against the Rust code, so that I can show that the behaviour did not change without rewriting the tests.

## Description

A Rust component built by YANGA-024 is a static library that exports C functions (`extern "C"`) and calls C functions of other components. Both directions were tried by hand on 2026-12-03 (macOS, clang, Rust 1.100.0): a C program called a Rust function, which called two C functions back. So C++ test code can call the Rust component through its C header.

What is missing is the mocks. A gtest component test links only the component and gets mocks for every function the component calls but does not define. yanga generates them with clanguru from the partial link of the component's objects and the C declarations found through the compile database. A Rust component has no C sources in the compile database, so the declarations of the functions it calls are not found that way. The mock generator hammocking (avengineers, used with spl-core) works on the same principle.

Rust unit tests through yanga are YANGA-025; this item is the alternative for tests that already exist in C++.

## What exists

- [src/yanga/cmake/gtest.py](../../src/yanga/cmake/gtest.py): the component test (object library, partial link, `clanguru mock`, gtest executable).
- [YANGA-024](yanga-024.md): Rust components; [YANGA-025](yanga-025.md): Rust unit tests.

## Out of scope

- Coverage of the Rust code from gtest tests (gcov does not see Rust code).

## Acceptance criteria

- [ ] An existing gtest test of a C component passes, unchanged, against a Rust component that exports the same C functions, with generated mocks for the C functions the Rust code calls: an end-to-end test.

## Questions

- Where do the declarations for the mocks come from: the C headers the Rust component's C header includes, a list in the testing block, or the C headers of the components it requires?
- Does clanguru's partial-link approach work on a Rust static library, which also carries the Rust standard library?

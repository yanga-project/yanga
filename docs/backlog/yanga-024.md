---
status: Open
priority: Medium
blocked_by: [YCORE-011]
related: [YANGA-015]
---

# [YANGA-024] Rust components in a C/C++ variant: same CMake targets, built by Cargo

## Summary

As a developer of a yanga product line, I want to write a component in Rust next to C components, so that it gets the same build targets as a C component and links into the same variant binary, whatever language it is written in.

## Description

yanga builds every component with generated CMake, as C/C++ only. A component written in Rust cannot be part of a variant today. The first use is SPLedY's `light_controller`: rewritten in Rust, called by the C scheduler, calling the C runtime environment (RTE) functions, and tested by its existing gtest test through its C function.

Rust code is built by Cargo, Rust's build tool. A Rust static library (`crate-type = ["staticlib"]`) is an ordinary `.a` file that a C linker accepts. C calls a Rust function exported as `extern "C"`, and Rust calls C functions declared in an `extern "C"` block.

## What exists

- [src/yanga/cmake/](../../src/yanga/cmake/): the CMake generators that create a component's targets and link the variant.
- [docs/reference/product.md](../reference/product.md) (components and `sources:`), [docs/explanation/concepts.md](../explanation/concepts.md).
- [YANGA-015](yanga-015.md) and its page [rust-for-yanga-developers.md](yanga-015/rust-for-yanga-developers.md): the Rust and Cargo words with their CMake parallels, and the tested way to drive Cargo from a `Cargo.toml` generated into the build folder, with the KConfig selection as `cfg` flags and `autoconf.rs`.
- Corrosion (`corrosion-rs/corrosion`, at `c4a90ea`): a CMake module that runs Cargo from a CMake custom target and imports the result as a CMake target. It needs the crate's own `Cargo.toml` and runs no Rust tests.

## Scope decisions

- **CMake runs Cargo; only the CMake backend knows Rust.** yanga's CMake generator gives a Rust component the same kind of targets as a C component, and a generated custom command runs Cargo for that one component. `cmake --build` alone rebuilds everything. Reason: a component's build targets must not depend on its language. Rejected: a yanga pipeline step that runs Cargo before CMake, because Rust code would then be outside the CMake build; Corrosion, because it is a fetched CMake dependency that needs a `Cargo.toml` and runs no tests; calling `rustc` without Cargo, because Cargo is what handles Rust dependencies; Cargo linking the C components, because the C side would lose yanga's CMake features. Showing yanga-core coordinating two build tools is not a goal of this item.
- **A component is Rust when its `sources:` are `.rs` files.** No new key in `yanga.yaml`. A component with both C and Rust sources is an error that names the component. Reason: no new configuration for what the sources already say.
- **One Rust static library per component,** linked by the variant like a C component library. Reason: it matches the per-component targets. Checked on 2026-12-02 on macOS with clang and Rust 1.100.0: two Rust static libraries, both using the Rust standard library, link into one C program and run. If the same link clashes with gcc on Linux, the fallback is one generated Rust library per variant fed by the component targets.
- **`yanga.yaml` stays the only description.** The user writes no `Cargo.toml`; yanga generates it into the build folder, as decided in YANGA-015. Reason: build files are generated from the product line description, whatever the build tool.
- **The CMake custom command lists the component's `.rs` sources as inputs,** so CMake runs Cargo again only when they change. Reason: yanga knows the sources from `yanga.yaml`.
- **The feature selection reaches Rust components through yanga-core.** `KConfigGen` writes `autoconf.rs` and a file with the compiler flags (YCORE-011, with kspl's writers from KSPL-001); the generated Cargo call passes the flags and the path of `autoconf.rs` to every Rust component. Reason: one selection for C and Rust, written where `autoconf.h` is written.
- **Each Rust component gets its own Cargo build folder.** Reason: Ninja builds components in parallel, and Cargo runs sharing one folder would wait for each other. Libraries from crates.io are out of scope, so nothing is compiled twice.

## Out of scope

- Libraries from crates.io in a Rust component.
- Coverage of Rust code (it needs LLVM's coverage tools, not gcov).
- Cross compiling Rust (mapping a platform's C toolchain to a Rust target name).
- Generating the C header for a Rust function; the header is written by hand.
- Rust-only product lines built by Cargo alone: YANGA-015.

## Acceptance criteria

- [ ] A variant with one C component and one Rust component that call each other builds with `yanga run` and runs: an end-to-end test in yanga's test suite.
- [ ] A Rust component has the same component targets as a C component: checked in the generated CMake by a test.
- [ ] Changing only a `.rs` source rebuilds the Rust component and relinks the variant; a second build without changes runs no Cargo command: an end-to-end test.
- [ ] A Rust component compiles code under `#[cfg(CONFIG_X)]` only when `CONFIG_X` is selected, and reads `autoconf.rs` constants: an end-to-end test with two variants.
- [ ] A component with both `.c` and `.rs` sources stops yanga with a message that names the component: a unit test.
- [ ] The same end-to-end build passes on Linux with gcc in yanga's CI.

## Questions

- How does the C link get the system libraries a Rust static library needs (Cargo prints them with `--print native-static-libs`)?
- Are Rust unit tests (`cargo test`) part of this item, or is the gtest test through the C function enough at first?

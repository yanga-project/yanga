# Rust and Cargo for a yanga developer

This page explains the Rust words used in YANGA-015, each next to the thing you already know from yanga and CMake. It assumes no Rust knowledge. Where a Rust idea has no CMake parallel, the page says so.

## 1. The tools

- **rustc** is the Rust compiler. Parallel: `gcc` or `clang`. You almost never call it yourself.
- **Cargo** is the one tool every Rust developer uses. It reads a project file, finds the dependencies, calls `rustc` for each file in the right order, runs the tests, and downloads libraries. Parallel: CMake, Ninja, CTest and pip in one command. `cargo build` is like `cmake -B build && cmake --build build`. `cargo test` is like building the gtest executables and running them.
- **rustup** installs Rust itself (compiler, Cargo, standard library) and can install extra targets for cross compiling. Parallel: what poks does for the gcc and clang toolchains in a yanga project.
- **crates.io** is the public registry of Rust libraries. Parallel: PyPI for Python. For yanga, the parallel is a component from an external project.

## 2. Crate and package: the building block

- A **crate** is what `rustc` compiles in one go: either a **library crate** (code other crates use) or a **binary crate** (an executable with a `main` function). Parallel: one CMake target, `add_library` or `add_executable`.
- A **package** is a folder with a `Cargo.toml` file and a `src/` folder. It holds one library crate, one or more binary crates, or both. In everyday talk people say "crate" for the package too, and the item does the same. Parallel: a folder with its own `CMakeLists.txt`, or a yanga component folder with its `yanga.yaml` entry.
- `Cargo.toml` names the package and lists what it depends on. Cargo finds the sources by convention: `src/lib.rs` for a library, `src/main.rs` for an executable. There is no list of source files. Parallel: the component entry in `yanga.yaml` with its `sources:`, except that Cargo needs no `sources:` list.

A small library component `greeter`:

```text
greeter/
├── Cargo.toml
└── src/
    └── lib.rs
```

```toml
# greeter/Cargo.toml
[package]
name = "greeter"
version = "0.1.0"
edition = "2021"
```

```rust
// greeter/src/lib.rs
pub fn hello() -> &'static str {
    "Hello"
}
```

## 3. Dependencies: no headers, no include directories

Rust has no header files. A crate that uses `greeter` names it as a dependency in its `Cargo.toml`, and in the code writes `greeter::hello()`. The compiler reads the interface from the compiled `greeter` crate itself.

```toml
# main/Cargo.toml
[package]
name = "main"
version = "0.1.0"
edition = "2021"

[dependencies]
greeter = { path = "../greeter" }
```

- A **path dependency** (`path = "../greeter"`) points at another crate's folder on disk. Parallel: `target_link_libraries(main PRIVATE greeter)` plus the include directories that come with it, in one line.
- **Renaming a dependency**: `light = { path = "../light_rgb", package = "light_rgb" }` lets the code say `light::on()` while the crate behind it is `light_rgb`. Parallel: two yanga components that provide the same header, and the variant chooses which one is linked. This is how a variant could swap one implementation for another. Tested on 2026-11-27 with Cargo 1.100.0: it works with `path`.

## 4. Workspace and build folder

- A **workspace** is a top `Cargo.toml` that lists several packages as members, so one `cargo build` builds them all into one shared build folder. Parallel: a top-level `CMakeLists.txt` with `add_subdirectory()` for each component.
- The build folder is called `target/` by default. `cargo build --target-dir <folder>` moves it. Parallel: yanga's `build/<variant>/<platform>/` folder. Each variant can have its own.
- **Catch for yanga:** a member of a workspace finds its workspace by looking in its own parent folders. If yanga generated a workspace inside `build/<variant>/<platform>/`, the component crates in the source tree would not find it, because the build folder is not one of their parents. A way around this is in section 8.

## 5. Feature selection: no preprocessor

Rust has no preprocessor, so there is no `#ifdef` and no `#define`. It has two other tools.

**Conditional compilation with `cfg`.** Code can be marked so that it is compiled only when a flag is set:

```rust
#[cfg(CONFIG_GERMAN)]
pub fn hello() -> &'static str { "Hallo" }

#[cfg(not(CONFIG_GERMAN))]
pub fn hello() -> &'static str { "Hello" }
```

- `#[cfg(CONFIG_GERMAN)]` in front of a function, a module or a line is the parallel of `#ifdef CONFIG_GERMAN ... #endif` around it. The code that is left out is not compiled at all.
- The flag is set with `--cfg CONFIG_GERMAN` on the compiler command line. Parallel: `-DCONFIG_GERMAN`.
- yanga can hand such flags to every crate of the build through Cargo's command line (`cargo build --config 'build.rustflags=["--cfg", "CONFIG_GERMAN"]'`). Parallel: a compile definition set for the whole CMake build. The user's crates stay as they are.
- The Linux kernel does exactly this from its own Kconfig: every selected symbol becomes a `--cfg CONFIG_...` flag.
- A small catch: newer Rust versions warn about a `cfg` name they do not know (the lint is called `unexpected_cfgs`). yanga tells the compiler which names exist with one more flag per KConfig symbol, `--check-cfg cfg(CONFIG_GERMAN)`, in the same `rustflags`. Since yanga knows the whole feature model, it can declare every symbol, selected or not. Tested on 2026-11-27: without the flag Cargo prints the warning, with it the build is clean.

**Constants for values.** For a value such as a number or a text, yanga would write a file `autoconf.rs` next to today's `autoconf.h`:

```rust
// autoconf.rs, generated by yanga from the KConfig selection
pub const CONFIG_GERMAN: bool = true;
pub const CONFIG_GREETING_COUNT: u32 = 3;
```

Parallel: `autoconf.h` with `#define CONFIG_GREETING_COUNT 3`. The code reads it with `include!(env!("YANGA_AUTOCONF"));` (the parallel of `#include "autoconf.h"`). yanga sets `YANGA_AUTOCONF` to the file's path on the Cargo command line (`--config env.YANGA_AUTOCONF="<path>"`). Parallel: the include directory yanga adds for `autoconf.h`. Tested on 2026-11-27. The name `YANGA_AUTOCONF` is only an example.

## 6. Cargo features, and why the item does not use them

Cargo has its own on/off switches, called **features**. A package declares them in its `Cargo.toml`, and whoever depends on the package switches them on.

```toml
[features]
german = []
```

Parallel: `option(GERMAN "..." OFF)` in a component's `CMakeLists.txt`.

The catch: if two crates in one build depend on the same package and switch on different features, Cargo builds that package once with **all** of them switched on. The Cargo docs call this "additive": features may only add things, never exclude each other. So "German or English, never both" cannot be a pair of Cargo features. A KConfig `choice` can express it. That is why the item takes the selection from KConfig and turns it into `cfg` flags and constants, and leaves Cargo features out.

## 7. Build scripts, tests, coverage, embedded

- A **build script** is a file `build.rs` in a crate that Cargo runs before it compiles that crate. It can generate code or set flags for that one crate. Parallel: an `add_custom_command` that runs before a target is compiled. The item avoids it, because it would mean adding a file to every user crate.
- **Tests** in Rust are functions marked `#[test]`, usually in the same file as the code. `cargo test` builds a test executable per crate and runs it. Parallel: gtest plus CTest in one command.
- **Test results file**: plain `cargo test` on the stable Rust release writes no JUnit XML file, so it cannot feed yanga's report as gtest does. A separate test runner, **cargo-nextest**, runs the same tests and writes JUnit. This is one reason reports wait for a later increment.
- **Coverage**: **cargo-llvm-cov** runs the tests with coverage and writes lcov or Cobertura files. Parallel: gcov with gcovr.
- **Embedded**: Rust cross compiles with `cargo build --target <target name>`, for example `thumbv7em-none-eabihf` for an ARM Cortex-M4. Code for a microcontroller without an operating system is marked `#![no_std]`: it uses no standard library. Parallel: a bare-metal gcc toolchain file and no libc.

## 8. How a yanga variant could map onto this (proposal, not decided)

Take the `mini` template: components `main` and `greeter`, variants `EnglishVariant` and `GermanVariant`. The principle is the same as for C: `yanga.yaml` is the only description of the components, and every build file is generated into the build folder. The user writes no `Cargo.toml`, as the user writes no `CMakeLists.txt` per component today.

The user writes:

```yaml
# yanga.yaml (as today, with Rust sources)
components:
  - name: greeter
    sources: [src/lib.rs]
  - name: main
    sources: [src/main.rs]
    required_components: [greeter]
```

For `GermanVariant` on platform `host`, `yanga.cargo` writes into `build/GermanVariant/host/`:

- one generated `Cargo.toml` per selected component, which points at that component's sources in the source tree and lists its `required_components` as path dependencies;
- one generated top `Cargo.toml` (a workspace) with the selected components as members, so one `cargo build` builds the whole variant. Because the generated component files sit inside the build folder, below the workspace, the catch from section 4 does not apply.

```toml
# build/GermanVariant/host/greeter/Cargo.toml, generated
[package]
name = "greeter"
version = "0.1.0"
edition = "2021"

[lib]
path = "../../../../src/greeter/src/lib.rs"   # the source in the source tree
```

Then yanga runs `cargo build` and `cargo test` in that folder, with the KConfig selection as `cfg` flags. Parallel: today's `GenerateBuildSystemFiles` and `ExecuteBuild`, with Cargo files instead of CMake files.

Tested on 2026-11-27 with Cargo 1.100.0 in a throwaway project: a generated workspace in the build folder, with generated component `Cargo.toml` files whose `path =` points at sources in the source tree, builds and runs. `cargo test` runs the tests in those sources. A second build folder without `CONFIG_GERMAN` builds the same sources as the English variant. The source tree stays untouched: no `Cargo.toml`, no `target/` folder in it.

Open: where `main()` lives (in a component, or generated into the variant crate), and how a variant swaps one implementation for another (the renaming in section 3).

**What yanga itself knows.** yanga-core keeps its model: components, variants, platforms, KConfig selection. Only the `yanga.cargo` module knows that Cargo exists, as only `yanga.zephyr` knows that west exists. A Rust component in `yanga.yaml` has the same keys as a C component.

## 9. Other words in the item

- **Increment**: one step of delivery that works on its own and that you can try. The item splits the work into three such steps. Only the first is designed in detail now.
- **Thin slice**: the first increment, made as small as possible while still working end to end (from `yanga run` to a built and tested variant).
- **rustflags**: the extra flags Cargo passes to every `rustc` call. Parallel: `CMAKE_C_FLAGS`.

# Hello Yanga

A C project built with [Yanga](https://github.com/yanga-project/yanga). It supports multiple product variants and target platforms.

## Prerequisites

- Python 3.11 or newer
- Git
- [pipx](https://pipx.pypa.io) to install Python tools (recommended)

Everything else is installed automatically by the build pipeline: the compiler toolchain, CMake and Ninja are fetched via [poks](https://github.com/cuinixam/poks) (see `poks.json`), and external source dependencies via west.

## Getting started

```bash
pipx install yanga
yanga run
```

`yanga run` lets you pick a variant and platform interactively, then runs the whole pipeline: it creates the project virtual environment (`.venv`), installs the build tools and dependencies, and builds.

Non-interactive examples:

```bash
# Build the German variant as a host executable
yanga run --variant GermanVariant --platform host_exe --build-type Debug

# Run the unit tests and generate the HTML report
yanga run --variant EnglishVariant --platform gtest --target report
```

Build outputs land in `.yanga/build/variants/<variant>/<platform>/`. The test report is generated at `.yanga/build/variants/<variant>/gtest/reports/index.html`.

## Product line overview

Build the report of each variant, then build the product line overview:

```bash
yanga run --variant EnglishVariant --platform gtest --target report
yanga run --variant GermanVariant --platform gtest --target report
.venv/bin/pypeline run --config-file spl_pypeline.yaml  # on Windows: .venv\Scripts\pypeline run --config-file spl_pypeline.yaml
```

Use the pypeline of the project, because the steps of `spl_pypeline.yaml` are installed in its environment. Open `.yanga/build/index.html`: it shows each variant with its builds and the links to their reports. The SPL report is in `.yanga/build/spl/reports/`.

Each variant also has an aggregated report in `.yanga/build/variants/<variant>/aggregated/reports/`, linked on the variant's card. It merges the trace items of all builds of the variant. Build each variant on both platforms (`host_exe` and `gtest`) to see it answer the warning of the `host_exe` build: the specification of the greeter has no test there, because `host_exe` builds no tests, but the `gtest` build tests it.

## Project layout

| Path | Content |
| --- | --- |
| `src/` | Components (sources, tests, docs) and the variants configuration (`src/yanga.yaml`) |
| `platforms/` | Platform definitions and CMake toolchain files |
| `yanga.yaml` | The build pipeline |
| `poks.json` | Pinned build tools (compiler, CMake, Ninja) |
| `KConfig` | The feature model; variants select features via `config_*.txt` files |
| `spl_pypeline.yaml`, `spl_overview.html.jinja` | The pipeline and the page template of the product line overview |
| `docs/`, `index.md`, `conf.py` | Sphinx documentation and report configuration |

## Working in VS Code

Open the project folder in VS Code. CMake kits and variants are preconfigured in `.vscode/`. Alternatively use the dev container in `.devcontainer/`, which has all tools preinstalled.

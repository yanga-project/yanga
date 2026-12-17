---
status: Done (2026-12-17)
priority: Medium
related: [SPLED-019]
blocked_by: [YCORE-010]
---

# [YANGA-021] Variant pytest tests get the binding under one name and the feature selection

## Summary

As the author of variant tests in a product line, I want one pytest test file that runs in every variant and checks what the variant's features select, so that a variant test is written once and not copied into every variant.

## Description

yanga builds a variant's pytest tests against a binding named after the variant, `<variant>_binding`, and puts its folder on `PYTHONPATH`. A test imports it by that name. A test file meant for several variants cannot do that, because the name differs per variant.

A test also cannot see the variant's features. The behaviour a test checks often depends on them, for example the colour of the light or whether the brightness follows a knob or changes by itself. Without the features a test file can only be written for one variant.

## What exists

- [pytest.py](../../src/yanga/cmake/pytest.py): `PytestBindingCreator` names the binding `<name>_binding`; for a variant test the name is the variant name. The pytest command puts the build folder on `PYTHONPATH`.
- yanga-core: `KConfigGen` writes the resolved features as JSON and registers the file in the data registry (`FeaturesReportRelevantFile`); the reports read it from there as `features`.
- YANGA-013 decided that a test imports what it needs from the folder on `PYTHONPATH`, rejected environment variables and a pytest plugin.

## Scope decisions

- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer. Reason: python-semantic-release would make a major release from it. The changes listed under What users see as breaking are released in a minor version and named in the commit subject.
- **The binding of a variant test is named `variant_binding`**, for every variant. Component tests keep `<component>_binding`. Reason: a test file shared by variants imports one name. Rejected: keeping the variant name and adding a second module, which gives two names for one binding.
- **yanga writes a module `variant_features.py` next to the binding**, with one constant per feature symbol from the JSON that `KConfigGen` registers: a bool for a bool symbol, the value for a string, int or hex symbol. A test reads `variant_features.BLINKING`. Reason: the same way as the binding, through the folder on `PYTHONPATH` (YANGA-013). Rejected: an environment variable with the path of the JSON, which YANGA-013 already rejected. When `KConfigGen` did not run, the module is empty. (tristate clause dropped by the human on 2026-12-17: kspl cannot write a tristate value)
- **The constants have the names of the symbols without the `CONFIG_` prefix**, as `features` in the report templates. Reason: a test and a report page use the same names.
- **yanga-core first: `KConfigGen` registers the features JSON on every run, also when it is skipped (YCORE-010).** A skipped, up-to-date `KConfigGen` registered no JSON, so a literal empty module would break every later `yanga run`. Decided by the human (2026-12-17): fix yanga-core first, then `variant_features.py` follows this item as written, empty when no features are registered. Rejected: keeping an existing module when no JSON is registered, which leaves stale features after a project removes its KConfig model. yanga needs the yanga-core release with YCORE-010 as its floor.
- **Which test files a variant runs stays as it is:** the variant's `testing` block lists them. A file outside the variant folder is listed by its relative path.

## What users see

- **The binding of a variant test is named `variant_binding`.** Breaking: a variant test that imports `<variant>_binding` must import `variant_binding`. The only known user is spledy, which migrates in SPLED-019. UAT: yes, through spledy. Why nothing existing does it: the name is fixed by yanga. Approved by the human (2026-12-17)
- **A variant test can import `variant_features`** with the variant's features. New, nothing breaks. UAT: yes, through spledy. Why: no other way for a test to see the features. Approved by the human (2026-12-17)

## Plan

1. `pytest.py`: the variant binding name `variant_binding`; write `variant_features.py` into the variant test build folder from the registered features JSON, and make the pytest command depend on it. Check: tests in `tests/test_cmake_pytest.py` for the binding name of a variant and of a component, and for the module content of a bool, a string and an int symbol, and an empty module without features.
2. `docs/reference/product.md` and the pytest section of `docs/how-to/add-component-tests.md`: the binding name of a variant test and `variant_features`, with an example of a test shared by variants. Check: the docs build.
3. Gate: `pypeline run`.

## Acceptance criteria

- [x] A variant test imports the binding as `variant_binding` in every variant. Check: test of the generated command.
- [x] `variant_features.py` holds one constant per feature symbol with the resolved value, and is empty when no features were generated. Check: parametrized test.
- [x] A component test still imports `<component>_binding`. Check: test.
- [x] The docs show a test file shared by two variants that reads a feature. Check: the docs build.

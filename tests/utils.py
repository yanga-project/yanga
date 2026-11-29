import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from py_app_dev.core.find import find_elements_of_type
from yanga_core.commands.run import RunCommand, RunCommandConfig

T = TypeVar("T")


def _assert_elements(elements: list[Any] | None, element_type: type[T], expected_count: int, filter_fn: Callable[[T], bool] | None = None) -> list[T]:
    """Helper method to assert and return elements based on type and optional filter."""
    assert elements is not None, "Elements list is None"
    found_elements = find_elements_of_type(elements, element_type)

    if expected_count != 0:
        assert found_elements, f"No element of type {element_type.__name__} found"

    filtered_elements = found_elements
    if filter_fn:
        filtered_elements = [elem for elem in found_elements if filter_fn(elem)]

    assert len(filtered_elements) == expected_count, f"Expected {expected_count} elements of type {element_type.__name__} that met the criteria, but found {len(filtered_elements)}"

    return filtered_elements


def assert_element_of_type(elements: list[Any] | None, element_type: type[T], filter_fn: Callable[[T], bool] | None = None) -> T:
    """Assert that exactly one element of the given type exists, optionally needs to meet filter condition."""
    return _assert_elements(elements, element_type, 1, filter_fn)[0]


def assert_elements_of_type(elements: list[Any] | None, element_type: type[T], count: int, filter_fn: Callable[[T], bool] | None = None) -> list[T]:
    """Assert that exactly `count` elements of the given type exist, optionally needs to meet filter condition."""
    return _assert_elements(elements, element_type, count, filter_fn)


def write_file(file: Path, content: str) -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content)
    return file


def this_repository_root_dir() -> Path:
    return Path(__file__).parent.parent.absolute()


def build_report(project_dir: Path, platform: str, variant: str, component_name: str | None = None) -> Path:
    """Build the report target and return the folder of the report."""
    config = RunCommandConfig(project_dir, platform, variant, not_interactive=True, target="report", component_name=component_name)
    assert 0 == RunCommand().do_run(config)
    build_dir = project_dir / ".yanga/build/variants" / variant / platform
    if platform == "host_exe":
        build_dir = build_dir / "Debug"
    return build_dir / component_name / "reports" if component_name else build_dir / "reports"


def project_pypeline(project_dir: Path) -> Path:
    return project_dir / (".venv/Scripts/pypeline.exe" if sys.platform == "win32" else ".venv/bin/pypeline")


NO_FINDINGS = "No findings: every trace item of this report satisfies the traceability rules."


def read_findings_file(report_dir: Path) -> list[tuple[str, str]]:
    """The findings of a report as (rule, trace item): the rule is the first part of a finding's schema path, without its index."""
    report = json.loads((report_dir / "schema_violations.json").read_text(encoding="utf-8"))
    return [(re.sub(r"\[\d+\]$", "", warning["details"]["schema_path"].split(" > ")[0]), need) for need, warnings in report["validation_warnings"].items() for warning in warnings]


def read_needs(report_dir: Path) -> dict[str, dict[str, Any]]:
    needs_json = json.loads((report_dir / "needs.json").read_text(encoding="utf-8"))
    needs: dict[str, dict[str, Any]] = needs_json["versions"][needs_json["current_version"]]["needs"]
    return needs

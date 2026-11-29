import json
import re
import runpy
from pathlib import Path
from typing import Any

from yanga_core.commands.run import RunCommand, RunCommandConfig

from yanga.kickstart.create import KickstartProject

NO_FINDINGS = "No findings: every trace item of this report satisfies the traceability rules."


def build_report(project_dir: Path, component_name: str | None = None) -> Path:
    config = RunCommandConfig(project_dir, "gtest", "EnglishVariant", not_interactive=True, target="report", component_name=component_name)
    assert 0 == RunCommand().do_run(config)
    gtest_dir = project_dir / ".yanga/build/variants/EnglishVariant/gtest"
    return gtest_dir / component_name / "reports" if component_name else gtest_dir / "reports"


def read_findings_file(report_dir: Path) -> list[tuple[str, str]]:
    """The findings of a report as (rule, trace item): the rule is the first part of a finding's schema path, without its index."""
    report = json.loads((report_dir / "schema_violations.json").read_text(encoding="utf-8"))
    return [(re.sub(r"\[\d+\]$", "", warning["details"]["schema_path"].split(" > ")[0]), need) for need, warnings in report["validation_warnings"].items() for warning in warnings]


def read_needs(report_dir: Path) -> dict[str, dict[str, Any]]:
    needs_json = json.loads((report_dir / "needs.json").read_text(encoding="utf-8"))
    needs: dict[str, dict[str, Any]] = needs_json["versions"][needs_json["current_version"]]["needs"]
    return needs


def graph_link_target(page: str) -> str:
    match = re.search(r'<a [^>]*href="([^"]*trace_graph\.html[^"]*)"[^>]*>\s*Open the trace graph', page)
    assert match, "The page has no link 'Open the trace graph'"
    return match.group(1)


def test_conf_has_trace_model(tmp_path: Path) -> None:
    KickstartProject(tmp_path).run()

    conf = runpy.run_path(str(tmp_path / "conf.py"))

    assert [need_type["directive"] for need_type in conf["needs_types"]] == ["spec", "impl", "test"]
    assert {"implements", "tests", "results"} <= set(conf["needs_links"])
    schemas = {schema["id"]: schema for schema in conf["needs_schema_definitions"]["schemas"]}
    assert list(schemas) == ["test-results-required", "test-traces-to-spec", "impl-traces-to-spec", "spec-is-tested", "spec-is-implemented"]
    assert [schemas[rule].get("severity") for rule in ("spec-is-tested", "spec-is-implemented")] == ["warning", "warning"]
    assert "sphinx_needs_trace" in conf["extensions"]
    assert conf["needs_build_json"] is True


def test_variant_report_has_complete_trace_chain(mini_project: Path) -> None:
    report_dir = build_report(mini_project)

    page = (report_dir / "docs/traceability.html").read_text(encoding="utf-8")
    assert NO_FINDINGS in page
    assert graph_link_target(page).endswith("trace_graph.html")
    assert read_findings_file(report_dir) == []
    needs = read_needs(report_dir)
    gtest_case_ids = [need_id for need_id, need in needs.items() if need["type"] == "testcase" and need.get("classname") == "GreeterTest" and need.get("case") == "Greeting"]
    assert gtest_case_ids
    assert set(gtest_case_ids) <= set(needs["TEST_G-001"]["results"])

    greeter_test = mini_project / "src/greeter/greeter_test.cc"
    greeter_test_lines = greeter_test.read_text(encoding="utf-8").splitlines(keepends=True)
    kept_lines = [line for line in greeter_test_lines if "tests: SWDD_G-100" not in line]
    assert len(kept_lines) < len(greeter_test_lines), "The test has no 'tests: SWDD_G-100' line"
    greeter_test.write_text("".join(kept_lines), encoding="utf-8")

    findings = set(read_findings_file(build_report(mini_project)))
    assert {("spec-is-tested", "SWDD_G-100"), ("test-traces-to-spec", "TEST_G-001")} <= findings


def test_component_report_opens_graph_on_component(mini_project: Path) -> None:
    report_dir = build_report(mini_project, "greeter")

    page = (report_dir / "docs/traceability.html").read_text(encoding="utf-8")
    assert graph_link_target(page).endswith("trace_graph.html#start=greeter")
    assert (report_dir / "needs.json").exists()

import re
import runpy
from pathlib import Path

from tests.utils import NO_FINDINGS, build_report, read_findings_file, read_needs
from yanga.kickstart.create import KickstartProject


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
    report_dir = build_report(mini_project, "gtest", "EnglishVariant")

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

    findings = set(read_findings_file(build_report(mini_project, "gtest", "EnglishVariant")))
    assert {("spec-is-tested", "SWDD_G-100"), ("test-traces-to-spec", "TEST_G-001")} <= findings


def test_component_report_opens_graph_on_component(mini_project: Path) -> None:
    report_dir = build_report(mini_project, "gtest", "EnglishVariant", "greeter")

    page = (report_dir / "docs/traceability.html").read_text(encoding="utf-8")
    assert graph_link_target(page).endswith("trace_graph.html#start=greeter")
    assert (report_dir / "needs.json").exists()

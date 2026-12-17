import dataclasses
import re
import runpy
from pathlib import Path
from typing import Any

import jinja2
import pytest
from py_app_dev.core.exceptions import UserNotificationException
from yanga_core.docs.sphinx import SphinxConfig, SphinxReportConfig
from yanga_core.domain.execution_context import UserRequest, UserRequestScope
from yanga_core.domain.reports import ComponentReportData, ReportRelevantFiles, ReportRelevantFileType, ReportRelevantHtmlContent, ReportScope, VariantReportData

from yanga.kickstart.create import KickstartProject


def test_create_project_from_template(tmp_path):
    out_dir = tmp_path / "out"
    KickstartProject(project_dir=out_dir).run()
    files = ["README.md", "AGENTS.md", "poks.json", "yanga.yaml", "src/main.c", "src/greeter/greeter.c"]
    for file in files:
        assert (out_dir / file).exists()


def test_create_project_fails_if_out_is_not_empty(tmp_path: Path) -> None:
    tmp_path.joinpath("some_file.txt").write_text("some content")
    with pytest.raises(UserNotificationException):
        KickstartProject(tmp_path).run()
    KickstartProject(tmp_path, force=True).run()
    assert tmp_path.joinpath("yanga.yaml").exists()


@pytest.fixture
def report_data(tmp_path: Path) -> SphinxReportConfig:
    KickstartProject(project_dir=tmp_path).run()

    def entry(tags: list[str], file_type: ReportRelevantFileType, name: str) -> ReportRelevantFiles:
        file = tmp_path / "build" / f"{'_'.join(tags)}_{name.replace(' ', '_')}"
        html = ReportRelevantHtmlContent(name=name, index_html=file / "index.html") if file_type == ReportRelevantFileType.HTML else None
        files = [] if html else [file.with_suffix(".md")]
        return ReportRelevantFiles(target=UserRequest(UserRequestScope.VARIANT), file_type=file_type, files_to_be_included=files, html_content=html, tags=tags)

    md, html = ReportRelevantFileType.OTHER, ReportRelevantFileType.HTML
    unit = ComponentReportData(
        name="greeter",
        files=[
            entry(["component", "sources", "greeter"], ReportRelevantFileType.SOURCES, "sources"),
            entry(["component", "test", "greeter"], ReportRelevantFileType.TEST_RESULT, "test"),
            entry(["component", "coverage", "greeter"], html, "Coverage"),
            entry(["component", "static-analysis", "greeter"], html, "Static Analysis"),
        ],
    )
    container = ComponentReportData(name="app", subcomponents=["greeter"], files=[entry(["container", "docs", "app"], md, "docs")])
    integration = ComponentReportData(
        name="integ",
        files=[entry(["integration", "test", "integ"], ReportRelevantFileType.TEST_RESULT, "test"), entry(["integration", "coverage", "integ"], html, "Coverage")],
    )
    variant = VariantReportData(
        files=[
            entry(["component", "merged", "coverage"], html, "Coverage"),
            entry(["integration", "merged", "coverage"], html, "Coverage"),
            entry(["overall", "coverage"], html, "Coverage"),
            entry(["variant", "test"], ReportRelevantFileType.TEST_RESULT, "test"),
            entry(["variant", "coverage"], html, "Coverage"),
            entry(["variant", "configuration"], md, "configuration"),
            entry([], md, "untagged"),
        ]
    )
    return SphinxReportConfig(project_dir=tmp_path, variant_name="English", components=[unit, container, integration], variant_data=variant)


def render(page: Path, report_data: SphinxReportConfig) -> str:
    return jinja2.Environment(autoescape=jinja2.select_autoescape(default_for_string=False)).from_string(page.read_text()).render(report_data=report_data, env={"timestamp": "now"})


def headings(page: Path, report_data: SphinxReportConfig) -> list[str]:
    return [line for line in render(page, report_data).splitlines() if line.startswith("#")]


def toctree_names(project_dir: Path, report_data: SphinxReportConfig) -> list[str]:
    def name(line: str) -> str:
        if match := re.match(r"(.+?)\s*<.*>$", line):
            return match.group(1)
        page = project_dir / f"{line.lstrip('/')}.md"
        if line.startswith("/docs/") and page.exists():
            return headings(page, report_data)[0][2:]
        return line

    toctree = render(project_dir / "index.md", report_data).split("```{toctree}")[1].split("```")[0]
    return [name(line.strip()) for line in toctree.splitlines() if line.strip() and not line.strip().startswith(":")]


def without_container_entries(report_data: SphinxReportConfig) -> SphinxReportConfig:
    components = [dataclasses.replace(component, files=[]) if component.subcomponents else component for component in report_data.components]
    return dataclasses.replace(report_data, components=components)


def without_integration_entries(report_data: SphinxReportConfig) -> SphinxReportConfig:
    def kept(files: list[ReportRelevantFiles]) -> list[ReportRelevantFiles]:
        return [file for file in files if "integration" not in file.tags]

    components = [dataclasses.replace(component, files=kept(component.files)) for component in report_data.components]
    variant_data = dataclasses.replace(report_data.variant_data, files=kept(report_data.variant_data.files)) if report_data.variant_data else None
    return dataclasses.replace(report_data, components=components, variant_data=variant_data)


def run_conf(project_dir: Path, report_data: SphinxReportConfig, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    report_config_file = project_dir / "report_config.json"
    report_data.to_json_file(report_config_file)
    monkeypatch.setenv(SphinxConfig.REPORT_CONFIGURATION_FILE_ENV_NAME, str(report_config_file))
    return runpy.run_path(str(project_dir / "conf.py"))


def test_variant_report_toctree_has_no_duplicate_names(tmp_path: Path, report_data: SphinxReportConfig) -> None:
    names = toctree_names(tmp_path, report_data)

    assert len(names) == len(set(names)), names


def test_variant_report_has_the_chapters_integrations_and_verification_results(tmp_path: Path, report_data: SphinxReportConfig) -> None:
    names = toctree_names(tmp_path, report_data)

    assert {"Integrations", "Verification Results"} <= set(names)
    assert not {"Reports", "/docs/reports"} & set(names)
    assert headings(tmp_path / "docs/integrations.md", report_data) == ["# Integrations", "## integ"]
    assert headings(tmp_path / "docs/verification_results.md", report_data) == ["# Verification Results", "## All components", "## All Integrations", "## Variant", "## Overall"]


NO_INTEGRATIONS = "This variant has no integration components on this platform."


@pytest.mark.parametrize("integration_entries", [True, False], ids=["integration-component", "no-integration-entries"])
def test_variant_report_lists_the_chapter_integrations_in_every_case(tmp_path: Path, report_data: SphinxReportConfig, integration_entries: bool) -> None:
    data = report_data if integration_entries else without_integration_entries(report_data)

    assert "/docs/integrations" in render(tmp_path / "index.md", data).splitlines()
    assert "Integrations" in toctree_names(tmp_path, data)


@pytest.mark.parametrize("integration_entries", [True, False], ids=["integration-component", "no-integration-entries"])
def test_integrations_page_says_when_the_variant_has_no_integration_components(tmp_path: Path, report_data: SphinxReportConfig, integration_entries: bool) -> None:
    data = report_data if integration_entries else without_integration_entries(report_data)

    page = tmp_path / "docs/integrations.md"
    assert (NO_INTEGRATIONS in render(page, data).splitlines()) != integration_entries
    assert headings(page, data) == ["# Integrations", *(["## integ"] if integration_entries else [])]
    assert "_scope" not in page.read_text()


@pytest.mark.parametrize(
    ("scope", "integration_entries", "built"),
    [
        (ReportScope.VARIANT, True, True),
        (ReportScope.VARIANT, False, True),
        (ReportScope.COMPONENT, False, False),
        (ReportScope.SPL, False, False),
    ],
    ids=["variant-with-integration", "variant-without-integration", "component-report", "spl-report"],
)
def test_integrations_page_is_built_only_in_a_variant_report(
    tmp_path: Path, report_data: SphinxReportConfig, monkeypatch: pytest.MonkeyPatch, scope: ReportScope, integration_entries: bool, built: bool
) -> None:
    data = dataclasses.replace(report_data if integration_entries else without_integration_entries(report_data), scope=scope)

    conf = run_conf(tmp_path, data, monkeypatch)

    assert ("docs/integrations.md" in conf["exclude_patterns"]) != built
    assert "docs/integrations.md" in conf["include_patterns"] or not built


def test_variant_report_has_the_chapter_containers_for_a_container_with_own_pages(tmp_path: Path, report_data: SphinxReportConfig) -> None:
    assert "/docs/containers" in render(tmp_path / "index.md", report_data).splitlines()
    assert "Containers" in toctree_names(tmp_path, report_data)
    page = tmp_path / "docs/containers.md"
    assert headings(page, report_data) == ["# Containers", "## app"]
    container_section = render(page, report_data).split("## app")[1]
    assert "/build/container_docs_app_docs.md" in container_section.splitlines()
    assert "greeter" in container_section
    assert headings(tmp_path / "docs/components.md", report_data) == ["# Components", "## greeter"]


def test_variant_report_has_no_chapter_containers_without_container_entries(tmp_path: Path, report_data: SphinxReportConfig) -> None:
    names = toctree_names(tmp_path, without_container_entries(report_data))

    assert not {"Containers", "/docs/containers"} & set(names)


@pytest.mark.parametrize("container_entries", [True, False], ids=["container-with-own-pages", "no-container-entries"])
def test_containers_page_is_built_only_for_a_container_with_own_pages(
    tmp_path: Path, report_data: SphinxReportConfig, monkeypatch: pytest.MonkeyPatch, container_entries: bool
) -> None:
    conf = run_conf(tmp_path, report_data if container_entries else without_container_entries(report_data), monkeypatch)

    assert ("docs/containers.md" in conf["include_patterns"]) == container_entries
    assert "docs/containers.md" not in conf["exclude_patterns"]
    assert {"docs/components.md", "docs/integrations.md", "docs/verification_results.md"} <= set(conf["include_patterns"])


def test_kickstart_project_has_the_report_pages_and_no_reports_page(tmp_path: Path) -> None:
    KickstartProject(project_dir=tmp_path).run()

    pages = {"docs/integrations.md", "docs/verification_results.md"}
    assert all((tmp_path / page).exists() for page in [*pages, "docs/containers.md"])
    assert not (tmp_path / "docs/reports.md").exists()
    include_patterns = set(runpy.run_path(str(tmp_path / "conf.py"))["include_patterns"])
    assert pages <= include_patterns
    assert "docs/reports.md" not in include_patterns

import json
import re
from pathlib import Path

import yaml
from py_app_dev.core.subprocess import SubprocessExecutor

from tests.utils import NO_FINDINGS, build_report, project_pypeline, read_findings_file, read_needs
from yanga.kickstart.create import KickstartProject


def aggregated_report_link(build_dir: Path, variant: str) -> str:
    manifest = json.loads((build_dir / "variants" / variant / "aggregated/publish_manifest.json").read_text(encoding="utf-8"))
    links = [entry["link"] for entry in manifest["entries"] if entry["kind"] == "REPORT"]
    assert len(links) == 1
    return str(links[0])


def test_project_has_aggregated_report(tmp_path: Path) -> None:
    KickstartProject(tmp_path).run()

    pipeline = yaml.safe_load((tmp_path / "spl_pypeline.yaml").read_text(encoding="utf-8"))["pipeline"]
    step = next(entry for entry in pipeline if entry["step"] == "BuildVariantAggregatedReports")
    assert step["config"]["root_doc"] == "docs/aggregated/index"
    assert (tmp_path / "docs/aggregated/index.md").exists()
    assert (tmp_path / "docs/aggregated/trace_items.md").exists()
    assert "has_variant_aggregated_scope" in (tmp_path / "conf.py").read_text(encoding="utf-8")


def test_aggregated_report_answers_host_exe_warning(mini_project: Path) -> None:
    host_exe_report = build_report(mini_project, "host_exe", "EnglishVariant")
    build_report(mini_project, "gtest", "EnglishVariant")
    build_report(mini_project, "gtest", "GermanVariant")

    result = SubprocessExecutor([str(project_pypeline(mini_project)), "run", "--config-file", "spl_pypeline.yaml"], cwd=mini_project).execute(handle_errors=False)
    assert result is not None
    assert result.returncode == 0, result.stdout + result.stderr

    build_dir = mini_project / ".yanga/build"
    assert ("spec-is-tested", "SWDD_G-100") in read_findings_file(host_exe_report)
    english_report = build_dir / "variants/EnglishVariant/aggregated/reports"
    assert read_findings_file(english_report) == []

    front_page = (build_dir / aggregated_report_link(build_dir, "EnglishVariant")).read_text(encoding="utf-8")
    assert NO_FINDINGS in front_page
    for type_title in ("Specification", "Implementation", "Test Case"):
        assert type_title in front_page
    needs = read_needs(english_report)
    assert needs["SWDD_G-100"]["platforms"] == ["gtest", "host_exe/Debug"]
    assert needs["TEST_G-001"]["platforms"] == ["gtest"]
    trace_items_page = (english_report / "docs/aggregated/trace_items.html").read_text(encoding="utf-8")
    assert "host_exe/Debug" in trace_items_page

    overview = (build_dir / "index.html").read_text(encoding="utf-8")
    for variant in ("EnglishVariant", "GermanVariant"):
        link = aggregated_report_link(build_dir, variant)
        assert (build_dir / link).exists()
        first_build_link = min(match.start() for match in re.finditer(rf'href="(variants/{variant}/[^"]*/reports/index\.html)"', overview) if match.group(1) != link)
        assert overview.index(f"<h2>{variant}</h2>") < overview.index(f'href="{link}"') < first_build_link

    assert read_needs(build_dir / "variants/GermanVariant/aggregated/reports")["SWDD_G-100"]["platforms"] == ["gtest"]

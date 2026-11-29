import json
import re
import sys
from pathlib import Path

import yaml
from py_app_dev.core.subprocess import SubprocessExecutor
from yanga_core.commands.run import RunCommand, RunCommandConfig

from yanga.kickstart.create import KickstartProject

SPL_STEPS = ["RegisterSplPaths", "GenerateSplReportConfig", "SphinxBuildReport", "WritePublishManifest", "CollectPublishManifests", "RenderSplOverview"]
VARIANTS = {"EnglishVariant": "Say hello in English.", "GermanVariant": "Say hello in German."}


def build_variant_report(project_dir: Path, variant: str) -> Path:
    assert 0 == RunCommand().do_run(RunCommandConfig(project_dir, "gtest", variant, not_interactive=True, target="report"))
    return project_dir / ".yanga/build/variants" / variant / "gtest"


def project_pypeline(project_dir: Path) -> Path:
    return project_dir / (".venv/Scripts/pypeline.exe" if sys.platform == "win32" else ".venv/bin/pypeline")


def test_project_has_spl_pipeline(tmp_path: Path) -> None:
    KickstartProject(tmp_path).run()

    spl_pipeline = yaml.safe_load((tmp_path / "spl_pypeline.yaml").read_text(encoding="utf-8"))
    assert [entry["step"] for entry in spl_pipeline["pipeline"]] == SPL_STEPS
    assert (tmp_path / "spl_overview.html.jinja").exists()
    yanga_config = yaml.safe_load((tmp_path / "yanga.yaml").read_text(encoding="utf-8"))
    assert yanga_config["pipeline"]["build"][-1]["step"] == "WritePublishManifest"


def test_spl_overview_links_variant_reports(mini_project: Path) -> None:
    for variant in VARIANTS:
        manifest = json.loads((build_variant_report(mini_project, variant) / "publish_manifest.json").read_text(encoding="utf-8"))
        report_links = [entry["link"] for entry in manifest["entries"] if entry["kind"] == "REPORT"]
        assert f"variants/{variant}/gtest/reports/index.html" in report_links

    result = SubprocessExecutor([str(project_pypeline(mini_project)), "run", "--config-file", "spl_pypeline.yaml"], cwd=mini_project).execute(handle_errors=False)
    assert result is not None
    assert result.returncode == 0, result.stdout + result.stderr

    build_dir = mini_project / ".yanga/build"
    page = (build_dir / "index.html").read_text(encoding="utf-8")
    for variant, description in VARIANTS.items():
        assert variant in page
        assert description in page
        assert f"variants/{variant}/gtest/reports/index.html" in page
    assert "spl/reports/index.html" in page
    links = [link for link in re.findall(r'href="([^"]*)"', page) if not link.startswith("#")]
    assert links
    for link in links:
        assert (build_dir / link.split("#")[0]).exists(), f"Dead link in the overview: {link}"
    for forbidden in ("<script", "<link", "src=", "@import", "url("):
        assert forbidden not in page

    spl_report = build_dir / "spl/reports"
    variants_page = (spl_report / "docs/variants.html").read_text(encoding="utf-8")
    assert all(variant in variants_page for variant in VARIANTS)
    assert not (spl_report / "docs/traceability.html").exists()
    english_report = build_dir / "variants/EnglishVariant/gtest/reports"
    assert (english_report / "docs/traceability.html").exists()
    assert not (english_report / "docs/variants.html").exists()

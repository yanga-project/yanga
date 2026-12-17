import os
from pathlib import Path
from typing import Any

import pytest
from mashumaro.exceptions import InvalidFieldValue, MissingField
from pypeline_semantic_release.check_ci_context import CIContext, CISystem
from yanga_core.domain.component_resolver import ComponentResolver
from yanga_core.domain.config import ComponentConfig, DocsConfig, TestingBlockConfig
from yanga_core.domain.execution_context import ExecutionContext, UserRequest, UserRequestScope
from yanga_core.domain.publish_manifest import PublishedFile, PublishKind
from yanga_core.domain.reports import ReportRelevantFiles, ReportRelevantFileType

from tests.conftest import make_execution_context
from tests.utils import assert_element_of_type, assert_elements_of_type, find_elements_of_type
from yanga.cmake.artifacts_locator import CMakeArtifactsLocator
from yanga.cmake.cmake_backend import (
    CMakeAddTargetCleanFiles,
    CMakeCustomTarget,
    CMakePath,
)
from yanga.cmake.reports import ReportCMakeGenerator
from yanga.cmake.sphinx_test_report import TestResultFile


@pytest.fixture
def create_executable_generator(execution_context: ExecutionContext, output_dir: Path) -> ReportCMakeGenerator:
    return ReportCMakeGenerator(execution_context, output_dir)


def test_generate(create_executable_generator: ReportCMakeGenerator) -> None:
    elements = create_executable_generator.generate()
    assert elements

    targets = assert_elements_of_type(elements, CMakeCustomTarget, 8)
    assert {target.name for target in targets} == {
        "CompA_docs",
        "CompA_results",
        "CompA_report",
        "CompBNotTestable_docs",
        "CompBNotTestable_results",
        "CompBNotTestable_report",
        "results",
        "report",
    }


def test_create_variant_cmake_elements(
    create_executable_generator: ReportCMakeGenerator,
) -> None:
    elements = create_executable_generator.create_variant_cmake_elements()

    custom_targets = assert_elements_of_type(elements, CMakeCustomTarget, 2)
    assert {target.name for target in custom_targets} == {"report", "results"}


def test_create_components_cmake_elements(
    create_executable_generator: ReportCMakeGenerator,
) -> None:
    elements = create_executable_generator.create_components_cmake_elements()
    assert {target.name for target in find_elements_of_type(elements, CMakeCustomTarget)} == {
        "CompA_docs",
        "CompA_report",
        "CompA_results",
        "CompBNotTestable_docs",
        "CompBNotTestable_report",
        "CompBNotTestable_results",
    }
    comp_cmd = assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_docs")
    assert [cmd.command for cmd in comp_cmd.commands] == ["clanguru"]
    comp_cmd = assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_report")
    assert [cmd.command for cmd in comp_cmd.commands] == ["${CMAKE_COMMAND}", "yanga_cmd", "${CMAKE_COMMAND}", "yanga_cmd"]


def test_report_targets_register_clean_files(create_executable_generator: ReportCMakeGenerator) -> None:
    elements = create_executable_generator.generate()

    clean_files = find_elements_of_type(elements, CMakeAddTargetCleanFiles)
    by_target = {entry.target: entry for entry in clean_files}

    for target_name in ("report", "CompA_report", "CompBNotTestable_report"):
        assert target_name in by_target, f"{target_name} must register its report dir for clean"
        paths = [str(file) for file in by_target[target_name].files]
        assert paths, f"{target_name} clean files should not be empty"


def test_exclude_productive_code(execution_context: ExecutionContext, output_dir: Path) -> None:
    configs = [
        ComponentConfig(name="CompA", path=Path("compA"), sources=["compA_source.cpp"], docs=DocsConfig(sources=["index.md"], exclude_productive_code=True)),
        ComponentConfig(name="CompB", path=Path("compB"), sources=["compB_source.cpp"], docs=DocsConfig(sources=["index.md"], exclude_productive_code=False)),
    ]
    # Override the mock's read-only components with resolved components for this test.
    execution_context.components = ComponentResolver(configs, [config.name for config in configs], execution_context.spl_paths).selected_components  # type: ignore[misc]

    gen = ReportCMakeGenerator(execution_context, output_dir)
    elements = gen.create_components_cmake_elements()

    assert {t.name for t in find_elements_of_type(elements, CMakeCustomTarget)} == {"CompA_docs", "CompA_results", "CompA_report", "CompB_results", "CompB_report", "CompB_docs"}
    assert assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_docs").commands == []
    # Only component B SOURCES shall be reported as relevant for the report
    report_relevant_files = execution_context.data_registry.find_data(ReportRelevantFiles)
    assert_elements_of_type(
        report_relevant_files, ReportRelevantFiles, 1, lambda elem: elem.file_type == ReportRelevantFileType.SOURCES and elem.target.target_name == "CompB_docs"
    )


def test_variant_report_is_registered_for_the_manifest(create_executable_generator: ReportCMakeGenerator, execution_context: ExecutionContext, output_dir: Path) -> None:
    create_executable_generator.generate()

    assert execution_context.data_registry.find_data(PublishedFile) == [PublishedFile(PublishKind.REPORT, "Variant report", output_dir / "reports/index.html")]


def test_source_pages_are_grouped_under_a_sources_page(execution_context: ExecutionContext, output_dir: Path) -> None:
    configs = [ComponentConfig(name="CompB", path=Path("compB"), sources=["compB_source.cpp"])]
    execution_context.components = ComponentResolver(configs, ["CompB"], execution_context.spl_paths).selected_components  # type: ignore[misc]

    ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    entry = assert_element_of_type(
        execution_context.data_registry.find_data(ReportRelevantFiles), ReportRelevantFiles, lambda elem: elem.file_type == ReportRelevantFileType.SOURCES
    )
    assert [file.name for file in entry.files_to_be_included] == ["sources.md"]
    assert [file.name for file in entry.all_files] == ["compB_source.cpp.md"]
    assert entry.files_to_be_included[0].read_text() == "# Sources\n\n```{toctree}\n:maxdepth: 1\n\ncompB_source.cpp.md\n```\n"


def test_component_report_lists_the_registered_test_sources(tmp_path: Path, output_dir: Path) -> None:
    testing = [TestingBlockConfig(framework="gtest", sources=["test_gtest.cc"]), TestingBlockConfig(framework="tessy", sources=["test_tessy.c"])]
    configs = [ComponentConfig(name="CompA", path=Path("compA"), sources=["compA_source.cpp"], testing=testing)]
    execution_context = make_execution_context(tmp_path, configs)
    target = UserRequest(UserRequestScope.COMPONENT, component_name="CompA", target="gtest_test")
    junit_report = CMakeArtifactsLocator(output_dir, execution_context.spl_paths).get_component_build_dir("CompA").joinpath("CompA_junit.xml")
    test_result = TestResultFile(target=target, junit_report=junit_report, test_sources=execution_context.components[0].testing[0].sources, framework="gtest")
    execution_context.data_registry.insert(test_result, target.target_name)

    ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    entry = assert_element_of_type(
        execution_context.data_registry.find_data(ReportRelevantFiles), ReportRelevantFiles, lambda elem: elem.file_type == ReportRelevantFileType.SOURCES
    )
    assert [file.name for file in entry.all_files] == ["compA_source.cpp.md", "test_gtest.cc.md"]


def make_generator(execution_context: ExecutionContext, output_dir: Path, config: dict[str, Any] | None) -> ReportCMakeGenerator:
    return ReportCMakeGenerator(execution_context, output_dir, config)


def register_comp_a_test_result(execution_context: ExecutionContext, output_dir: Path) -> None:
    target = UserRequest(UserRequestScope.COMPONENT, component_name="CompA", target="gtest_test")
    junit_report = CMakeArtifactsLocator(output_dir, execution_context.spl_paths).get_component_build_dir("CompA").joinpath("CompA_junit.xml")
    test_result = TestResultFile(target=target, junit_report=junit_report, test_sources=execution_context.components[0].testing[0].sources, framework="gtest")
    execution_context.data_registry.insert(test_result, target.target_name)


def find_target(elements: list[Any], name: str) -> CMakeCustomTarget:
    return assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == name)


@pytest.mark.parametrize("config", [{"source_links": False}, {"resolvers": {"default": ["gcovr"]}}])
def test_source_links_off_writes_same_cmake(execution_context: ExecutionContext, output_dir: Path, config: dict[str, Any]) -> None:
    expected = "\n".join(str(element) for element in make_generator(execution_context, output_dir, None).generate())

    assert "\n".join(str(element) for element in make_generator(execution_context, output_dir, config).generate()) == expected


def test_source_links_on_adds_clanguru_flags(execution_context: ExecutionContext, output_dir: Path) -> None:
    register_comp_a_test_result(execution_context, output_dir)

    elements = make_generator(execution_context, output_dir, {"source_links": True}).generate()

    commands = [cmd for cmd in find_target(elements, "CompA_docs").commands if cmd.command == "clanguru"]
    assert len(commands) == 2
    for cmd in commands:
        arguments = [str(arg) for arg in cmd.arguments]
        assert "--source-links" in arguments
        assert arguments[arguments.index("--project-root") + 1] == str(CMakePath(execution_context.project_root_dir))


def test_source_links_without_resolvers_runs_no_resolver(execution_context: ExecutionContext, output_dir: Path) -> None:
    elements = make_generator(execution_context, output_dir, {"source_links": True}).generate()

    for name in ("CompA_report", "report"):
        assert not [cmd for cmd in find_target(elements, name).commands if "resolve_source_links" in [str(arg) for arg in cmd.arguments]]


@pytest.mark.parametrize(
    ("resolvers", "ci_system", "expected_strategies"),
    [
        ({"default": ["gcovr"], "local": ["gcovr", "vscode"]}, None, ["gcovr", "vscode"]),
        ({"default": ["gcovr"], "local": ["gcovr", "vscode"]}, CISystem.UNKNOWN, ["gcovr", "vscode"]),
        ({"default": ["gcovr"], "local": ["gcovr", "vscode"]}, CISystem.GITHUB_ACTIONS, ["gcovr"]),
        ({"default": ["gcovr"], "ci": ["vscode"]}, CISystem.JENKINS, ["vscode"]),
    ],
)
def test_resolver_profile(
    execution_context: ExecutionContext, output_dir: Path, resolvers: dict[str, list[str]], ci_system: CISystem | None, expected_strategies: list[str]
) -> None:
    if ci_system is not None:
        execution_context.data_registry.insert(CIContext(ci_system, False, None, None), "test")
    locator = CMakeArtifactsLocator(output_dir, execution_context.spl_paths)

    elements = make_generator(execution_context, output_dir, {"source_links": True, "resolvers": resolvers}).generate()

    for name, report_dir in (("CompA_report", locator.get_component_reports_dir("CompA")), ("report", locator.cmake_variant_reports_dir)):
        last = find_target(elements, name).commands[-1]
        assert last.command == "yanga_cmd"
        assert [str(arg) for arg in last.arguments] == [
            "resolve_source_links",
            "--report-dir",
            str(report_dir),
            "--project-root",
            str(CMakePath(execution_context.project_root_dir)),
            "--strategies",
            *expected_strategies,
        ]


def test_resolvers_need_default(execution_context: ExecutionContext, output_dir: Path) -> None:
    with pytest.raises(InvalidFieldValue) as exc_info:
        make_generator(execution_context, output_dir, {"resolvers": {"local": ["vscode"]}}).generate()
    # mashumaro wraps the nested MissingField in InvalidFieldValue
    assert isinstance(exc_info.value.__context__, MissingField)
    assert exc_info.value.__context__.field_name == "default"


@pytest.mark.parametrize(
    ("name", "expected_tags"),
    [
        ("CompA", [{"component", "CompA", "sources"}, {"component", "CompA", "docs"}]),
        ("IntegA", [{"integration", "IntegA", "sources"}, {"integration", "IntegA", "docs"}]),
        ("group", [{"container", "group", "docs"}]),
    ],
    ids=["unit", "integration", "container"],
)
def test_docs_and_sources_entries_are_tagged_with_level_component_and_kind(tmp_path: Path, output_dir: Path, name: str, expected_tags: list[set[str]]) -> None:
    docs = DocsConfig(sources=["index.md"])
    configs = [
        ComponentConfig(name="CompA", path=Path("compA"), sources=["a.c"], docs=docs),
        ComponentConfig(name="IntegA", path=Path("integ"), sources=["glue.c"], integrates=["CompA"], docs=docs),
        ComponentConfig(name="group", path=Path("group"), subcomponents=["CompC"], docs=docs),
        ComponentConfig(name="CompC", path=Path("compC"), sources=["c.c"]),
    ]
    execution_context = make_execution_context(tmp_path, configs, ["CompA", "IntegA", "group"])

    ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    assert [set(entry.tags) for entry in execution_context.data_registry.find_data(ReportRelevantFiles) if entry.target.component_name == name] == expected_tags


def register_pytest_test_result(tmp_path: Path, output_dir: Path, framework: str, test_source: str) -> tuple[ExecutionContext, CMakePath]:
    configs = [ComponentConfig(name="CompA", path=Path("compA"), sources=["compA.c"], testing=[TestingBlockConfig(framework=framework, sources=[test_source])])]
    execution_context = make_execution_context(tmp_path, configs)
    target = UserRequest(UserRequestScope.COMPONENT, component_name="CompA", target=f"{framework}_test")
    build_dir = CMakeArtifactsLocator(output_dir, execution_context.spl_paths).get_component_build_dir("CompA")
    test_result = TestResultFile(
        target=target, junit_report=build_dir.joinpath(f"CompA_{framework}_junit.xml"), test_sources=execution_context.components[0].testing[0].sources, framework=framework
    )
    execution_context.data_registry.insert(test_result, target.target_name)
    return execution_context, build_dir


def test_pytest_test_source_gets_an_autodoc_page(tmp_path: Path, output_dir: Path) -> None:
    execution_context, build_dir = register_pytest_test_result(tmp_path, output_dir, "pytest", "test/test_compA.py")

    elements = ReportCMakeGenerator(execution_context, output_dir).generate()

    page = build_dir.joinpath("test_compA.py.md").to_path()
    assert page.read_text() == "# test_compA.py\n\n```{eval-rst}\n.. automodule:: compA.test.test_compA\n   :members:\n```\n"
    entry = assert_element_of_type(
        execution_context.data_registry.find_data(ReportRelevantFiles), ReportRelevantFiles, lambda elem: elem.file_type == ReportRelevantFileType.SOURCES
    )
    assert entry.all_files == [build_dir.joinpath("compA.c.md").to_path(), page]
    source_files = [str(cmd.arguments[cmd.arguments.index("--source-file") + 1]) for cmd in find_target(elements, "CompA_docs").commands if cmd.command == "clanguru"]
    assert source_files == [(tmp_path / "compA/compA.c").as_posix()]


@pytest.mark.parametrize(("framework", "test_source", "has_pythonpath"), [("pytest", "test_compA.py", True), ("gtest", "test_compA.cc", False)])
def test_report_builds_get_the_pytest_folders_on_the_python_path(tmp_path: Path, output_dir: Path, framework: str, test_source: str, has_pythonpath: bool) -> None:
    execution_context, build_dir = register_pytest_test_result(tmp_path, output_dir, framework, test_source)

    elements = ReportCMakeGenerator(execution_context, output_dir).generate()

    separator = os.pathsep.replace(";", "$<SEMICOLON>")
    expected = [f"PYTHONPATH={tmp_path.as_posix()}{separator}{build_dir.to_path().as_posix()}"] if has_pythonpath else []
    for name in ("CompA_report", "report"):
        [sphinx_build] = [cmd for cmd in find_target(elements, name).commands if "sphinx-build" in [str(arg) for arg in cmd.arguments]]
        env_arguments = [str(arg).replace("${CMAKE_BUILD_DIR}", output_dir.as_posix()) for arg in sphinx_build.arguments]
        assert [arg for arg in env_arguments if arg.startswith("PYTHONPATH=")] == expected


def header_source_arguments(elements: list[Any], source_name: str) -> list[str]:
    [command] = [
        cmd
        for cmd in assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_docs").commands
        if Path(str(cmd.arguments[cmd.arguments.index("--source-file") + 1])).name == source_name
    ]
    return [Path(str(command.arguments[index + 1])).name for index, argument in enumerate(command.arguments) if argument == "--header-source"]


@pytest.mark.parametrize(
    ("sources", "expected_header_sources"),
    [
        (["compA.c", "compA.h"], ["compA.c"]),
        (["compA.c", "compA_io.cpp", "compA.h"], ["compA.c", "compA_io.cpp"]),
        (["compA.h"], []),
    ],
    ids=["one-source", "several-sources", "header-only"],
)
def test_header_gets_a_page_with_the_compile_options_of_the_component_sources(tmp_path: Path, output_dir: Path, sources: list[str], expected_header_sources: list[str]) -> None:
    configs = [ComponentConfig(name="CompA", path=Path("compA"), sources=sources)]
    execution_context = make_execution_context(tmp_path, configs)

    elements = ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    assert header_source_arguments(elements, "compA.h") == expected_header_sources
    for source in expected_header_sources:
        assert header_source_arguments(elements, source) == []
    entry = assert_element_of_type(
        execution_context.data_registry.find_data(ReportRelevantFiles), ReportRelevantFiles, lambda elem: elem.file_type == ReportRelevantFileType.SOURCES
    )
    assert "compA.h.md" in [file.name for file in entry.all_files]


def test_header_of_excluded_productive_code_gets_no_page(tmp_path: Path, output_dir: Path) -> None:
    configs = [ComponentConfig(name="CompA", path=Path("compA"), sources=["compA.c", "compA.h"], docs=DocsConfig(sources=["index.md"], exclude_productive_code=True))]
    execution_context = make_execution_context(tmp_path, configs)

    elements = ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    assert assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_docs").commands == []


def test_source_pages_keep_their_code_out_of_the_jinja_pass(tmp_path: Path, output_dir: Path) -> None:
    configs = [ComponentConfig(name="CompA", path=Path("compA"), sources=["compA.c", "compA.h"])]
    execution_context = make_execution_context(tmp_path, configs)

    elements = ReportCMakeGenerator(execution_context, output_dir).create_components_cmake_elements()

    commands = assert_element_of_type(elements, CMakeCustomTarget, lambda target: target.name == "CompA_docs").commands
    assert len(commands) == 2
    assert all("--jinja-raw-tags" in command.arguments for command in commands)

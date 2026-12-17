import textwrap
from pathlib import Path

import pytest

from yanga.cmake.cmake_backend import (
    CMakeAddExecutable,
    CMakeAddLibrary,
    CMakeAddSubdirectory,
    CMakeAddTargetCleanFiles,
    CMakeBuildEvent,
    CMakeCommand,
    CMakeCustomCommand,
    CMakeCustomTarget,
    CMakeEnableTesting,
    CMakeInclude,
    CMakeIncludeDirectories,
    CMakeListAppend,
    CMakeMinimumVersion,
    CMakePath,
    CMakeProject,
    CMakeTargetIncludeDirectories,
    CMakeTargetLinkLibraries,
    CMakeVariable,
    IncludeScope,
    LinkScope,
    cmake_directory_provider,
)
from yanga.cmake.generator import CMakeFile


def test_cmake_variable():
    cmake_variable = CMakeVariable("test_var", "test_value")
    assert cmake_variable.to_string() == "set(test_var test_value)"
    cmake_variable = CMakeVariable("gtest_force_shared_crt", "ON", True, "BOOL", "", True)
    assert cmake_variable.to_string() == 'set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)'


def test_cmake_executable():
    cmake_executable = CMakeAddExecutable(
        "test_executable",
        [CMakePath(Path(source)) for source in ["test1.cpp", "test2.cpp"]],
        ["GTest::gtest_main"],
        [
            "-ggdb",  # Include detailed debug information to be able to debug the executable.
            "--coverage",  # Enable coverage tracking information to be generated.
        ],
        ["--coverage"],  # Enable coverage analysis.
    )
    assert cmake_executable.to_string() == (
        "add_executable(test_executable test1.cpp test2.cpp)\n"
        "target_link_libraries(test_executable GTest::gtest_main)\n"
        "target_compile_options(test_executable PRIVATE -ggdb --coverage)\n"
        "target_link_options(test_executable PRIVATE --coverage)"
    )


# Let's extend the tests to cover all features of the provided CMake classes.


def test_cmake_library():
    files = [Path("lib1.cpp"), Path("lib2.cpp")]
    cmake_library = CMakeAddLibrary("test", files)
    assert cmake_library.to_string() == "add_library(test_lib OBJECT lib1.cpp lib2.cpp)"


def test_cmake_interface_library():
    cmake_library = CMakeAddLibrary("header_only")
    assert cmake_library.to_string() == "add_library(header_only_lib INTERFACE )"


def test_interface_library_gets_no_compile_options() -> None:
    cmake_library = CMakeAddLibrary("header_only", compile_options=["-ggdb", "--coverage"])
    assert cmake_library.to_string() == "add_library(header_only_lib INTERFACE )"


def test_cmake_library_with_compile_options():
    files = [Path("lib1.cpp"), Path("lib2.cpp")]
    compile_options = ["-ggdb", "--coverage"]
    cmake_library = CMakeAddLibrary("test", files, compile_options=compile_options)
    expected = "add_library(test_lib OBJECT lib1.cpp lib2.cpp)\ntarget_compile_options(test_lib PRIVATE -ggdb --coverage)"
    assert cmake_library.to_string() == expected


def test_cmake_object_library():
    files = [Path("obj1.cpp"), Path("obj2.cpp")]
    cmake_object_library = CMakeAddLibrary("obj", files)
    assert cmake_object_library.to_string() == "add_library(obj_lib OBJECT obj1.cpp obj2.cpp)"


def test_cmake_object_library_with_compile_options():
    files = [Path("obj1.cpp"), Path("obj2.cpp")]
    compile_options = ["-O2", "-Wall"]
    cmake_object_library = CMakeAddLibrary("obj", files, compile_options=compile_options)
    expected = "add_library(obj_lib OBJECT obj1.cpp obj2.cpp)\ntarget_compile_options(obj_lib PRIVATE -O2 -Wall)"
    assert cmake_object_library.to_string() == expected


def test_cmake_path():
    path = Path("/usr/local/test")
    cmake_path = CMakePath(path)
    assert str(cmake_path) == "/usr/local/test"
    cmake_path_with_variable = CMakePath(path, "TEST_PATH")
    assert str(cmake_path_with_variable) == "${TEST_PATH}"
    cmake_path_joined = cmake_path_with_variable.joinpath("include")
    assert str(cmake_path_joined) == "${TEST_PATH}/include"
    # Use joinpath multiple times
    assert cmake_path_joined.joinpath("comp").to_path() == path / "include" / "comp"
    # Create file with suffix
    assert CMakePath(Path("some/file.txt")).with_suffix(".md").to_path() == Path("some/file.md")


def test_cmake_include():
    cmake_include = CMakeInclude("TestInclude.cmake")
    assert cmake_include.to_string() == "include(TestInclude.cmake)"
    cmake_include_path = CMakeInclude(CMakePath(Path("root/path"), "INCLUDE_PATH", Path("extra/dir")))
    assert cmake_include_path.to_string() == "include(${INCLUDE_PATH}/extra/dir)"
    assert isinstance(cmake_include_path.path, CMakePath)
    assert cmake_include_path.path.to_path() == Path("root/path/extra/dir")


def test_cmake_include_directories():
    paths = [CMakePath(Path("/include/dir1")), CMakePath(Path("/include/dir2"))]
    cmake_include_directories = CMakeIncludeDirectories(paths)
    assert cmake_include_directories.to_string() == "include_directories(\n    /include/dir1\n    /include/dir2\n)"


def test_cmake_add_subdirectory():
    source_dir = CMakePath(Path("src"))
    cmake_add_subdirectory = CMakeAddSubdirectory(source_dir)
    assert cmake_add_subdirectory.to_string() == "add_subdirectory(src)"


def test_cmake_custom_command():
    outputs = [CMakePath(Path("output1")), CMakePath(Path("output2"))]
    depends: list[str | CMakePath] = ["input1", "input2"]
    commands = [CMakeCommand("my_command", ["arg1", "arg2"])]
    cmake_custom_command = CMakeCustomCommand("Generate outputs", outputs=outputs, depends=depends, commands=commands)
    expected_string = "# Generate outputs\nadd_custom_command(\n    OUTPUT output1 output2\n    DEPENDS input1 input2\n    COMMAND my_command arg1 arg2\n)"
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_with_working_directory():
    outputs = [CMakePath(Path("output.txt"))]
    depends: list[str | CMakePath] = ["input.txt"]
    commands = [CMakeCommand("process", ["input.txt", "output.txt"])]
    working_dir = CMakePath(Path("/work/dir"))
    cmake_custom_command = CMakeCustomCommand("Process with working dir", outputs=outputs, depends=depends, commands=commands, working_directory=working_dir)
    expected_string = (
        "# Process with working dir\n"
        "add_custom_command(\n"
        "    OUTPUT output.txt\n"
        "    DEPENDS input.txt\n"
        "    COMMAND process input.txt output.txt\n"
        "    WORKING_DIRECTORY /work/dir\n"
        ")"
    )
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_with_build_event():
    commands = [CMakeCommand("prebuild_script", [])]
    cmake_custom_command = CMakeCustomCommand("Pre-build step", commands=commands, build_event=CMakeBuildEvent.PRE_BUILD, target="my_target")
    expected_string = "# Pre-build step\nadd_custom_command(\n    TARGET my_target\n    PRE_BUILD\n    COMMAND prebuild_script\n)"
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_with_byproducts():
    outputs = [CMakePath(Path("main_output.txt"))]
    depends: list[str | CMakePath] = ["input.txt"]
    commands = [CMakeCommand("generator", ["input.txt"])]
    byproducts = [CMakePath(Path("side_effect1.log")), CMakePath(Path("side_effect2.log"))]
    cmake_custom_command = CMakeCustomCommand("Generate with byproducts", outputs=outputs, depends=depends, commands=commands, byproducts=byproducts)
    expected_string = (
        "# Generate with byproducts\n"
        "add_custom_command(\n"
        "    OUTPUT main_output.txt\n"
        "    DEPENDS input.txt\n"
        "    COMMAND generator input.txt\n"
        "    BYPRODUCTS side_effect1.log side_effect2.log\n"
        ")"
    )
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_with_all_optional_parameters():
    commands = [CMakeCommand("complex_process", ["input.txt", "output.txt"])]
    working_dir = CMakePath(Path("/build/dir"))
    byproducts = [CMakePath(Path("temp.log"))]
    cmake_custom_command = CMakeCustomCommand(
        "Complex command",
        commands=commands,
        working_directory=working_dir,
        build_event=CMakeBuildEvent.POST_BUILD,
        byproducts=byproducts,
        target="my_target",
    )
    expected_string = (
        "# Complex command\n"
        "add_custom_command(\n"
        "    TARGET my_target\n"
        "    POST_BUILD\n"
        "    COMMAND complex_process input.txt output.txt\n"
        "    BYPRODUCTS temp.log\n"
        "    WORKING_DIRECTORY /build/dir\n"
        ")"
    )
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_output_form_with_options():
    outputs = [CMakePath(Path("output.txt"))]
    depends: list[str | CMakePath] = ["input.txt"]
    commands = [CMakeCommand("generate", ["input.txt", "output.txt"])]
    working_dir = CMakePath(Path("/build/dir"))
    byproducts = [CMakePath(Path("temp.log"))]
    cmake_custom_command = CMakeCustomCommand("Output-based command", outputs=outputs, depends=depends, commands=commands, working_directory=working_dir, byproducts=byproducts)
    expected_string = (
        "# Output-based command\n"
        "add_custom_command(\n"
        "    OUTPUT output.txt\n"
        "    DEPENDS input.txt\n"
        "    COMMAND generate input.txt output.txt\n"
        "    BYPRODUCTS temp.log\n"
        "    WORKING_DIRECTORY /build/dir\n"
        ")"
    )
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_command_build_event_without_target():
    outputs = [CMakePath(Path("output.txt"))]
    depends: list[str | CMakePath] = ["input.txt"]
    commands = [CMakeCommand("process", [])]
    cmake_custom_command = CMakeCustomCommand(
        "Build event without target",
        outputs=outputs,
        depends=depends,
        commands=commands,
        build_event=CMakeBuildEvent.PRE_BUILD,
        command_expand_lists=True,
    )
    # Should fall back to OUTPUT form when no target is specified
    expected_string = textwrap.dedent("""\
        # Build event without target
        add_custom_command(
            PRE_BUILD
            OUTPUT output.txt
            DEPENDS input.txt
            COMMAND process
            COMMAND_EXPAND_LISTS
        )""")
    assert cmake_custom_command.to_string() == expected_string


def test_cmake_custom_target():
    commands = [CMakeCommand("my_target_command", ["arg1", "arg2"])]
    cmake_custom_target = CMakeCustomTarget("my_custom_target", "Build custom target", commands, ["depend1"], True, [CMakePath(Path("output1.txt"))])
    expected_string = "# Build custom target\nadd_custom_target(my_custom_target ALL\n    COMMAND my_target_command arg1 arg2\n    DEPENDS depend1\n    BYPRODUCTS output1.txt\n)"
    assert cmake_custom_target.to_string() == expected_string


def test_cmake_file():
    cmake_file = CMakeFile(Path("CMakeLists.txt"))
    cmake_file.append(CMakeProject("TestProject"))
    cmake_file.append(CMakeMinimumVersion("3.15"))
    expected_string = "project(TestProject)\ncmake_minimum_required(VERSION 3.15)"
    assert cmake_file.to_string() == expected_string


def test_cmake_list_append():
    cmake_list_append = CMakeListAppend("MY_LIST", ["value1", "value2"])
    assert cmake_list_append.to_string() == "list(APPEND MY_LIST value1 value2)"


def test_cmake_enable_testing():
    cmake_enable_testing = CMakeEnableTesting()
    assert cmake_enable_testing.to_string() == "enable_testing()"


def test_cmake_add_target_clean_files():
    elem = CMakeAddTargetCleanFiles("my_target", [CMakePath(Path("dir/one")), "dir/two"])
    assert elem.to_string() == "set_property(TARGET my_target APPEND PROPERTY ADDITIONAL_CLEAN_FILES dir/one dir/two)"


def test_cmake_add_target_clean_files_empty():
    assert CMakeAddTargetCleanFiles("my_target", []).to_string() == ""


def test_cmake_directory_provider_emits_make_directory_and_touch_with_stamp_output():
    provider = cmake_directory_provider(CMakePath(Path("dst")))

    assert str(provider.stamp) == "dst/.yanga.stamp"
    assert provider.command.outputs == [provider.stamp]
    commands = provider.command.commands
    assert len(commands) == 2
    assert commands[0].arguments[:2] == ["-E", "make_directory"]
    assert str(commands[0].arguments[-1]) == "dst"
    assert commands[1].arguments[:2] == ["-E", "touch"]
    assert str(commands[1].arguments[-1]) == "dst/.yanga.stamp"


def test_cmake_target_include_directories():
    paths = [CMakePath(Path("/include/dir1")), CMakePath(Path("/include/dir2"))]
    target_include_dirs = CMakeTargetIncludeDirectories("my_target", paths, IncludeScope.PRIVATE)
    assert target_include_dirs.to_string() == "target_include_directories(my_target PRIVATE /include/dir1 /include/dir2)"

    # Test with INTERFACE visibility
    interface_include_dirs = CMakeTargetIncludeDirectories("my_interface", paths, IncludeScope.INTERFACE)
    assert interface_include_dirs.to_string() == "target_include_directories(my_interface INTERFACE /include/dir1 /include/dir2)"

    # Test with empty paths
    empty_include_dirs = CMakeTargetIncludeDirectories("my_target", [], IncludeScope.PRIVATE)
    assert empty_include_dirs.to_string() == ""


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        (None, "target_link_libraries(app rte spled)"),
        (LinkScope.PRIVATE, "target_link_libraries(app PRIVATE rte spled)"),
    ],
)
def test_target_link_libraries(scope: LinkScope | None, expected: str) -> None:
    assert CMakeTargetLinkLibraries("app", ["rte", "spled"], scope=scope).to_string() == expected

import datetime
from typing import Any

from yanga_core.docs.sphinx import SphinxConfig

day = datetime.date.today()

copyright = f"{day.year} our team"
version = f"{day.year}.{day.month}.{day.day}"
release = f"{day}"

exclude_patterns = [
    ".venv",
    ".git",
]

html_context: dict[str, Any] = {
    "env": {
        # Add current execution time in UTC
        "timestamp": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M:%S %Z")
    }
}

include_patterns = [
    "index.md",
    "docs/components.md",
    "docs/integrations.md",
    "docs/verification_results.md",
    "docs/traceability.md",
    "docs/variants.md",
]

report_config = SphinxConfig()
report_data = report_config.report_data
if report_data and report_data.has_variant_aggregated_scope:
    # The variant aggregated report has its own two pages and reads its trace items from the merged file of all builds.
    html_context["variant"] = report_data.variant_name
    include_patterns = ["docs/aggregated/**"]
    if merged := report_data.files("trace-items"):
        # needimport reads a path that starts with "/" from the source folder, which is the project folder.
        needs_import_keys = {"merged": merged[0]}
    else:
        # Nothing was merged, so the page that imports the merged file is left out.
        exclude_patterns.append("docs/aggregated/trace_items.md")
else:
    exclude_patterns.append("docs/aggregated/**")
    # The findings belong to one build, so the SPL report has no Traceability Report page.
    # The page about the variants is only in the SPL report.
    if report_data:
        exclude_patterns.append("docs/traceability.md" if report_data.has_spl_scope else "docs/variants.md")
        # The Integrations page is only in the variant report.
        if report_data.has_component_scope or report_data.has_spl_scope:
            exclude_patterns.append("docs/integrations.md")
        # The Containers page is built only when a container has entries of its own.
        if report_data.files("container"):
            include_patterns.append("docs/containers.md")
    html_context.update(report_config.html_context)
    include_patterns.extend(report_config.include_patterns)

project = report_config.project

html_title = f"{project} {release}"
html_show_sourcelink = True

extensions = []
extensions.append("sphinx_design")
extensions.append("sphinx_rtd_size")
sphinx_rtd_size_width = "90%"
extensions.append("myst_parser")
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "html_admonition",
    "html_image",
]
extensions.append("sphinx_copybutton")
extensions.append("sphinx_needs")
extensions.append("sphinx_test_reports")
# The Traceability Report page (the findings of the schema rules below) and the trace graph.
extensions.append("sphinx_needs_trace")

# Every report build writes needs.json.
needs_build_json = True

# The kinds of work products the hello project traces.
needs_types = [
    {"directive": "spec", "title": "Specification", "prefix": "S_", "color": "#FEDCD2", "style": "node"},
    {"directive": "impl", "title": "Implementation", "prefix": "I_", "color": "#DF744A", "style": "node"},
    {"directive": "test", "title": "Test Case", "prefix": "T_", "color": "#DCB239", "style": "node"},
]

needs_links = {
    # sphinx-test-reports links a test result to its suite and its file with the default link type.
    "links": {"incoming": "contains", "outgoing": "is part of"},
    # An implementation to the specification it implements.
    "implements": {"incoming": "is implemented by", "outgoing": "implements"},
    # A test to the specification it tests.
    "tests": {"incoming": "is tested by", "outgoing": "tests"},
    # A test to its test results.
    # A test titled `Suite.Case` (clanguru's `{{ gtest.test }}`) links every gtest result of that test.
    # The rule drops the `Prefix/` of a parametrized suite and the `/N` of each instance.
    "results": {
        "incoming": "is resulted from",
        "outgoing": "results",
        "default": (
            "[[links_from_filter(\"type == 'testcase'"
            " and current_need['title'].split('.')[0] in classname.split('/')"
            " and case.split('/')[0] == current_need['title'].split('.')[1]\")]]"
        ),
    },
}

# The traceability rules. Their findings are written to schema_violations.json and shown on the
# Traceability Report page; they never fail the build, because yanga builds without `-W`.
SPEC = {"local": {"properties": {"type": {"const": "spec"}}}}
TEST = {"local": {"properties": {"type": {"const": "test"}}}}
IMPL = {"local": {"properties": {"type": {"const": "impl"}}}}

needs_schema_definitions = {
    "schemas": [
        {
            # A typo in the title or a test that did not run leaves a test without a result.
            "id": "test-results-required",
            "select": {"properties": {"type": {"const": "test"}}},
            "validate": {"local": {"properties": {"results": {"minItems": 1}}, "required": ["results"]}},
        },
        {
            "id": "test-traces-to-spec",
            "select": {"properties": {"type": {"const": "test"}}},
            "validate": {"network": {"tests": {"items": SPEC, "contains": SPEC, "minContains": 1}}},
        },
        {
            "id": "impl-traces-to-spec",
            "select": {"properties": {"type": {"const": "impl"}}},
            "validate": {"network": {"implements": {"items": SPEC, "contains": SPEC, "minContains": 1}}},
        },
        {
            "id": "spec-is-tested",
            "severity": "warning",
            "select": {"properties": {"type": {"const": "spec"}}},
            "validate": {"network_back": {"tests": {"contains": TEST, "minContains": 1}}},
        },
        {
            "id": "spec-is-implemented",
            "severity": "warning",
            "select": {"properties": {"type": {"const": "spec"}}},
            "validate": {"network_back": {"implements": {"contains": IMPL, "minContains": 1}}},
        },
    ]
}

html_theme = "sphinx_rtd_theme"
html_show_sourcelink = True
html_theme_options = {
    "canonical_url": "",
    "analytics_id": "",
    "display_version": True,
    "prev_next_buttons_location": "bottom",
    "style_external_links": True,
    "logo_only": False,
    # Toc options
    "collapse_navigation": True,
    "sticky_navigation": True,
    "navigation_depth": 6,
    "includehidden": True,
    "titles_only": False,
}

# The suffix of source filenames.
source_suffix = [
    ".md",
    ".rst",
]


def setup(app):  # type: ignore
    app.connect("source-read", report_config.render_with_jinja)

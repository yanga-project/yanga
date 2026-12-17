{% if report_data.has_component_scope %}

# Software Component Report - {{ report_data.component_name }}

**Variant:** {{ report_data.variant_name }}</br>
**Component:** {{ report_data.component_name }}</br>
**Platform:** {{ report_data.platform_name }}</br>
**Timestamp:** {{ env.timestamp }}

{{ report_data.create_component_myst_toc(report_data.component_name) }}

```{toctree}
:maxdepth: 1

/docs/traceability
```

{% elif report_data.has_spl_scope %}

# {{ report_data.project_name }} - Product Line Report

**Timestamp:** {{ env.timestamp }}

```{toctree}
:maxdepth: 1
:caption: Contents

{% for file in report_data.get_variant_files_list() %}
{{ file }}
{% endfor %}
/docs/variants

```

{% else %}

# Variant Report

**Variant:** {{ report_data.variant_name }}</br>
**Platform:** {{ report_data.platform_name }}</br>
**Timestamp:** {{ env.timestamp }}


```{toctree}
:maxdepth: 3
:caption: Contents

/docs/components
{% if report_data.files("container") %}
/docs/containers
{% endif %}
/docs/integrations
{% for file in report_data.files("variant", "configuration") %}
{{ file }}
{% endfor %}
{% if report_data.files("merged") or report_data.files("variant", "test") or report_data.files("variant", "coverage") or report_data.files("overall") %}
/docs/verification_results
{% endif %}
/docs/traceability
{% for file in report_data.untagged() %}
{{ file }}
{% endfor %}

```

{% endif %}

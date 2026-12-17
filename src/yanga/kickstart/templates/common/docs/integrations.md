# Integrations
{% if not report_data.files("integration") %}

This variant has no integration components on this platform.
{% endif %}

{% for component in report_data.components | sort(attribute="path") %}
{% set files = report_data.files("integration", component.name) %}
{% if files %}

## {{ component.path or component.name }}

```{toctree}
:maxdepth: 1

{% for file in files %}
{{ file }}
{% endfor %}

```

{% endif %}
{% endfor %}

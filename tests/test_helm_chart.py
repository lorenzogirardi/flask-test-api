"""Tests for the Helm chart options added for the izanagi deployment.

The chart lives in the repository as plain text; these tests pin the template
wiring and the chart values without requiring a helm binary or a cluster.
"""

from pathlib import Path

CHART = Path(__file__).resolve().parents[1] / "helm" / "pytbak"
VALUES = CHART / "values.yaml"
VALUES_IZANAGI = CHART / "values-izanagi.yaml"
DEPLOYMENT = CHART / "templates" / "deployment.yaml"
EXTRA_OBJECTS = CHART / "templates" / "extra-objects.yaml"


def _lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


def _assert_sequence(lines, sequence, where):
    for start in range(len(lines) - len(sequence) + 1):
        if lines[start:start + len(sequence)] == sequence:
            return start
    raise AssertionError(f"{where}: {sequence!r} not found")


def _index_after(lines, prefix, start=0):
    for index in range(start, len(lines)):
        if lines[index].startswith(prefix):
            return index
    raise AssertionError(f"no line starting with {prefix!r} after line {start}")


def test_default_values_keep_the_previous_pod_behaviour():
    values = _lines(VALUES)
    _assert_sequence(values, ["podLabels: {}", "podAnnotations: {}"], "values.yaml")
    _assert_sequence(values, ["datadog:", "autodiscovery: true"], "values.yaml")
    _assert_sequence(
        values,
        [
            "podSecurityContext:",
            "runAsNonRoot: true",
            "runAsUser: 10001",
            "runAsGroup: 10001",
            "fsGroup: 10001",
        ],
        "values.yaml",
    )
    _assert_sequence(values, ["extraContainers: []"], "values.yaml")


def test_pod_labels_are_added_next_to_the_selector_labels():
    deployment = _lines(DEPLOYMENT)
    _assert_sequence(
        deployment,
        [
            '{{- include "pytbak.selectorLabels" . | nindent 8 }}',
            "{{- with .Values.podLabels }}",
            "{{- toYaml . | nindent 8 }}",
            "{{- end }}",
        ],
        "deployment.yaml pod labels",
    )


def test_pod_annotations_are_added_without_replacing_the_checksums():
    deployment = _lines(DEPLOYMENT)
    checksum_config = _index_after(deployment, "checksum/config:")
    checksum_secret = _index_after(deployment, "checksum/secret:", checksum_config)
    pod_annotations = _index_after(
        deployment, "{{- with .Values.podAnnotations }}", checksum_secret
    )
    _assert_sequence(
        deployment,
        ["{{- with .Values.podAnnotations }}", "{{- toYaml . | nindent 8 }}", "{{- end }}"],
        "deployment.yaml pod annotations",
    )
    assert checksum_config < checksum_secret < pod_annotations


def test_datadog_annotation_is_gated_by_autodiscovery():
    deployment = _lines(DEPLOYMENT)
    checksum_secret = _index_after(deployment, "checksum/secret:")
    guard = _index_after(
        deployment, "{{- if .Values.datadog.autodiscovery }}", checksum_secret
    )
    annotation = _index_after(
        deployment, "ad.datadoghq.com/{{ .Chart.Name }}.checks: |", guard
    )
    end = _index_after(deployment, "{{- end }}", annotation)
    pod_annotations = _index_after(
        deployment, "{{- with .Values.podAnnotations }}", end
    )
    assert checksum_secret < guard < annotation < end < pod_annotations


def test_pod_security_context_is_taken_from_the_chart_values():
    deployment = _lines(DEPLOYMENT)
    _assert_sequence(
        deployment,
        ["securityContext:", "{{- toYaml .Values.podSecurityContext | nindent 8 }}"],
        "deployment.yaml securityContext",
    )


def test_extra_containers_are_rendered_as_sibling_containers():
    deployment = _lines(DEPLOYMENT)
    containers = _index_after(deployment, "containers:")
    volume_mounts = _index_after(deployment, "volumeMounts:", containers)
    extra = _index_after(deployment, "{{- with .Values.extraContainers }}", volume_mounts)
    to_yaml = _index_after(deployment, "{{- toYaml . | nindent 8 }}", extra)
    end = _index_after(deployment, "{{- end }}", to_yaml)
    volumes = _index_after(deployment, "volumes:", end)
    assert containers < volume_mounts < extra < to_yaml < end < volumes


def test_izanagi_values_reproduce_the_live_pod():
    values = _lines(VALUES_IZANAGI)
    _assert_sequence(
        values,
        [
            "podLabels:",
            "app: pytbak",
            "tags.datadoghq.com/env: home-izanagi",
            "tags.datadoghq.com/service: pytbak",
            "tags.datadoghq.com/version: v2",
            "podAnnotations:",
            'admission.datadoghq.com/enabled: "false"',
            'prometheus.io/scrape: "true"',
            "prometheus.io/path: /metrics",
            'prometheus.io/port: "8000"',
            "datadog:",
        ],
        "values-izanagi.yaml pod metadata",
    )
    datadog = _index_after(values, "datadog:")
    autodiscovery = _index_after(values, "autodiscovery: false", datadog)

    pod_security = _index_after(values, "podSecurityContext:")
    run_as_non_root = _index_after(values, "runAsNonRoot: null", pod_security)
    _assert_sequence(
        values,
        ["runAsUser: 10001", "runAsGroup: 10001", "fsGroup: 10001"],
        "values-izanagi.yaml pod securityContext",
    )

    extra = _index_after(values, "extraContainers:")
    _assert_sequence(
        values,
        ["extraContainers:", "- name: nstats", "image: lgirardi/nstats:1.0"],
        "values-izanagi.yaml extra containers",
    )

    assert datadog < autodiscovery < pod_security < run_as_non_root < extra


def test_izanagi_values_override_the_app_defaults():
    values = _lines(VALUES_IZANAGI)
    app_env = _index_after(values, "APP_ENV: development")
    ssrf = _index_after(values, 'SSRF_PROTECTION_ENABLED: "false"', app_env)
    debug = _index_after(values, 'DEBUG_ENDPOINTS_ENABLED: "true"', ssrf)
    assert app_env < ssrf < debug


def test_izanagi_values_define_common_annotations_and_extra_objects():
    values = _lines(VALUES_IZANAGI)
    common = _index_after(values, "commonAnnotations:")
    sync_option = _index_after(
        values, "argocd.argoproj.io/sync-options: Delete=false", common
    )
    extra = _index_after(values, "extraObjects:", sync_option)
    assert common < sync_option < extra
    text = VALUES_IZANAGI.read_text(encoding="utf-8")
    for kind in ("IngressRoute", "ScaledObject", "CiliumNetworkPolicy"):
        assert kind in text


def test_extra_objects_template_ranges_and_renders_through_tpl():
    extra_objects = _lines(EXTRA_OBJECTS)
    range_index = _index_after(extra_objects, "{{- range .Values.extraObjects }}")
    tpl_index = _index_after(extra_objects, "{{ tpl (toYaml .) $ }}", range_index)
    end_index = _index_after(extra_objects, "{{- end }}", tpl_index)
    assert range_index < tpl_index < end_index

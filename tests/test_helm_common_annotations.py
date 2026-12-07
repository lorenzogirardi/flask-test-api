"""Text-based tests for the `commonAnnotations` / `extraObjects` wiring.

The chart lives in the repository as plain text; these tests pin the template
and values wiring without requiring a helm binary or a cluster. They live in
their own file so tests/test_helm_chart.py stays untouched.
"""

from pathlib import Path

CHART = Path(__file__).resolve().parents[1] / "helm" / "pytbak"
VALUES = CHART / "values.yaml"
VALUES_IZANAGI = CHART / "values-izanagi.yaml"
INGRESS = CHART / "templates" / "ingress.yaml"
EXTRA_OBJECTS = CHART / "templates" / "extra-objects.yaml"


def _lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


def _index_after(lines, prefix, start=0):
    for index in range(start, len(lines)):
        if lines[index].startswith(prefix):
            return index
    raise AssertionError(f"no line starting with {prefix!r} after line {start}")


def test_common_annotations_are_merged_into_the_ingress_metadata():
    ingress = _lines(INGRESS)
    labels = _index_after(ingress, '{{- include "pytbak.labels" . | nindent 4 }}')
    guard = _index_after(
        ingress,
        "{{- if or .Values.ingress.annotations .Values.commonAnnotations }}",
        labels,
    )
    annotations = _index_after(ingress, "annotations:", guard)
    ingress_with = _index_after(
        ingress, "{{- with .Values.ingress.annotations }}", annotations
    )
    ingress_yaml = _index_after(ingress, "{{- toYaml . | nindent 4 }}", ingress_with)
    ingress_end = _index_after(ingress, "{{- end }}", ingress_yaml)
    common_with = _index_after(
        ingress, "{{- with .Values.commonAnnotations }}", ingress_end
    )
    common_yaml = _index_after(ingress, "{{- toYaml . | nindent 4 }}", common_with)
    common_end = _index_after(ingress, "{{- end }}", common_yaml)
    guard_end = _index_after(ingress, "{{- end }}", common_end + 1)
    spec = _index_after(ingress, "spec:", guard_end)
    assert (
        labels
        < guard
        < annotations
        < ingress_with
        < ingress_yaml
        < ingress_end
        < common_with
        < common_yaml
        < common_end
        < guard_end
        < spec
    )


def test_ingress_metadata_declares_the_annotations_key_only_once():
    ingress = _lines(INGRESS)
    assert [line for line in ingress if line == "annotations:"] == ["annotations:"]


def test_values_yaml_defines_the_new_options():
    text = VALUES.read_text(encoding="utf-8")
    assert "commonAnnotations:" in text
    assert "extraObjects:" in text


def test_izanagi_values_use_the_new_options():
    text = VALUES_IZANAGI.read_text(encoding="utf-8")
    assert "commonAnnotations:" in text
    assert "argocd.argoproj.io/sync-options" in text
    assert "Delete=false" in text
    assert "extraObjects:" in text
    for kind in ("IngressRoute", "ScaledObject", "CiliumNetworkPolicy"):
        assert kind in text


def test_extra_objects_are_rendered_through_tpl():
    text = EXTRA_OBJECTS.read_text(encoding="utf-8")
    assert ".Values.extraObjects" in text
    assert "tpl (toYaml .) $" in text

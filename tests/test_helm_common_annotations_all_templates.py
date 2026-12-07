"""Every object template must carry the `commonAnnotations` metadata block.

The chart is plain text in the repository; these tests pin the template wiring
without a helm binary. tests/test_helm_common_annotations.py covers the
ingress.yaml merge and the values / extra-objects wiring; this file covers the
eight templates that received the identical block from the change.
"""

from pathlib import Path

CHART = Path(__file__).resolve().parents[1] / "helm" / "pytbak"
TEMPLATES = CHART / "templates"

OBJECT_TEMPLATES = (
    "configmap.yaml",
    "deployment.yaml",
    "hpa.yaml",
    "networkpolicy.yaml",
    "pdb.yaml",
    "secret.yaml",
    "service.yaml",
    "servicemonitor.yaml",
)

BLOCK = [
    "{{- with .Values.commonAnnotations }}",
    "annotations:",
    "{{- toYaml . | nindent 4 }}",
    "{{- end }}",
]


def _stripped_lines(name):
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines()]


def _index(lines, predicate):
    for index, line in enumerate(lines):
        if predicate(line):
            return index
    return -1


def test_each_object_template_has_the_common_annotations_block_after_its_name():
    for name in OBJECT_TEMPLATES:
        lines = _stripped_lines(name)
        name_index = _index(lines, lambda line: line.startswith("name: {{ include"))
        assert name_index != -1, name
        block_index = _index(lines, lambda line: line == BLOCK[0])
        assert block_index != -1, name
        assert block_index > name_index, name
        assert lines[block_index : block_index + len(BLOCK)] == BLOCK, name


def test_each_object_template_declares_the_common_annotations_block_once():
    for name in OBJECT_TEMPLATES:
        lines = _stripped_lines(name)
        assert lines.count(BLOCK[0]) == 1, name


def test_values_yaml_ships_empty_defaults_for_the_new_options():
    text = (CHART / "values.yaml").read_text(encoding="utf-8")
    assert "commonAnnotations: {}" in text
    assert "extraObjects: []" in text

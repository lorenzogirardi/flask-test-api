"""Wiring tests for the revisionHistoryLimit chart value."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CHART_DIR = REPO_ROOT / "helm" / "pytbak"
DEPLOYMENT_TEMPLATE = CHART_DIR / "templates" / "deployment.yaml"
VALUES = CHART_DIR / "values.yaml"
VALUES_IZANAGI = CHART_DIR / "values-izanagi.yaml"


def _stripped_lines(path):
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


def test_deployment_renders_revision_history_limit_between_spec_and_replica_guard():
    text = DEPLOYMENT_TEMPLATE.read_text(encoding="utf-8")

    assert "\nspec:\n" in text
    spec_index = text.index("\nspec:\n")
    with_index = text.index("{{- with .Values.revisionHistoryLimit }}")
    limit_index = text.index("revisionHistoryLimit: {{ . }}", with_index)
    end_index = text.index("{{- end }}", limit_index)
    guard_index = text.index("{{- if not .Values.autoscaling.enabled }}")

    assert spec_index < with_index < limit_index < end_index < guard_index


def test_default_values_declare_an_empty_revision_history_limit():
    lines = _stripped_lines(VALUES)

    assert 'revisionHistoryLimit: ""' in lines
    assert not any(
        line.startswith("revisionHistoryLimit:") and line != 'revisionHistoryLimit: ""'
        for line in lines
    )


def test_izanagi_values_limit_the_revision_history_to_three():
    lines = _stripped_lines(VALUES_IZANAGI)

    assert "revisionHistoryLimit: 3" in lines

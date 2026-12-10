"""The docker/ legacy Flask image must install the pinned ddtrace from its own requirements file.

The docker/ service is a separate dependency set from the FastAPI v2 app (root requirements.txt),
so the SBOM produced for the built v2 image never lists ddtrace. The ddtrace bump is only
meaningful if the docker/ image build actually installs from docker/requirements.txt; these tests
fix that path so it cannot silently drift away from the pin.
"""

from pathlib import Path

DOCKER_DIR = Path(__file__).resolve().parents[1] / "docker"
REQUIREMENTS = DOCKER_DIR / "requirements.txt"
DOCKERFILE = DOCKER_DIR / "Dockerfile"

PINNED_DDTRACE = "ddtrace==4.17.3"


def _requirement_lines() -> list[str]:
    return [
        line.strip()
        for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def test_ddtrace_is_pinned_to_the_renovated_version() -> None:
    assert PINNED_DDTRACE in _requirement_lines()


def test_ddtrace_is_pinned_exactly_once() -> None:
    pins = [line for line in _requirement_lines() if line.startswith("ddtrace")]
    assert pins == [PINNED_DDTRACE], pins


def test_dockerfile_installs_the_pinned_requirements() -> None:
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert "COPY --chown=${US}:${GP} requirements.txt ." in text
    assert "RUN pip install --no-cache-dir -r requirements.txt" in text

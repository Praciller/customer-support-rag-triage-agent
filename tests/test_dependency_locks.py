"""CI and Docker must install the same hash-locked production dependencies."""

import re
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
PRODUCTION = "requirements.production.lock"
DEV = "requirements.dev.lock"
SOURCES = {PRODUCTION: "requirements.production.txt", DEV: "requirements.txt"}
INSTALLERS = (
    ".github/workflows/ci.yml",
    "Dockerfile.api",
    "Dockerfile.hf",
    "deploy/huggingface/Dockerfile",
    "deploy/huggingface/Dockerfile.bundle",
    "scripts/install-cpu-deps.sh",
    "scripts/install-render-deps.sh",
)


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def locked(name: str) -> dict[str, list[tuple[Requirement, int]]]:
    """Map each package to its pins and their number of hashes.

    A package has more than one pin only when each applies to a different platform.
    """
    entries: dict[str, list[tuple[Requirement, int]]] = {}
    for line in read(name).replace("\\\n", " ").splitlines():
        if not line.strip() or line.lstrip().startswith(("#", "--")):
            continue
        requirement = Requirement(line.split(" --hash", 1)[0].strip())
        hashes = len(re.findall(r"--hash=sha256:[0-9a-f]{64}\b", line))
        entries.setdefault(canonicalize_name(requirement.name), []).append((requirement, hashes))
    return entries


@pytest.mark.parametrize("lock", SOURCES)
def test_every_locked_package_is_pinned_exactly_and_hashed(lock: str) -> None:
    entries = locked(lock)
    assert entries
    for pins in entries.values():
        markers = {str(requirement.marker) for requirement, _ in pins}
        assert len(markers) == len(pins) and (len(pins) == 1 or "None" not in markers), pins
        for requirement, hashes in pins:
            assert re.fullmatch(r"==[^*,]+", str(requirement.specifier)), requirement
            assert hashes > 0, requirement


@pytest.mark.parametrize(("lock", "source"), SOURCES.items())
def test_lock_satisfies_its_source_requirements(lock: str, source: str) -> None:
    entries = locked(lock)
    for line in read(source).splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        wanted = Requirement(line)
        for pin, _ in entries[canonicalize_name(wanted.name)]:
            version = str(pin.specifier).removeprefix("==")
            assert wanted.specifier.contains(version), f"Run scripts/lock-deps.sh: {pin}"


def test_dev_lock_uses_the_production_versions() -> None:
    production, dev = locked(PRODUCTION), locked(DEV)
    for name, pins in production.items():
        assert {str(pin.specifier) for pin, _ in dev[name]} == {
            str(pin.specifier) for pin, _ in pins
        }


@pytest.mark.parametrize("name", INSTALLERS)
def test_installers_use_only_the_hash_locked_files(name: str) -> None:
    content = read(name)
    installs = re.findall(r"pip install[^\n&]*", content)
    from_files = [command for command in installs if " -r " in command]
    for command in from_files:
        assert re.search(r"--require-hashes -r requirements\.(production|dev)\.lock", command)
    # The auditor is a pinned tool, not part of the application environment.
    assert set(installs) - set(from_files) <= {"pip install pip-audit==2.10.1"}
    if name != ".github/workflows/ci.yml":
        assert any(f"-r {PRODUCTION}" in command for command in from_files)


def test_backend_and_browser_jobs_install_the_file_docker_installs() -> None:
    ci = read(".github/workflows/ci.yml")
    assert "sh scripts/install-cpu-deps.sh" in ci
    assert f"python -m pip install --require-hashes -r {PRODUCTION}" in ci
    assert f"pip_audit --strict --requirement {PRODUCTION}" in ci

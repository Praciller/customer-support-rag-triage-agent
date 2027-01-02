"""Every EMBEDDING_PROVIDER value we document or ship must be accepted at startup."""

import re
import subprocess
from pathlib import Path

import pytest

from src.api.services import build_embedder
from src.config.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
# Dated evidence describing an image that has since been replaced, not instructions.
HISTORICAL = {"docs/pillow-fastembed-reachability-20261024.md"}
ASSIGNMENT = re.compile(r"EMBEDDING_PROVIDER[\"']?\s*(?:=|:)\s*[\"']?([A-Za-z][\w-]*)")


def documented_values() -> list[tuple[str, str]]:
    tracked = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"], text=True)
    found = set()
    for name in filter(None, tracked.split("\0")):
        if name in HISTORICAL or name.startswith(("src/", "tests/")):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        found.update((name, value) for value in ASSIGNMENT.findall(text))
    return sorted(found)


DOCUMENTED = documented_values()


def test_scan_covers_the_files_operators_copy_from() -> None:
    assert {
        ".env.example",
        "README.md",
        "docs/runbook.md",
        "docker-compose.yml",
        "Dockerfile.hf",
        "deploy/huggingface/Dockerfile",
        "deploy/huggingface/Dockerfile.bundle",
    } <= {name for name, _ in DOCUMENTED}


@pytest.mark.parametrize(("name", "provider"), DOCUMENTED)
def test_documented_embedding_provider_is_supported(name: str, provider: str) -> None:
    build_embedder(Settings(_env_file=None, embedding_provider=provider))


def test_removed_fastembed_provider_is_still_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported embedding provider"):
        build_embedder(Settings(_env_file=None, embedding_provider="fastembed"))

#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
runtime_lock="$repo_root/requirements.recovery.lock"
audit_lock="$repo_root/requirements.recovery-audit.lock"
work_dir=$(mktemp -d "${TMPDIR:-/tmp}/w5b-recovery.XXXXXX")
trap 'rm -rf "$work_dir"' EXIT HUP INT TERM

[ -s "$runtime_lock" ]
[ -s "$audit_lock" ]

python - <<'PY'
import sys
actual = ".".join(map(str, sys.version_info[:3]))
expected = "3.12.16"
if actual != expected:
    raise SystemExit(f"Expected Python {expected}; found {actual}")
print(f"Python runtime: {actual}")
PY

python -m pip install --require-hashes -r "$runtime_lock"
python -m pip check
python -m pip freeze --all > "$work_dir/runtime-freeze.txt"

verify_inventory() {
    python - "$1" "$2" <<'PY'
import re
import sys
from pathlib import Path

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

def locked(path):
    packages = {}
    pattern = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^]]+\])?==([^\s\\]+)$")
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#") or raw[:1].isspace():
            continue
        line = raw.strip()
        if line.endswith("\\"):
            line = line[:-1].rstrip()
        match = pattern.fullmatch(line)
        if not match:
            raise SystemExit(f"Not an exact package pin: {line}")
        name, version = normalize(match.group(1)), match.group(2)
        if name in packages:
            raise SystemExit(f"Duplicate package pin: {name}")
        packages[name] = version
    if not packages:
        raise SystemExit(f"No package pins found in {path}")
    return packages

def frozen(path):
    packages = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        if not raw:
            continue
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s]+)", raw)
        if not match:
            raise SystemExit(f"Non-exact or external freeze entry: {raw}")
        name, version = normalize(match.group(1)), match.group(2)
        if name in packages:
            raise SystemExit(f"Duplicate installed package: {name}")
        packages[name] = version
    return packages

want, got = locked(sys.argv[1]), frozen(sys.argv[2])
if want != got:
    missing = sorted(set(want) - set(got))
    extra = sorted(set(got) - set(want))
    changed = sorted(name for name in set(want) & set(got) if want[name] != got[name])
    raise SystemExit(f"Inventory mismatch; missing={missing}, extra={extra}, changed={changed}")
print(f"Inventory exact: {len(got)} pinned packages")
PY
}

verify_inventory "$runtime_lock" "$work_dir/runtime-freeze.txt"

audit_venv="$work_dir/audit-venv"
python -m venv "$audit_venv"
"$audit_venv/bin/python" -m pip install --require-hashes -r "$audit_lock"
"$audit_venv/bin/python" -m pip check
"$audit_venv/bin/python" -m pip freeze --all > "$work_dir/audit-freeze.txt"
verify_inventory "$audit_lock" "$work_dir/audit-freeze.txt"

"$audit_venv/bin/python" -m pip_audit --strict --no-deps --progress-spinner off --requirement "$runtime_lock"
"$audit_venv/bin/python" -m pip_audit --strict --no-deps --vulnerability-service osv --progress-spinner off --requirement "$runtime_lock"
"$audit_venv/bin/python" -m pip_audit --strict --no-deps --progress-spinner off --requirement "$work_dir/audit-freeze.txt"
"$audit_venv/bin/python" -m pip_audit --strict --no-deps --vulnerability-service osv --progress-spinner off --requirement "$work_dir/audit-freeze.txt"

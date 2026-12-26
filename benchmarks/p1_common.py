"""Shared provenance helpers for the P1 performance-matrix experiments."""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from pathlib import Path
from typing import Mapping

from benchmarks.common import command_version, utc_now

P1_ARTIFACT_NAMES = {
    "x402_v2_wire_compare.csv",
    "multi_proxy_matrix.csv",
    "pqc_extended_schemes.csv",
    "p1_run_manifest.json",
}


def p1_git_state(repo_root: Path) -> tuple[str, bool]:
    """Return HEAD and dirty state, ignoring only generated P1 artifacts."""

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    raw_status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    relevant = []
    for line in raw_status:
        path_text = line[3:].replace("/", "\\")
        if Path(path_text).name not in P1_ARTIFACT_NAMES:
            relevant.append(line)
    return commit, bool(relevant)


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file's exact bytes."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def append_p1_manifest(
    repo_root: Path,
    entry: Mapping[str, object],
    *,
    commit: str,
    dirty_before: bool,
) -> None:
    """Append one P1 run without modifying the pre-existing run manifest."""

    path = repo_root / "paper" / "artifacts" / "p1_run_manifest.json"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        records = existing if isinstance(existing, list) else [existing]
    else:
        records = []
    protocol = repo_root / "paper" / "p1_experiment_protocol.md"
    record = {
        "run_id": entry.get("run_id", utc_now()),
        "git_commit": commit,
        "dirty": dirty_before,
        "python": platform.python_version(),
        "forge": command_version("forge", repo_root),
        "anvil": command_version("anvil", repo_root),
        "host": {
            "os": platform.platform(),
            "cpu": platform.processor() or "unknown",
            "ram_gb": None,
        },
        "protocol_id": "P1-performance-matrix/v1.0",
        "protocol_sha256": sha256_file(protocol),
        "started_at": entry.get("started_at", utc_now()),
        "finished_at": utc_now(),
        **dict(entry),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(records + [record], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

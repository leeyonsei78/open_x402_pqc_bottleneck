"""Build a clean-run provenance index for committed measurement artifacts."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


MEASURED_ARTIFACT_PATHS = (
    "paper/artifacts/size_table.csv",
    "paper/artifacts/microbench.csv",
    "paper/artifacts/microbench_native.csv",
    "paper/artifacts/http402.csv",
    "paper/artifacts/http402_live.csv",
    "paper/artifacts/http402_proxy_sensitivity.csv",
    "paper/artifacts/gas_table.csv",
    "paper/artifacts/pqc_gas_real.csv",
    "paper/artifacts/pqc_verifier_provenance.json",
    "paper/artifacts/economics.csv",
    "paper/artifacts/break_even.csv",
    "paper/artifacts/latency.csv",
    "paper/artifacts/hypotheses.json",
    "paper/artifacts/v4_assumptions.json",
    "paper/artifacts/fig_fee_to_value.svg",
    "paper/artifacts/fig_latency.svg",
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_file_at(commit: str, path: str) -> bytes | None:
    result = subprocess.run(
        ["git", "show", f"{commit}:{path}"],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def _normalise_manifest_path(value: str | None) -> str:
    return (value or "").replace("\\", "/")


def build_index(repo_root: Path) -> dict[str, Any]:
    """Return provenance for each current artifact using a clean manifest run."""

    manifest_path = repo_root / "paper" / "artifacts" / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clean_entries = [
        entry
        for entry in manifest
        if entry.get("dirty") is False and entry.get("git_commit")
    ]
    records: list[dict[str, Any]] = []

    for path in MEASURED_ARTIFACT_PATHS:
        current_path = repo_root.joinpath(*path.split("/"))
        current_bytes = current_path.read_bytes()
        current_hash = _sha256(current_bytes)
        matches: list[dict[str, Any]] = []
        for entry in clean_entries:
            snapshot = _git_file_at(entry["git_commit"], path)
            if snapshot is not None and _sha256(snapshot) == current_hash:
                matches.append(entry)
        if not matches:
            raise RuntimeError(
                f"no clean manifest commit contains current bytes for {path}"
            )

        preferred = [
            entry
            for entry in matches
            if _normalise_manifest_path(entry.get("artifact")) == path
        ]
        source = (preferred or matches)[-1]
        records.append(
            {
                "path": path,
                "sha256": current_hash,
                "clean_snapshot_run_id": source["run_id"],
                "clean_snapshot_git_commit": source["git_commit"],
                "snapshot_dirty": source["dirty"],
            }
        )

    return {
        "generated_by": "paper/scripts/build_artifact_provenance.py",
        "selection_rule": (
            "Current artifact bytes must match the Git tree at a manifest run "
            "with dirty=false; an exact manifest artifact path is preferred."
        ),
        "artifacts": records,
    }


def main() -> int:
    """Write the provenance index from the repository root."""

    repo_root = Path(__file__).resolve().parents[2]
    output = repo_root / "paper" / "artifacts" / "artifact_provenance.json"
    index = build_index(repo_root)
    output.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

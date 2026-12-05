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
    "paper/artifacts/microbench_replication_seed7.csv",
    "paper/artifacts/microbench_replication_seed123.csv",
    "paper/artifacts/microbench_native.csv",
    "paper/artifacts/microbench_native_replication2.csv",
    "paper/artifacts/http402.csv",
    "paper/artifacts/http402_live.csv",
    "paper/artifacts/http402_proxy_sensitivity.csv",
    "paper/artifacts/http402_proxy_sensitivity_seed7.csv",
    "paper/artifacts/http402_proxy_sensitivity_seed123.csv",
    "paper/artifacts/gas_table.csv",
    "paper/artifacts/pqc_gas_real.csv",
    "paper/artifacts/pqc_gas_robustness.json",
    "paper/artifacts/pqc_verifier_provenance.json",
    "paper/artifacts/economics.csv",
    "paper/artifacts/break_even.csv",
    "paper/artifacts/latency.csv",
    "paper/artifacts/hypotheses.json",
    "paper/artifacts/v4_assumptions.json",
    "paper/artifacts/fig_fee_to_value.svg",
    "paper/artifacts/fig_latency.svg",
)
DERIVED_ARTIFACT_PATHS = ("paper/artifacts/reviewer_risk_summary.json",)
PROVENANCE_ARTIFACT_PATHS = MEASURED_ARTIFACT_PATHS + DERIVED_ARTIFACT_PATHS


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


def _entry_artifacts(entry: dict[str, Any]) -> set[str]:
    values: list[str] = []
    artifact = entry.get("artifact")
    if isinstance(artifact, str):
        values.append(artifact)
    artifacts = entry.get("artifacts")
    if isinstance(artifacts, list):
        values.extend(value for value in artifacts if isinstance(value, str))
    return {_normalise_manifest_path(value) for value in values}


def build_index(repo_root: Path) -> dict[str, Any]:
    """Return provenance for each current artifact using a clean manifest run.

    A benchmark writes its output after reading the source commit, so the
    output normally enters Git in a later commit. The manifest's clean run is
    therefore the primary provenance link; a byte-for-byte match against that
    commit is recorded when it happens, but is not required.
    """

    manifest_path = repo_root / "paper" / "artifacts" / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    clean_entries = [
        entry
        for entry in manifest
        if entry.get("dirty") is False and entry.get("git_commit")
    ]
    records: list[dict[str, Any]] = []

    for path in PROVENANCE_ARTIFACT_PATHS:
        current_path = repo_root.joinpath(*path.split("/"))
        current_bytes = current_path.read_bytes()
        current_hash = _sha256(current_bytes)
        exact_matches = [
            entry for entry in clean_entries if path in _entry_artifacts(entry)
        ]
        snapshot_matches: list[dict[str, Any]] = []
        for entry in clean_entries:
            snapshot = _git_file_at(entry["git_commit"], path)
            if snapshot is not None and _sha256(snapshot) == current_hash:
                snapshot_matches.append(entry)
        if exact_matches:
            source = exact_matches[-1]
        elif snapshot_matches:
            source = snapshot_matches[-1]
        else:
            raise RuntimeError(f"no clean manifest run is linked to {path}")
        records.append(
            {
                "path": path,
                "sha256": current_hash,
                "clean_run_id": source["run_id"],
                "clean_run_git_commit": source["git_commit"],
                "clean_run_artifact_path": path in _entry_artifacts(source),
                "clean_snapshot_matches_current_bytes": bool(snapshot_matches),
                "clean_run_dirty": source["dirty"],
            }
        )

    return {
        "generated_by": "paper/scripts/build_artifact_provenance.py",
        "selection_rule": (
            "Each artifact must have an exact manifest artifact link from a "
            "run with dirty=false; if absent, a clean Git snapshot with matching "
            "bytes may be used as fallback. The benchmark output is committed "
            "after the clean run, so snapshot byte matching is informative only."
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

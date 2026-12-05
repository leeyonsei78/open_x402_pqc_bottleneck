"""Measure valid ML-DSA-65 KAT gas per vector under one gas boundary."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
from pathlib import Path
from typing import Final

from benchmarks.common import append_manifest, git_state, utc_now


TEST_PATH: Final = "test/VeriPQ_MLDSA65_KAT.t.sol"
SCHEME: Final = "ml-dsa-65"
PARAMETER_SET: Final = "ML-DSA-65"
UPSTREAM_COMMIT: Final = "453ffd627435f5bf5a47d77319d6fc6b39a44897"
VALID_VECTOR_INDICES: Final = (0, 4, 6)
VECTOR_GAS_PATTERN: Final = re.compile(
    r'RealPQCGasVector\(scheme: "([^"]+)", vectorIndex: (\d+), gasUsed: (\d+)'
)
GAS_SCOPE: Final = "gasleft_delta_inside_verify_call"


def parse_vector_gas(output: str) -> dict[int, int]:
    """Parse vector gas events from a verbose Foundry test run."""

    measurements: dict[int, int] = {}
    for scheme, vector_index, gas_used in VECTOR_GAS_PATTERN.findall(output):
        if scheme != SCHEME:
            raise RuntimeError(f"unexpected vector-gas scheme: {scheme}")
        index = int(vector_index)
        if index in measurements:
            raise RuntimeError(f"duplicate vector-gas event for vector {index}")
        measurements[index] = int(gas_used)
    return measurements


def summarize_gas(measurements: dict[int, int]) -> dict[str, float | int]:
    """Return descriptive statistics across the valid KAT vector measurements."""

    values = [measurements[index] for index in VALID_VECTOR_INDICES]
    return {
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "mean": statistics.mean(values),
        "stddev_population": statistics.pstdev(values),
        "p50": statistics.median(values),
    }


def run(repo_root: Path, output: Path) -> dict[str, object]:
    """Run the isolated vector tests and write the robustness artifact."""

    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    result = subprocess.run(
        ["forge", "test", "--match-path", TEST_PATH, "-vvvv"],
        cwd=repo_root / "contracts",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    if re.search(r"\d+ passed", result.stdout) is None:
        raise RuntimeError("ML-DSA-65 robustness test suite did not pass")
    measurements = parse_vector_gas(result.stdout)
    if tuple(sorted(measurements)) != VALID_VECTOR_INDICES:
        raise RuntimeError(
            f"expected vector indices {VALID_VECTOR_INDICES}, got {tuple(sorted(measurements))}"
        )
    summary = summarize_gas(measurements)
    artifact = {
        "generated_by": "benchmarks/pqc_gas_robustness.py",
        "scheme": SCHEME,
        "parameter_set": PARAMETER_SET,
        "source_test": TEST_PATH,
        "upstream_commit": UPSTREAM_COMMIT,
        "valid_kat_vector_indices": list(VALID_VECTOR_INDICES),
        "gas_scope": GAS_SCOPE,
        "measurement_config": {
            "foundry_config": "contracts/foundry.toml",
            "solc_version": "0.8.24",
            "optimizer": True,
            "optimizer_runs": 200,
            "via_ir": False,
        },
        "measurements": [
            {"vector_index": index, "gas_used": measurements[index]}
            for index in VALID_VECTOR_INDICES
        ],
        "summary": summary,
        "status": "measured",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-pqc-gas-robustness-mldsa65",
            "backend": "foundry-solidity-kat",
            "params": {
                "test": TEST_PATH,
                "upstream_commit": UPSTREAM_COMMIT,
                "valid_kat_vector_indices": list(VALID_VECTOR_INDICES),
                "gas_scope": GAS_SCOPE,
            },
            "artifacts": [str(output.relative_to(repo_root)).replace("\\", "/")],
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )
    return artifact


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("paper/artifacts/pqc_gas_robustness.json"),
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    artifact = run(repo_root, output.resolve())
    print(json.dumps(artifact, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

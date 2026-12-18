"""Extract gas measured by the vendored ML-DSA and Falcon KAT tests."""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

from benchmarks.common import append_manifest, git_state, utc_now


VERIFIERS = (
    (
        "ml-dsa-44",
        "ML-DSA-44",
        "test/ZKNOX_MLDSA44_KAT.t.sol",
        "ZKNOX_full_KAT_verifier",
        "f9f4fe1d84e68304b425e054c273c276fe44ba11",
        (0, 1, 2),
    ),
    (
        "ml-dsa-65",
        "ML-DSA-65",
        "test/VeriPQ_MLDSA65_KAT.t.sol",
        "VeriPQ_MLDSA65_SHAKE_verifier",
        "453ffd627435f5bf5a47d77319d6fc6b39a44897",
        (0, 4, 6),
    ),
    (
        "falcon-512",
        "Falcon-512",
        "test/ZKNOX_Falcon512_KAT.t.sol",
        "ZKNOX_full_NIST_KAT_verifier",
        "5d60fa17f98fc1ca5f1791d9145c5d81a18b6152",
        (0, 1, 2),
    ),
)
GAS_PATTERN = re.compile(r'RealPQCGas\(scheme: "([^"]+)", gasUsed: (\d+)')
NEGATIVE_PATTERN = re.compile(r'NegativePQCTests\(scheme: "([^"]+)", count: (\d+)')
KAT_VECTOR_PATTERN = re.compile(r'KATVectorsVerified\(scheme: "([^"]+)", count: (\d+)')
EXPECTED_VALID_KAT_VECTORS = 3
EXPECTED_NEGATIVE_TESTS = 3
FIELDNAMES = (
    "scheme",
    "parameter_set",
    "verification_mode",
    "gas_used",
    "gas_scope",
    "valid_kat",
    "valid_kat_vectors",
    "valid_kat_vector_indices",
    "source_test",
    "upstream_commit",
    "negative_test_count",
    "negative_test_status",
    "status",
)
ML_DSA_65_VECTOR_FILE = Path("contracts/test/vectors/ml_dsa_65_verify.json")


def _curated_vector_counts(repo_root: Path) -> dict[str, int]:
    """Count valid and expected-false curated vectors in the ML-DSA-65 file."""

    vectors = json.loads((repo_root / ML_DSA_65_VECTOR_FILE).read_text(encoding="utf-8"))
    valid = sum(1 for vector in vectors if vector.get("expected") is True)
    negative = sum(1 for vector in vectors if vector.get("expected") is False)
    return {
        "curated_kat_vectors": len(vectors),
        "curated_kat_valid": valid,
        "curated_kat_negative": negative,
    }


def run(repo_root: Path, output: Path) -> list[dict[str, object]]:
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    rows: list[dict[str, object]] = []
    for (
        expected_scheme,
        parameter_set,
        test_path,
        mode,
        upstream_commit,
        valid_vector_indices,
    ) in VERIFIERS:
        result = subprocess.run(
            ["forge", "test", "--match-path", test_path, "-vvvv"],
            cwd=repo_root / "contracts",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
        match = GAS_PATTERN.search(result.stdout)
        if match is None:
            raise RuntimeError(f"RealPQCGas event was not found for {test_path}")
        scheme, gas_used = match.groups()
        negative_match = NEGATIVE_PATTERN.search(result.stdout)
        if negative_match is None:
            raise RuntimeError(f"Negative KAT tests were not found for {test_path}")
        kat_match = KAT_VECTOR_PATTERN.search(result.stdout)
        if kat_match is None:
            raise RuntimeError(f"Multi-vector KAT event was not found for {test_path}")
        negative_scheme, negative_count = negative_match.groups()
        kat_scheme, kat_count = kat_match.groups()
        if (
            scheme != expected_scheme
            or negative_scheme != expected_scheme
            or kat_scheme != expected_scheme
            or int(kat_count) != EXPECTED_VALID_KAT_VECTORS
            or int(negative_count) != EXPECTED_NEGATIVE_TESTS
            or re.search(r"\d+ passed", result.stdout) is None
        ):
            raise RuntimeError(f"KAT test did not pass for {test_path}")
        rows.append(
            {
                "scheme": scheme,
                "parameter_set": parameter_set,
                "verification_mode": mode,
                "gas_used": int(gas_used),
                "gas_scope": "gasleft_delta_inside_verify_call",
                "valid_kat": True,
                "valid_kat_vectors": int(kat_count),
                "valid_kat_vector_indices": json.dumps(
                    list(valid_vector_indices), separators=(",", ":")
                ),
                "source_test": test_path,
                "upstream_commit": upstream_commit,
                "negative_test_count": int(negative_count),
                "negative_test_status": "passed",
                "status": "measured",
            }
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    curated_vector_counts = _curated_vector_counts(repo_root)
    provenance_path = output.with_name("pqc_verifier_provenance.json")
    provenance_path.write_text(
        json.dumps(
            {
                "generated_by": "benchmarks/pqc_gas_real.py",
                "audited": False,
                "implementation_scope": (
                    "Concrete vendored Solidity ports; not a universal "
                    "standardized verifier gas claim"
                ),
                "measurement_config": {
                    "foundry_config": "contracts/foundry.toml",
                    "solc_version": "0.8.24",
                    "optimizer": True,
                    "optimizer_runs": 200,
                    "via_ir": False,
                },
                "verifiers": [
                    {
                        "scheme": scheme,
                        "source_test": test_path,
                        "upstream_commit": upstream_commit,
                        "license": "MIT",
                        "valid_kat_vectors": EXPECTED_VALID_KAT_VECTORS,
                        "valid_kat_vector_indices": list(valid_vector_indices),
                        "negative_tests": EXPECTED_NEGATIVE_TESTS,
                        "negative_test_status": "passed",
                        **(curated_vector_counts if scheme == "ml-dsa-65" else {}),
                        "gas_scope": "gasleft_delta_inside_verify_call",
                        "source_repository": (
                            "https://github.com/itzmeanjan/veripq"
                            if scheme == "ml-dsa-65"
                            else (
                                "https://github.com/ZKNoxHQ/ETHFALCON"
                                if scheme == "falcon-512"
                                else "https://github.com/ZKNoxHQ/ETHDILITHIUM"
                            )
                        ),
                        "upstream_status": (
                            "experimental_unaudited"
                            if scheme == "ml-dsa-65"
                            else "not_assessed"
                        ),
                    }
                    for (
                        scheme,
                        _,
                        test_path,
                        _,
                        upstream_commit,
                        valid_vector_indices,
                    ) in VERIFIERS
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-pqc-gas-real-mldsa44-mldsa65-falcon512",
            "backend": "foundry-solidity-kat",
            "params": {
                "tests": [test for _, _, test, _, _, _ in VERIFIERS],
                "upstream_commits": [
                    commit for _, _, _, _, commit, _ in VERIFIERS
                ],
                "gas_scope": "gasleft_delta_inside_verify_call",
            },
            "artifacts": [
                str(output.relative_to(repo_root)),
                str(provenance_path.relative_to(repo_root)),
            ],
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/pqc_gas_real.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    rows = run(repo_root, output.resolve())
    for row in rows:
        print(",".join(f"{key}={value}" for key, value in row.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

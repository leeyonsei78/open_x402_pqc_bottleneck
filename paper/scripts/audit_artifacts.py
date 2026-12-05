"""Audit high-risk evidence links used by the manuscript.

This check is intentionally dependency-free and does not regenerate measurements.
It catches accidental drift between the committed KAT/provenance artifacts,
the related-work matrix, and the numbered bibliographies.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any


EXPECTED_KAT_SCHEMES = {"ml-dsa-44", "falcon-512"}
EXPECTED_VECTOR_INDICES = [0, 1, 2]
EXPECTED_REFERENCE_NUMBERS = set(range(1, 41))


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _reference_numbers(path: Path, pattern: str) -> set[int]:
    text = path.read_text(encoding="utf-8")
    return {int(match) for match in re.findall(pattern, text, flags=re.MULTILINE)}


def audit_repository(repo_root: Path) -> list[str]:
    """Return evidence-audit failures; an empty list means the audit passed."""

    errors: list[str] = []
    artifacts = repo_root / "paper" / "artifacts"

    gas_rows = _load_csv(artifacts / "pqc_gas_real.csv")
    gas_schemes = {row["scheme"] for row in gas_rows}
    if gas_schemes != EXPECTED_KAT_SCHEMES:
        errors.append(f"unexpected KAT schemes: {sorted(gas_schemes)}")
    for row in gas_rows:
        try:
            indices = json.loads(row["valid_kat_vector_indices"])
        except json.JSONDecodeError:
            indices = None
        if row["valid_kat"] != "True" or row["valid_kat_vectors"] != "3":
            errors.append(f"{row['scheme']}: valid KAT count is not exactly three")
        if indices != EXPECTED_VECTOR_INDICES:
            errors.append(f"{row['scheme']}: valid KAT indices are {indices!r}")
        if row["negative_test_count"] != "3":
            errors.append(f"{row['scheme']}: negative test count is not three")
        if row["negative_test_status"] != "passed":
            errors.append(f"{row['scheme']}: negative tests did not pass")
        if row["status"] != "measured":
            errors.append(f"{row['scheme']}: gas status is not measured")

    provenance_path = artifacts / "pqc_verifier_provenance.json"
    provenance: dict[str, Any] = json.loads(provenance_path.read_text(encoding="utf-8"))
    if "not a universal standardized verifier gas claim" not in provenance.get(
        "implementation_scope", ""
    ):
        errors.append("provenance scope does not limit the verifier claim")
    provenance_schemes = {
        verifier["scheme"] for verifier in provenance.get("verifiers", [])
    }
    if provenance_schemes != EXPECTED_KAT_SCHEMES:
        errors.append(f"unexpected provenance schemes: {sorted(provenance_schemes)}")
    for verifier in provenance.get("verifiers", []):
        if verifier.get("valid_kat_vectors") != 3:
            errors.append(f"{verifier['scheme']}: provenance KAT count drifted")
        if verifier.get("valid_kat_vector_indices") != EXPECTED_VECTOR_INDICES:
            errors.append(f"{verifier['scheme']}: provenance indices drifted")
        if verifier.get("negative_tests") != 3:
            errors.append(f"{verifier['scheme']}: provenance negative count drifted")
        if verifier.get("negative_test_status") != "passed":
            errors.append(f"{verifier['scheme']}: provenance negatives did not pass")

    matrix_rows = _load_csv(artifacts / "related_work_matrix.csv")
    matrix_references = {row["reference"] for row in matrix_rows}
    for reference in ("[39]", "[40]"):
        if reference not in matrix_references:
            errors.append(f"related-work matrix is missing {reference}")

    draft = repo_root / "paper" / "draft_en.md"
    verified = repo_root / "paper" / "references_verified.md"
    draft_numbers = _reference_numbers(draft, r"^(\d+)\.\s")
    verified_numbers = _reference_numbers(verified, r"^\*\*\[(\d+)\]\*\*")
    if draft_numbers != EXPECTED_REFERENCE_NUMBERS:
        errors.append("draft bibliography is not numbered consecutively from 1 to 40")
    if verified_numbers != EXPECTED_REFERENCE_NUMBERS:
        errors.append(
            "verified bibliography is not numbered consecutively from 1 to 40"
        )

    return errors


def main() -> int:
    """Run the audit from the repository containing this package."""

    repo_root = Path(__file__).resolve().parents[2]
    errors = audit_repository(repo_root)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: KAT, verifier provenance, related-work matrix, and 40 references")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

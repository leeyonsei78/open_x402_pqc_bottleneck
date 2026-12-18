"""Audit high-risk evidence links used by the manuscript.

This check is intentionally dependency-free and does not regenerate measurements.
It catches accidental drift between the committed measurements, KAT/provenance
artifacts, the related-work matrix, and the numbered bibliographies.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import statistics
from pathlib import Path
from typing import Any

from paper.scripts.build_artifact_provenance import PROVENANCE_ARTIFACT_PATHS


EXPECTED_KAT_SCHEMES = {"ml-dsa-44", "ml-dsa-65", "falcon-512"}
EXPECTED_VECTOR_INDICES = {
    "ml-dsa-44": [0, 1, 2],
    "ml-dsa-65": [0, 4, 6],
    "falcon-512": [0, 1, 2],
}
EXPECTED_SOURCE_REPOSITORIES = {
    "ml-dsa-44": "https://github.com/ZKNoxHQ/ETHDILITHIUM",
    "ml-dsa-65": "https://github.com/itzmeanjan/veripq",
    "falcon-512": "https://github.com/ZKNoxHQ/ETHFALCON",
}
EXPECTED_MEASUREMENT_CONFIG = {
    "foundry_config": "contracts/foundry.toml",
    "solc_version": "0.8.24",
    "optimizer": True,
    "optimizer_runs": 200,
    "via_ir": False,
}
EXPECTED_REFERENCE_NUMBERS = set(range(1, 41))
EXPECTED_GAS_SCENARIOS = {"low", "base", "high"}
EXPECTED_GAS_PRICES = {"0.001", "0.01", "0.1"}


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _reference_numbers(path: Path, pattern: str) -> set[int]:
    text = path.read_text(encoding="utf-8")
    return {int(match) for match in re.findall(pattern, text, flags=re.MULTILINE)}


def _check_n(
    rows: list[dict[str, str]],
    *,
    label: str,
    minimum: int = 1000,
) -> list[str]:
    """Validate the retained observation count in a tabular artifact."""

    failures: list[str] = []
    for row in rows:
        try:
            observed = int(row["n"])
        except (KeyError, ValueError):
            failures.append(f"{label}: invalid n value in row {row!r}")
            continue
        if observed < minimum:
            failures.append(f"{label}: n={observed} is below {minimum}")
    return failures


def _check_ci(
    rows: list[dict[str, str]],
    *,
    label: str,
    pairs: tuple[tuple[str, str], ...],
) -> list[str]:
    """Validate that stored interval endpoints are probabilities."""

    failures: list[str] = []
    for row in rows:
        for low_field, high_field in pairs:
            try:
                low = float(row[low_field])
                high = float(row[high_field])
            except (KeyError, ValueError):
                failures.append(
                    f"{label}: invalid {low_field}/{high_field} in row {row!r}"
                )
                continue
            if not 0.0 <= low <= high <= 1.0:
                failures.append(
                    f"{label}: {low_field}={low}, {high_field}={high} "
                    "is outside [0, 1] or reversed"
                )
    return failures


def _claim_text(value: str, *, decimals: bool = False) -> str:
    """Format a committed CSV value in the style used by the manuscript."""

    if decimals:
        return value
    return f"{int(float(value)):,}"


def _check_claim(text: str, claim: str, *, label: str) -> str | None:
    if claim not in text:
        return f"{label}: missing claim {claim!r}"
    return None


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
        if indices != EXPECTED_VECTOR_INDICES.get(row["scheme"]):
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
    if provenance.get("measurement_config") != EXPECTED_MEASUREMENT_CONFIG:
        errors.append("provenance measurement config drifted")
    provenance_schemes = {
        verifier["scheme"] for verifier in provenance.get("verifiers", [])
    }
    if provenance_schemes != EXPECTED_KAT_SCHEMES:
        errors.append(f"unexpected provenance schemes: {sorted(provenance_schemes)}")
    for verifier in provenance.get("verifiers", []):
        if verifier.get("valid_kat_vectors") != 3:
            errors.append(f"{verifier['scheme']}: provenance KAT count drifted")
        if verifier.get("valid_kat_vector_indices") != EXPECTED_VECTOR_INDICES.get(
            verifier["scheme"]
        ):
            errors.append(f"{verifier['scheme']}: provenance indices drifted")
        if verifier.get("negative_tests") != 3:
            errors.append(f"{verifier['scheme']}: provenance negative count drifted")
        if verifier.get("negative_test_status") != "passed":
            errors.append(f"{verifier['scheme']}: provenance negatives did not pass")
        expected_repo = EXPECTED_SOURCE_REPOSITORIES.get(verifier["scheme"])
        if verifier.get("source_repository") != expected_repo:
            errors.append(
                f"{verifier['scheme']}: provenance source repository drifted"
            )
        if verifier["scheme"] == "ml-dsa-65":
            if verifier.get("curated_kat_vectors") != 15:
                errors.append("ml-dsa-65 curated KAT vector count drifted")
            if verifier.get("curated_kat_valid") != 3:
                errors.append("ml-dsa-65 curated valid KAT count drifted")
            if verifier.get("curated_kat_negative") != 12:
                errors.append("ml-dsa-65 curated negative KAT count drifted")
            if verifier.get("upstream_status") != "experimental_unaudited":
                errors.append("ml-dsa-65 provenance status drifted")

    robustness_path = artifacts / "pqc_gas_robustness.json"
    robustness: dict[str, Any] = json.loads(
        robustness_path.read_text(encoding="utf-8")
    )
    if robustness.get("generated_by") != "benchmarks/pqc_gas_robustness.py":
        errors.append("ML-DSA-65 robustness generator drifted")
    if robustness.get("scheme") != "ml-dsa-65":
        errors.append("ML-DSA-65 robustness scheme drifted")
    if robustness.get("parameter_set") != "ML-DSA-65":
        errors.append("ML-DSA-65 robustness parameter set drifted")
    if robustness.get("source_test") != "test/VeriPQ_MLDSA65_KAT.t.sol":
        errors.append("ML-DSA-65 robustness source test drifted")
    if robustness.get("upstream_commit") != (
        "453ffd627435f5bf5a47d77319d6fc6b39a44897"
    ):
        errors.append("ML-DSA-65 robustness upstream commit drifted")
    if robustness.get("valid_kat_vector_indices") != [0, 4, 6]:
        errors.append("ML-DSA-65 robustness vector indices drifted")
    if robustness.get("gas_scope") != "gasleft_delta_inside_verify_call":
        errors.append("ML-DSA-65 robustness gas scope drifted")
    if robustness.get("measurement_config") != EXPECTED_MEASUREMENT_CONFIG:
        errors.append("ML-DSA-65 robustness measurement config drifted")
    measurements = robustness.get("measurements")
    if not isinstance(measurements, list):
        errors.append("ML-DSA-65 robustness measurements are not a list")
    else:
        observed: dict[int, int] = {}
        for measurement in measurements:
            if not isinstance(measurement, dict):
                errors.append("ML-DSA-65 robustness measurement is not an object")
                continue
            try:
                index = int(measurement["vector_index"])
                gas_used = int(measurement["gas_used"])
            except (KeyError, TypeError, ValueError):
                errors.append("ML-DSA-65 robustness measurement has invalid fields")
                continue
            if index in observed:
                errors.append(f"ML-DSA-65 robustness vector {index} is duplicated")
            if gas_used <= 0:
                errors.append(
                    f"ML-DSA-65 robustness vector {index} has non-positive gas"
                )
            observed[index] = gas_used
        if sorted(observed) != [0, 4, 6]:
            errors.append(
                "ML-DSA-65 robustness measurements do not cover vectors [0, 4, 6]"
            )
        else:
            values = [observed[index] for index in (0, 4, 6)]
            expected_summary = {
                "count": 3,
                "min": min(values),
                "max": max(values),
                "mean": statistics.mean(values),
                "stddev_population": statistics.pstdev(values),
                "p50": statistics.median(values),
            }
            summary = robustness.get("summary")
            if not isinstance(summary, dict):
                errors.append("ML-DSA-65 robustness summary is not an object")
            else:
                for field, expected in expected_summary.items():
                    actual = summary.get(field)
                    if isinstance(expected, float):
                        if not isinstance(actual, (int, float)) or abs(
                            float(actual) - expected
                        ) > 1e-6:
                            errors.append(
                                f"ML-DSA-65 robustness summary field {field} drifted"
                            )
                    elif actual != expected:
                        errors.append(
                            f"ML-DSA-65 robustness summary field {field} drifted"
                        )
    if robustness.get("status") != "measured":
        errors.append("ML-DSA-65 robustness status is not measured")

    for filename, label in (
        ("microbench.csv", "microbench"),
        ("microbench_native.csv", "microbench native"),
    ):
        microbench_rows = _load_csv(artifacts / filename)
        errors.extend(_check_n(microbench_rows, label=label))
        if any(row.get("status") != "ok" for row in microbench_rows):
            errors.append(f"{label} contains a non-ok row")

    latency_rows = _load_csv(artifacts / "latency.csv")
    errors.extend(_check_n(latency_rows, label="latency"))
    if any(row.get("status") != "measured" for row in latency_rows):
        errors.append("latency contains a non-measured row")

    http_rows = _load_csv(artifacts / "http402.csv")
    errors.extend(_check_n(http_rows, label="http402"))
    errors.extend(
        _check_ci(
            http_rows,
            label="http402",
            pairs=(
                ("success_ci_low", "success_ci_high"),
                ("header_ci_low", "header_ci_high"),
            ),
        )
    )
    for row in http_rows:
        n = int(row["n"])
        for field in ("success_count", "header_exceed_count"):
            if not 0 <= int(row[field]) <= n:
                errors.append(f"http402: {field} is outside [0, n] in {row!r}")
        if row.get("status") != "measured":
            errors.append("http402 contains a non-measured row")

    proxy_rows = _load_csv(artifacts / "http402_proxy_sensitivity.csv")
    errors.extend(_check_n(proxy_rows, label="http402 proxy"))
    errors.extend(
        _check_ci(
            proxy_rows,
            label="http402 proxy",
            pairs=(("t2_success_ci_low", "t2_success_ci_high"),),
        )
    )
    limits = {row.get("header_limit_bytes") for row in proxy_rows}
    if limits != {"4096", "8192", "16384"}:
        errors.append(f"http402 proxy limits drifted: {sorted(limits)}")
    for row in proxy_rows:
        n = int(row["n"])
        status_total = sum(
            int(row[field])
            for field in (
                "t2_status_200",
                "t2_status_402",
                "t2_status_400",
                "t2_status_431",
            )
        )
        if status_total != n:
            errors.append(f"http402 proxy: status counts do not sum to n in {row!r}")
        if int(row["header_431_count"]) != int(row["t2_status_431"]):
            errors.append(f"http402 proxy: 431 count is not preserved in {row!r}")
        if int(row["header_reject_count"]) != int(row["t2_status_400"]) + int(
            row["t2_status_431"]
        ):
            errors.append(f"http402 proxy: rejection count is not preserved in {row!r}")
        if int(row["header_exceed_count"]) != int(row["header_reject_count"]):
            errors.append(
                f"http402 proxy: exceedance count is not preserved in {row!r}"
            )
        if row.get("status") != "measured":
            errors.append("http402 proxy contains a non-measured row")

    gas_table_rows = _load_csv(artifacts / "gas_table.csv")
    if any(row.get("status") != "measured" for row in gas_table_rows):
        errors.append("gas_table contains a non-measured row")

    economics_rows = _load_csv(artifacts / "economics.csv")
    economics_scenarios = {row.get("gas_scenario") for row in economics_rows}
    economics_prices = {row.get("p_gas_gwei") for row in economics_rows}
    if economics_scenarios != EXPECTED_GAS_SCENARIOS:
        errors.append(f"economics scenarios drifted: {sorted(economics_scenarios)}")
    if economics_prices != EXPECTED_GAS_PRICES:
        errors.append(f"economics gas prices drifted: {sorted(economics_prices)}")

    v4_path = artifacts / "v4_assumptions.json"
    v4: dict[str, Any] = json.loads(v4_path.read_text(encoding="utf-8"))
    if v4.get("status") != "assumption_not_measurement":
        errors.append("V4 is not labelled assumption_not_measurement")
    if any(
        scenario.get("measured") is not False
        for scenario in v4.get("assumption_scenarios", [])
    ):
        errors.append("V4 contains a scenario marked measured")

    draft_text = (repo_root / "paper" / "draft_en.md").read_text(encoding="utf-8")
    summary_text = (repo_root / "paper" / "summary_ko.md").read_text(encoding="utf-8")
    claim_documents = (("draft", draft_text), ("summary", summary_text))
    size_rows = _load_csv(artifacts / "size_table.csv")
    for row in size_rows:
        claim = f"{_claim_text(row['header_bytes'])} B"
        for document, text in claim_documents:
            failure = _check_claim(
                text,
                claim,
                label=f"{document}: {row['scheme']} header size",
            )
            if failure:
                errors.append(failure)
    for row in gas_rows:
        claim = f"{_claim_text(row['gas_used'])} gas"
        for document, text in claim_documents:
            failure = _check_claim(
                text,
                claim,
                label=f"{document}: {row['scheme']} direct gas",
            )
            if failure:
                errors.append(failure)

    v2_row = next(
        row
        for row in gas_table_rows
        if row["variant"] == "V2" and row["scheme"] == "ml-dsa-65"
    )
    v3_row = next(
        row
        for row in gas_table_rows
        if row["variant"] == "V3"
        and row["scheme"] == "ml-dsa-65"
        and row["n_batch"] == "100"
    )
    for claim, label in (
        (f"{_claim_text(v2_row['g_settle'])} gas", "V2 leaf gas"),
        (f"{_claim_text(v3_row['g_total'])} gas", "V3 batch gas"),
    ):
        for document, text in claim_documents:
            failure = _check_claim(text, claim, label=f"{document}: {label}")
            if failure:
                errors.append(failure)

    economics_rows = _load_csv(artifacts / "economics.csv")
    for scheme in ("ml-dsa-44", "ml-dsa-65", "falcon-512"):
        direct_row = next(
            row
            for row in economics_rows
            if row["gas_scenario"] == "base"
            and row["variant"] == "V1-direct"
            and row["scheme"] == scheme
            and row["value_usd"] == "0.1"
        )
        claim = _claim_text(direct_row["effective_gas"])
        for document, text in claim_documents:
            failure = _check_claim(
                text,
                claim,
                label=f"{document}: {scheme} direct economics gas",
            )
            if failure:
                errors.append(failure)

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

    citation = repo_root / "CITATION.cff"
    citation_text = citation.read_text(encoding="utf-8")
    for field in (
        "cff-version:",
        "title:",
        "authors:",
        "repository-code:",
        "date-released:",
    ):
        if field not in citation_text:
            errors.append(f"CITATION.cff is missing {field}")

    provenance_path = artifacts / "artifact_provenance.json"
    artifact_provenance: dict[str, Any] = json.loads(
        provenance_path.read_text(encoding="utf-8")
    )
    provenance_records = {
        record["path"]: record for record in artifact_provenance.get("artifacts", [])
    }
    for relative_path in PROVENANCE_ARTIFACT_PATHS:
        record = provenance_records.get(relative_path)
        if record is None:
            errors.append(f"artifact provenance is missing {relative_path}")
            continue
        current_hash = hashlib.sha256(
            repo_root.joinpath(*relative_path.split("/")).read_bytes()
        ).hexdigest()
        if record.get("sha256") != current_hash:
            errors.append(f"artifact provenance hash drifted for {relative_path}")
        if record.get("clean_run_dirty") is not False:
            errors.append(f"artifact provenance is not clean for {relative_path}")
        if record.get("clean_run_artifact_path") is not True:
            errors.append(
                f"artifact provenance lacks manifest path for {relative_path}"
            )
        if not re.fullmatch(r"[0-9a-f]{40}", record.get("clean_run_git_commit", "")):
            errors.append(f"artifact provenance commit is invalid for {relative_path}")
        if not record.get("clean_run_id"):
            errors.append(f"artifact provenance run id is missing for {relative_path}")

    review_summary_path = artifacts / "reviewer_risk_summary.json"
    review_summary: dict[str, Any] = json.loads(
        review_summary_path.read_text(encoding="utf-8")
    )
    if review_summary.get("generated_by") != "paper/scripts/reviewer_risk_analysis.py":
        errors.append("reviewer-risk summary has an unexpected generator")
    for section, expected_runs in (
        ("python_microbench", 3),
        ("native_microbench", 2),
    ):
        values = review_summary.get(section, {})
        if values.get("run_count") != expected_runs:
            errors.append(f"{section} repetition count drifted")
        if values.get("common_rows") != 12:
            errors.append(f"{section} common-row count drifted")
        if values.get("all_n_equal_1000") is not True:
            errors.append(f"{section} does not retain n=1000 in every run")
        if values.get("all_verification_counts_1000") is not True:
            errors.append(f"{section} verification count drifted")
    nginx_summary = review_summary.get("nginx_proxy", {})
    if nginx_summary.get("run_count") != 3:
        errors.append("nginx reviewer-risk repetition count drifted")
    if nginx_summary.get("all_status_counts_stable") is not True:
        errors.append("nginx status classifications are not stable")
    if nginx_summary.get("all_header_reject_counts_stable") is not True:
        errors.append("nginx header rejection counts are not stable")

    return errors


def main() -> int:
    """Run the audit from the repository containing this package."""

    repo_root = Path(__file__).resolve().parents[2]
    errors = audit_repository(repo_root)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print(
        "PASS: measurements, manuscript claims, KAT, verifier provenance, "
        "related-work matrix, reviewer-risk repetitions, 40 references, "
        "and citation metadata"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

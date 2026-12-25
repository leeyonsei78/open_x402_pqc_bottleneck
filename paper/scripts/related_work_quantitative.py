"""Generate the quantitative related-work comparison for JISA revision v2.

Sources of every external number (verbatim from the repository's verified
bibliography, ``paper/references_verified.md``, and the manuscript
``paper/draft_en.md``):

* Sie [26]   -- references_verified.md §4 [26]; draft_en.md §5.3.2 table
* Virani [27] -- references_verified.md §4 [27] (Table 2)
* Kysil et al. [28] -- references_verified.md §4 [28]
* Mikhaiel & Ghadafi [40] -- references_verified.md §9 [40]
* Wang et al. [39] -- references_verified.md §6 [39]; related_work_matrix.csv

Numbers are never invented.  Any metric that is not recorded in those files
is written as ``not reported in repo source``.  Values for "This study" are
copied from committed artifacts under ``paper/artifacts/`` (the end-to-end
transaction rows come from this revision's ``pqc_gas_tx_decompose.csv``).

Outputs:
* ``paper/artifacts/related_work_quantitative.csv``
* ``paper/docs/related_work_comparison_v2.md``
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

FIELDS = (
    "study",
    "reference",
    "venue_status",
    "application_boundary",
    "scheme_or_construction",
    "metric",
    "reported_value",
    "value_type",
    "measurement_environment",
    "verifier_gas_boundary",
    "ecdsa_baseline_reported",
    "x402_http_transport",
    "facilitator_or_economics",
    "reproducible_artifacts",
    "assumptions_or_trust_model",
    "comparability_note",
    "source_in_repo",
)

NR = "not reported in repo source"

# Shared study-level metadata so that every row carries the same provenance.
SIE = {
    "study": "Sie [26]",
    "reference": "[26]",
    "venue_status": "arXiv:2611.08108 (2026-11-12); preprint, not peer-reviewed",
    "application_boundary": "IoT data authentication and Merkle-root anchoring (not x402 payments)",
    "measurement_environment": "Ethereum Solidity verifier (branch/EVM version not recorded in repo source)",
    "verifier_gas_boundary": "on-chain Solidity verifier call (KAT)",
    "x402_http_transport": NR,
    "facilitator_or_economics": "calldata/precompile sensitivity (no numeric economics value recorded in repo source)",
    "reproducible_artifacts": "external study (not this repository)",
    "comparability_note": "Closest external PQC gas comparison; different application boundary (no x402 round trip, facilitator, or fee-to-value chain)",
    "source_in_repo": "paper/references_verified.md §4 [26]; paper/draft_en.md §5.3.2",
}
VIRANI = {
    "study": "Virani [27]",
    "reference": "[27]",
    "venue_status": "Zenodo technical report v1.0 (2026-06-02); not peer-reviewed",
    "application_boundary": "Modular Ethereum PQC signature verification architecture",
    "measurement_environment": "evmone 0.12, Solidity 0.8.24 (Table 2)",
    "verifier_gas_boundary": "compute gas of modular verifier (calldata reported separately where noted)",
    "x402_http_transport": NR,
    "facilitator_or_economics": "not x402-specific",
    "reproducible_artifacts": "external study (Zenodo report)",
    "comparability_note": "Verifier modularity and two-stage verification; not a payment-transport study",
    "source_in_repo": "paper/references_verified.md §4 [27]",
}
KYSIL = {
    "study": "Kysil et al. [28]",
    "reference": "[28]",
    "venue_status": "ACM ASIA CCS '25, pp. 327–343; IACR ePrint 2025/091; peer-reviewed",
    "application_boundary": "Post-quantum signature verification on Ethereum (poqeth)",
    "measurement_environment": "Ethereum EVM (poqeth); hash primitive Keccak-based",
    "verifier_gas_boundary": "on-chain verifier gas",
    "x402_http_transport": NR,
    "facilitator_or_economics": "not x402-specific",
    "reproducible_artifacts": "external study (ASIA CCS '25 / ePrint 2025/091)",
    "assumptions_or_trust_model": "optimistic (naysayer) verification mode is cheapest but adds a trust assumption",
    "comparability_note": "Uses Keccak instead of standardized hashes, so gas is not 1:1 comparable with FIPS-compliant verifiers",
    "source_in_repo": "paper/references_verified.md §4 [28]",
}
MIKHAIEL = {
    "study": "Mikhaiel & Ghadafi [40]",
    "reference": "[40]",
    "venue_status": "arXiv:2611.34229 (2026); preprint",
    "application_boundary": "Blockchain post-quantum and hybrid signature migration (ledger growth)",
    "measurement_environment": "cross-chain scheme-level benchmark (not Solidity verifier gas)",
    "verifier_gas_boundary": "scheme-level timing, not Solidity verifier gas",
    "x402_http_transport": NR,
    "facilitator_or_economics": "ledger-growth projections (numeric values not recorded in repo source)",
    "reproducible_artifacts": "external study (arXiv preprint)",
    "comparability_note": "Cross-chain size/performance study; no x402 transport or EVM KAT boundary",
    "source_in_repo": "paper/references_verified.md §9 [40]; paper/artifacts/related_work_matrix.csv",
}
WANG = {
    "study": "Wang et al. [39]",
    "reference": "[39]",
    "venue_status": "USENIX Security Symposium '26, pp. 653–672; peer-reviewed",
    "application_boundary": "Facilitator-mediated x402 payment security (risks on emerging x402 payments)",
    "measurement_environment": "live deployment study of 15 facilitators",
    "verifier_gas_boundary": "not applicable (security/correctness study, no PQC verifier gas)",
    "x402_http_transport": "x402 protocol attack surface studied (no byte-level PQC transport measurement)",
    "facilitator_or_economics": "ecosystem risk and gas-abuse analysis; 15 facilitators",
    "reproducible_artifacts": "USENIX artifact appendix",
    "comparability_note": "Operational correctness and attacks; not PQC migration cost",
    "source_in_repo": "paper/references_verified.md §6 [39]; paper/artifacts/related_work_matrix.csv",
}
THIS = {
    "study": "This study",
    "reference": "current repository",
    "venue_status": "this repository (JISA revision v2 branch)",
    "application_boundary": "x402 micropayment authorization (v1 X-PAYMENT envelope; v2 header names documented but not measured)",
    "measurement_environment": "local Anvil 1.10.1 (Prague), Solidity 0.8.24 optimizer 200; Python 3.12/3.13",
    "verifier_gas_boundary": "KAT gasleft delta + Anvil transaction receipt (EIP-7623 floor applied)",
    "x402_http_transport": "measured (header/body/fallback at 8,192-B local limit; Nginx 1.27 proxy sensitivity)",
    "facilitator_or_economics": "measured commitment + modeled direct-verifier economics; SVR / break-even",
    "reproducible_artifacts": "CSV/JSON/SVG + generating scripts in public GitHub repository",
    "source_in_repo": "paper/artifacts/*.csv; paper/draft_en.md",
}


def _row(meta: dict[str, str], **values: str) -> dict[str, str]:
    row = {field: "" for field in FIELDS}
    row.update(meta)
    row.update(values)
    return row


def build_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    # ---------------- Sie [26] ----------------
    rows += [
        _row(SIE, scheme_or_construction="ML-DSA-44", metric="Solidity verifier gas (optimized branch, KAT)",
             reported_value="1,192,929 gas", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="ML-DSA-44", metric="Solidity verifier gas (main branch)",
             reported_value="8,128,360 gas", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="Falcon-512", metric="Solidity verifier gas (NIST-compliant)",
             reported_value="4,818,843 gas", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="Falcon-512", metric="Solidity verifier gas (EVM-friendly variant)",
             reported_value="1,547,336 gas", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="ML-DSA-44", metric="Precompile-assumption record cost (EIP-8355)",
             reported_value="112,490 gas (8.7x ECDSA; calldata-floor dominated)", value_type="external_counterfactual",
             ecdsa_baseline_reported="8.7x ratio vs ECDSA (implicit ECDSA baseline; absolute value not reported in repo source)"),
        _row(SIE, scheme_or_construction="SLH-DSA (hash-based)", metric="Lower bound, data cost only",
             reported_value="at least 319,585 gas/record", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="Falcon-512", metric="Compressed signature bytes",
             reported_value="666 B (Table 1); the study text records 656 B for a variant encoding", value_type="external_reported",
             ecdsa_baseline_reported=NR),
        _row(SIE, scheme_or_construction="all", metric="Wire bytes / HTTP transport latency",
             reported_value=NR, value_type="not_reported"),
        _row(SIE, scheme_or_construction="all", metric="ECDSA baseline verifier gas",
             reported_value=NR, value_type="not_reported"),
    ]

    # ---------------- Virani [27] ----------------
    rows += [
        _row(VIRANI, scheme_or_construction="ML-DSA-44", metric="Verifier compute gas",
             reported_value="1,780,000–1,840,000 gas (307x ECDSA; calldata 59,712 reported separately)",
             value_type="external_reported", ecdsa_baseline_reported="307x ratio vs ECDSA"),
        _row(VIRANI, scheme_or_construction="Falcon-512", metric="Verifier compute gas",
             reported_value="965,000–990,000 gas (165x ECDSA)", value_type="external_reported",
             ecdsa_baseline_reported="165x ratio vs ECDSA"),
        _row(VIRANI, scheme_or_construction="SLH-DSA-128f", metric="Verifier compute gas",
             reported_value="349,000–621,000 gas (104x ECDSA)", value_type="external_reported",
             ecdsa_baseline_reported="104x ratio vs ECDSA"),
        _row(VIRANI, scheme_or_construction="all", metric="Precompile projection",
             reported_value="18–40x ECDSA", value_type="external_projection",
             ecdsa_baseline_reported="18–40x ratio vs ECDSA"),
        _row(VIRANI, scheme_or_construction="ECDSA", metric="ECDSA precompile baseline gas",
             reported_value="3,000 gas (G_ECDSA = G_precompile = 3,000 gas, §3.2)", value_type="external_reported",
             ecdsa_baseline_reported="3,000 gas"),
        _row(VIRANI, scheme_or_construction="all", metric="Architecture / verifier type",
             reported_value="PQSigAbstract modular architecture; two-stage verification (pre-validation + commitment binding)",
             value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(VIRANI, scheme_or_construction="all", metric="Latency / x402 transport",
             reported_value=NR, value_type="not_reported"),
    ]

    # ---------------- Kysil et al. [28] ----------------
    rows += [
        _row(KYSIL, scheme_or_construction="W-OTS+", metric="On-chain verifier gas",
             reported_value="222,114 gas", value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(KYSIL, scheme_or_construction="XMSS", metric="On-chain verifier gas",
             reported_value="4.36M gas", value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(KYSIL, scheme_or_construction="SPHINCS+", metric="On-chain verifier gas",
             reported_value="11.6M gas", value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(KYSIL, scheme_or_construction="all", metric="Hash primitive / standards compliance",
             reported_value="Keccak-based implementation; gas is not 1:1 comparable with FIPS-compliant verifiers",
             value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(KYSIL, scheme_or_construction="all", metric="Latency / x402 transport",
             reported_value=NR, value_type="not_reported"),
        _row(KYSIL, scheme_or_construction="all", metric="ECDSA baseline verifier gas",
             reported_value=NR, value_type="not_reported"),
    ]

    # ---------------- Mikhaiel & Ghadafi [40] ----------------
    rows += [
        _row(MIKHAIEL, scheme_or_construction="13 PQ/hybrid configurations", metric="Number of configurations compared",
             reported_value="13", value_type="external_reported", ecdsa_baseline_reported=NR),
        _row(MIKHAIEL, scheme_or_construction="PQ/hybrid schemes", metric="Signature and verification timing",
             reported_value="scheme-level timing reported; numeric values not recorded in repo source",
             value_type="not_reported", ecdsa_baseline_reported=NR),
        _row(MIKHAIEL, scheme_or_construction="PQ/hybrid schemes", metric="storage / ledger growth",
             reported_value="ledger-growth projections reported; numeric values not recorded in repo source",
             value_type="not_reported", ecdsa_baseline_reported=NR),
        _row(MIKHAIEL, scheme_or_construction="all", metric="Solidity verifier gas",
             reported_value=NR, value_type="not_reported"),
        _row(MIKHAIEL, scheme_or_construction="all", metric="x402 transport / facilitator economics",
             reported_value=NR, value_type="not_reported"),
    ]

    # ---------------- Wang et al. [39] ----------------
    rows += [
        _row(WANG, scheme_or_construction="x402 facilitators", metric="Facilitators analysed",
             reported_value="15 facilitators", value_type="external_reported", ecdsa_baseline_reported="not applicable"),
        _row(WANG, scheme_or_construction="x402", metric="Authorization correctness / execution safety",
             reported_value="empirical study of 15 facilitators (qualitative findings; numeric values not recorded in repo source)",
             value_type="not_reported", ecdsa_baseline_reported="not applicable"),
        _row(WANG, scheme_or_construction="x402", metric="PQC signature size / verifier gas / fee-to-value",
             reported_value=NR, value_type="not_reported", ecdsa_baseline_reported="not applicable"),
    ]

    # ---------------- This study ----------------
    rows += [
        _row(THIS, scheme_or_construction="ECDSA-secp256k1", metric="v1 X-PAYMENT header bytes",
             reported_value="577 B", value_type="this_repository_measured",
             verifier_gas_boundary="not applicable (transport)", ecdsa_baseline_reported="baseline"),
        _row(THIS, scheme_or_construction="ML-DSA-44", metric="v1 X-PAYMENT header bytes",
             reported_value="7,033 B", value_type="this_repository_measured",
             verifier_gas_boundary="not applicable (transport)", ecdsa_baseline_reported="577 B ECDSA header"),
        _row(THIS, scheme_or_construction="ML-DSA-65", metric="v1 X-PAYMENT header bytes",
             reported_value="9,745 B (exceeds 8,192-B local limit)", value_type="this_repository_measured",
             verifier_gas_boundary="not applicable (transport)", ecdsa_baseline_reported="577 B ECDSA header"),
        _row(THIS, scheme_or_construction="Falcon-512", metric="v1 X-PAYMENT header bytes",
             reported_value="3,157 B", value_type="this_repository_measured",
             verifier_gas_boundary="not applicable (transport)", ecdsa_baseline_reported="577 B ECDSA header"),
        _row(THIS, scheme_or_construction="Hybrid (ECDSA+ML-DSA-65)", metric="v1 X-PAYMENT header bytes",
             reported_value="9,917 B (exceeds 8,192-B local limit)", value_type="this_repository_measured",
             verifier_gas_boundary="not applicable (transport)", ecdsa_baseline_reported="577 B ECDSA header"),
        _row(THIS, scheme_or_construction="all five", metric="Signature bytes / public key bytes / hypothetical calldata bytes",
             reported_value="sig 65 / 2,420 / 3,309 / 655 / 3,374 B; pk 33 / 1,312 / 1,952 / 897 / 1,985 B; calldata 292 / 4,068 / 5,604 / 1,924 / 5,732 B (ECDSA / ML-DSA-44 / ML-DSA-65 / Falcon-512 / hybrid)",
             value_type="this_repository_measured", ecdsa_baseline_reported="ECDSA 65 B sig, 33 B pk, 292 B calldata"),
        _row(THIS, scheme_or_construction="ML-DSA-65 and hybrid", metric="HTTP 402 success at 8,192-B header limit",
             reported_value="header 0/1,000 success; body 1,000/1,000; header-fallback 1,000/1,000 (Wilson 95% CI 0.996173–1.0 for the 1,000/1,000 rows)",
             value_type="this_repository_measured", ecdsa_baseline_reported="ECDSA header 1,000/1,000"),
        _row(THIS, scheme_or_construction="all five", metric="HTTP 402 latency (body path, p50 / p95)",
             reported_value="ECDSA 7,430.95 / 31,714.03 µs; ML-DSA-44 8,358.95 / 32,251.73 µs; ML-DSA-65 12,330.60 / 33,901.61 µs; Falcon-512 (native) 1,915.35 / 4,380.94 µs; hybrid 18,306.80 / 42,843.65 µs",
             value_type="this_repository_measured", ecdsa_baseline_reported="ECDSA 7,430.95 / 31,714.03 µs"),
        _row(THIS, scheme_or_construction="ML-DSA-44 (ZKNOX full KAT verifier)", metric="Direct KAT verifier gas (gasleft delta)",
             reported_value="8,330,558 gas (3 valid KAT vectors)", value_type="this_repository_measured",
             verifier_gas_boundary="gasleft_delta_inside_verify_call (inlined, excludes tx/calldata)",
             ecdsa_baseline_reported="308.62x V0 ecrecover call (26,993 gas)"),
        _row(THIS, scheme_or_construction="ML-DSA-65 (VeriPQ SHAKE verifier)", metric="Direct KAT verifier gas (gasleft delta)",
             reported_value="31,050,059 gas (vector 0); valid vectors span 28,537,768–31,050,059 gas",
             value_type="this_repository_measured",
             verifier_gas_boundary="gasleft_delta_inside_verify_call (inlined, excludes tx/calldata)",
             ecdsa_baseline_reported="1,150.30x V0 ecrecover call (26,993 gas)"),
        _row(THIS, scheme_or_construction="Falcon-512 (ZKNOX full NIST KAT verifier)", metric="Direct KAT verifier gas (gasleft delta)",
             reported_value="3,896,364 gas (3 valid KAT vectors)", value_type="this_repository_measured",
             verifier_gas_boundary="gasleft_delta_inside_verify_call (inlined, excludes tx/calldata)",
             ecdsa_baseline_reported="not stated as a ratio in repo source"),
        _row(THIS, scheme_or_construction="ECDSA-secp256k1", metric="V0 ecrecover verify call / V0 settle transaction gas",
             reported_value="26,993 gas verify; 107,194 gas settle (calldata 356 B)", value_type="this_repository_measured",
             verifier_gas_boundary="measured Anvil transaction receipt",
             ecdsa_baseline_reported="baseline"),
        _row(THIS, scheme_or_construction="ML-DSA-44 / ML-DSA-65 / Falcon-512", metric="End-to-end verification transaction gas (this revision, measured)",
             reported_value="ML-DSA-44 8,384,643 gas (2,756 B input; plus one-time setKey 4,927,663 gas); ML-DSA-65 31,319,143 gas (8,548 B input); Falcon-512 3,935,714 gas (2,436 B input); ECDSA verify tx 26,993 gas (164 B input)",
             value_type="this_repository_measured",
             verifier_gas_boundary="Anvil (Prague) transaction receipt; EIP-7623 floor applied",
             ecdsa_baseline_reported="ECDSA verify tx 26,993 gas"),
        _row(THIS, scheme_or_construction="all five", metric="Modeled wire-calldata EIP-7623 transaction gas",
             reported_value="ECDSA 52,653; ML-DSA-44 8,416,454; ML-DSA-65 31,160,459; Falcon-512 3,948,052; hybrid 31,189,500 gas",
             value_type="this_repository_modeled",
             verifier_gas_boundary="21,000 + max(4*tokens + execution_gas, 10*tokens); execution from pqc_gas_real.csv",
             ecdsa_baseline_reported="ECDSA modeled 52,653 gas"),
        _row(THIS, scheme_or_construction="ML-DSA-65", metric="Block-limit / EIP-7825 flags",
             reported_value="measured tx 31,319,143 gas exceeds 30,000,000 block limit (out-of-gas at 30M; success at 36M) and exceeds EIP-7825 16,777,216 tx cap",
             value_type="this_repository_measured",
             verifier_gas_boundary="Anvil block-limit probes (30M / 36M / Osaka tx-cap)",
             ecdsa_baseline_reported="not applicable"),
        _row(THIS, scheme_or_construction="ML-DSA-65", metric="Commitment architecture boundaries",
             reported_value="V2 leaf commitment 46,097 gas; V3 N=100 batch 81,983 gas (819.83 gas/payment)",
             value_type="this_repository_measured",
             verifier_gas_boundary="measured Anvil transaction receipt",
             ecdsa_baseline_reported="V0 settle 107,194 gas"),
        _row(THIS, scheme_or_construction="all five", metric="ECDSA baseline / ratio summary",
             reported_value="ML-DSA-44 308.62x and ML-DSA-65 1,150.30x the V0 ecrecover call (26,993 gas)",
             value_type="this_repository_measured",
             verifier_gas_boundary="ratio over measured KAT gasleft deltas",
             ecdsa_baseline_reported="26,993 gas V0 ecrecover"),
    ]
    return rows


def render_markdown(rows: list[dict[str, str]]) -> str:
    def table(headers: list[str], body: list[list[str]]) -> str:
        lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
        for entry in body:
            lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in entry) + " |")
        return "\n".join(lines)

    lines: list[str] = []
    lines.append("# Quantitative related-work comparison (JISA revision v2)")
    lines.append("")
    lines.append(
        "Machine-readable companion: `paper/artifacts/related_work_quantitative.csv` "
        "(generated by `paper/scripts/related_work_quantitative.py`)."
    )
    lines.append("")
    lines.append(
        "**Extraction rule.** Every external number below is copied verbatim from "
        "`paper/references_verified.md` (which records the original source table/section) "
        "or from the manuscript `paper/draft_en.md`; rows for *This study* are copied from "
        "committed artifacts in `paper/artifacts/`. Any metric not recorded there is written "
        "as `not reported in repo source`. No number is inferred or re-estimated."
    )
    lines.append("")
    lines.append("## 1. Study-level metadata")
    lines.append("")
    body = []
    for meta in (SIE, VIRANI, KYSIL, MIKHAIEL, WANG, THIS):
        body.append(
            [
                meta["study"],
                meta["venue_status"],
                meta["application_boundary"],
                meta["verifier_gas_boundary"],
                meta["x402_http_transport"],
                meta["facilitator_or_economics"],
                meta["assumptions_or_trust_model"] if "assumptions_or_trust_model" in meta else NR,
                meta["reproducible_artifacts"],
            ]
        )
    lines.append(
        table(
            [
                "Study",
                "Venue / status",
                "Application boundary",
                "Verifier gas boundary",
                "x402 HTTP transport",
                "Facilitator / economics",
                "Assumptions / trust model",
                "Artifacts",
            ],
            body,
        )
    )
    lines.append("")
    lines.append("## 2. Verifier gas comparison")
    lines.append("")
    body = []
    for row in rows:
        if row["study"] == "This study":
            if "gas" not in row["metric"].lower():
                continue
        else:
            if "gas" not in row["metric"].lower() and "Verifier" not in row["metric"]:
                continue
        body.append(
            [
                row["study"],
                row["scheme_or_construction"],
                row["metric"],
                row["reported_value"],
                row["value_type"],
                row["measurement_environment"] or "",
                row["ecdsa_baseline_reported"],
            ]
        )
    lines.append(
        table(["Study", "Scheme / construction", "Metric", "Reported value", "Value type", "Environment", "ECDSA baseline"], body)
    )
    lines.append("")
    lines.append("## 3. Bytes, transport, and latency")
    lines.append("")
    body = []
    for row in rows:
        if row["study"] == "This study" and (
            "header" in row["metric"].lower()
            or "signature bytes" in row["metric"].lower()
            or "latency" in row["metric"].lower()
            or "http 402 success" in row["metric"].lower()
        ):
            body.append(
                [row["study"], row["scheme_or_construction"], row["metric"], row["reported_value"], row["value_type"]]
            )
    for row in rows:
        if row["study"] != "This study" and (
            "bytes" in row["metric"].lower() or "transport" in row["metric"].lower() or "latency" in row["metric"].lower()
        ):
            body.append(
                [row["study"], row["scheme_or_construction"], row["metric"], row["reported_value"], row["value_type"]]
            )
    lines.append(table(["Study", "Scheme / construction", "Metric", "Reported value", "Value type"], body))
    lines.append("")
    lines.append("## 4. Not reported in repo source (gaps that must not be filled by guessing)")
    lines.append("")
    body = []
    for row in rows:
        if row["value_type"] == "not_reported":
            body.append([row["study"], row["scheme_or_construction"], row["metric"]])
    lines.append(table(["Study", "Scheme / construction", "Metric"], body))
    lines.append("")
    lines.append("## 5. Study-level positioning notes")
    lines.append("")
    lines.append(
        "- **Sie [26]** is the closest PQC gas comparison (ML-DSA-44 1,192,929–8,128,360 gas; "
        "Falcon-512 4,818,843 / 1,547,336 gas), but targets IoT data authentication and Merkle-root "
        "anchoring rather than x402 authorization and settlement. The EIP-8355 precompile row "
        "(112,490 gas, 8.7× ECDSA) is an assumption of that study, not a measured precompile."
    )
    lines.append(
        "- **Virani [27]** reports compute gas in evmone 0.12 / Solidity 0.8.24 for ML-DSA-44, "
        "Falcon-512 and SLH-DSA-128f, with an explicit 3,000-gas ECDSA precompile baseline; it is a "
        "modular verifier architecture study, not an x402 transport study."
    )
    lines.append(
        "- **Kysil et al. [28]** reports the lowest absolute on-chain verifier numbers (W-OTS+ 222,114 gas; "
        "XMSS 4.36M; SPHINCS+ 11.6M), but uses Keccak-based constructions and concludes that the "
        "optimistic (naysayer) mode trades gas for an additional trust assumption — the same trade-off "
        "that this paper quantifies for x402 commitment architectures."
    )
    lines.append(
        "- **Mikhaiel & Ghadafi [40]** compare 13 PQ/hybrid configurations on signature, verification, "
        "storage and ledger growth at the scheme level; they do not measure Solidity verifier gas or "
        "x402 transport."
    )
    lines.append(
        "- **Wang et al. [39]** study facilitator correctness and x402 attacks across 15 facilitators; "
        "they do not measure PQC signature sizes, verifier gas, or fee-to-value."
    )
    lines.append(
        "- **This study** is the only row that supplies (i) measured x402 HTTP byte/transport boundaries "
        "for five signature schemes, (ii) measured Solidity KAT verifier gas plus end-to-end Anvil "
        "transaction gas with EIP-7623 decomposition, and (iii) a fee-to-value / break-even chain. "
        "It does not claim the lowest verifier gas and leaves precompile (V4) rows as assumptions."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-csv", type=Path, default=Path("paper/artifacts/related_work_quantitative.csv"))
    parser.add_argument("--out-md", type=Path, default=Path("paper/docs/related_work_comparison_v2.md"))
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    rows = build_rows()
    csv_path = args.out_csv if args.out_csv.is_absolute() else repo_root / args.out_csv
    md_path = args.out_md if args.out_md.is_absolute() else repo_root / args.out_md
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS), extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in FIELDS})
    md_path.write_text(render_markdown(rows), encoding="utf-8", newline="\n")
    print(f"wrote {len(rows)} rows to {csv_path.relative_to(repo_root)} and {md_path.relative_to(repo_root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

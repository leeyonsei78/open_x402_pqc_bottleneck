"""Generate the qualitative related-work comparison artifact."""

from __future__ import annotations

import csv
from pathlib import Path


FIELDS = (
    "study",
    "reference",
    "application",
    "wire_http",
    "evm_pqc_gas",
    "economics",
    "live_server",
    "reproducible_artifacts",
    "scope_note",
)

ROWS = (
    {
        "study": "This study",
        "reference": "current repository",
        "application": "x402 micropayment authorization",
        "wire_http": "measured",
        "evm_pqc_gas": "measured KAT + proxy boundary",
        "economics": "measured commitment + modeled direct-verifier scenario",
        "live_server": "FastAPI, Node, Nginx",
        "reproducible_artifacts": "CSV/JSON + scripts",
        "scope_note": "End-to-end transport, gas, latency, and fee-to-value chain",
    },
    {
        "study": "Sie",
        "reference": "[26]",
        "application": "IoT data authentication and Merkle anchoring",
        "wire_http": "not reported",
        "evm_pqc_gas": "reported verifier comparisons",
        "economics": "calldata/precompile sensitivity",
        "live_server": "not reported",
        "reproducible_artifacts": "external study",
        "scope_note": "Closest PQC gas comparison, different application boundary",
    },
    {
        "study": "Virani",
        "reference": "[27]",
        "application": "modular Ethereum PQC verification",
        "wire_http": "not reported",
        "evm_pqc_gas": "architecture/implementation study",
        "economics": "not x402-specific",
        "live_server": "not reported",
        "reproducible_artifacts": "external study",
        "scope_note": "Verifier modularity rather than payment transport",
    },
    {
        "study": "Kysil et al.",
        "reference": "[28]",
        "application": "post-quantum signature verification on Ethereum",
        "wire_http": "not reported",
        "evm_pqc_gas": "reported verifier study",
        "economics": "not x402-specific",
        "live_server": "not reported",
        "reproducible_artifacts": "external study",
        "scope_note": "Algorithm/encoding efficiency without x402 round trips",
    },
    {
        "study": "Mikhaiel & Ghadafi",
        "reference": "[40]",
        "application": "blockchain post-quantum and hybrid signature migration",
        "wire_http": "not reported",
        "evm_pqc_gas": "scheme-level timing, not Solidity verifier gas",
        "economics": "ledger-growth projections",
        "live_server": "not reported",
        "reproducible_artifacts": "arXiv preprint",
        "scope_note": "Cross-chain size/performance study; no x402 transport or EVM KAT boundary",
    },
    {
        "study": "Coinbase x402",
        "reference": "[31]",
        "application": "HTTP payment protocol",
        "wire_http": "protocol specification",
        "evm_pqc_gas": "not reported",
        "economics": "not reported",
        "live_server": "reference implementation",
        "reproducible_artifacts": "external specification",
        "scope_note": "Protocol semantics; not a PQC migration benchmark",
    },
    {
        "study": "x402 security/agent studies",
        "reference": "[32]-[35]",
        "application": "attacks, agent spending, and safeguards",
        "wire_http": "security/behavior focus",
        "evm_pqc_gas": "not reported",
        "economics": "policy/agent focus",
        "live_server": "varies",
        "reproducible_artifacts": "external studies/tools",
        "scope_note": "Security and agent behavior rather than PQC cost chain",
    },
    {
        "study": "Wang et al.",
        "reference": "[39]",
        "application": "facilitator-mediated x402 security",
        "wire_http": "live deployment study",
        "evm_pqc_gas": "not reported",
        "economics": "ecosystem risk and gas-abuse analysis",
        "live_server": "15 facilitators",
        "reproducible_artifacts": "USENIX artifact appendix",
        "scope_note": "Operational correctness and attacks; not PQC migration cost",
    },
)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    output = repo_root / "paper" / "artifacts" / "related_work_matrix.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ROWS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

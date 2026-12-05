"""Run M2 Anvil gas traces and HTTP 402 T1/T2 measurements."""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import time
from pathlib import Path
from statistics import fmean, pstdev
from typing import Any

from benchmarks.common import (
    append_manifest,
    derive_seed,
    git_state,
    percentile,
    utc_now,
    wilson_interval,
    write_csv,
)
from simulator.http402 import Facilitator, ResourceApplication, fixture_payment
from simulator.signing import BackendUnavailable, SCHEMES, make_signer
from eth_utils import keccak

ANVIL_PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
SCHEME_TAGS = {scheme: "0x" + keccak(text=scheme).hex() for scheme in SCHEMES}
TAG_TO_SCHEME = {tag.lower(): scheme for scheme, tag in SCHEME_TAGS.items()}

GAS_FIELDS = (
    "variant",
    "scheme",
    "n_batch",
    "g_verify",
    "g_settle",
    "g_total",
    "g_verify_p05",
    "g_verify_p50",
    "g_verify_p95",
    "g_settle_p05",
    "g_settle_p50",
    "g_settle_p95",
    "tx_hash_sample",
    "calldata_bytes",
    "verify_calldata_bytes",
    "verification_mode",
    "status",
)

HTTP_FIELDS = (
    "scheme",
    "backend",
    "transport",
    "n",
    "success_count",
    "success_rate",
    "success_ci_low",
    "success_ci_high",
    "header_exceed_count",
    "header_exceed_rate",
    "header_ci_low",
    "header_ci_high",
    "mean_us",
    "sd_us",
    "p50_us",
    "p95_us",
    "verify_mean_us",
    "header_bytes",
    "body_bytes",
    "fallback_count",
    "status",
)


def _start_anvil(repo_root: Path) -> subprocess.Popen[str]:
    env = os.environ.copy()
    env["ANVIL_PRIVATE_KEY"] = ANVIL_PRIVATE_KEY
    process = subprocess.Popen(
        ["anvil", "--port", "8545", "--chain-id", "31337", "--silent"],
        cwd=repo_root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        probe = subprocess.run(
            ["cast", "chain-id", "--rpc-url", "http://127.0.0.1:8545"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0 and probe.stdout.strip() == "31337":
            return process
        time.sleep(0.25)
    process.terminate()
    raise RuntimeError("Anvil did not become ready")


def _run_gas_script(
    repo_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    contracts = repo_root / "contracts"
    env = os.environ.copy()
    env["ANVIL_PRIVATE_KEY"] = ANVIL_PRIVATE_KEY
    process = _start_anvil(repo_root)
    try:
        result = subprocess.run(
            [
                "forge",
                "script",
                "script/M2Gas.s.sol:M2GasScript",
                "--rpc-url",
                "http://127.0.0.1:8545",
                "--broadcast",
                "--start-fresh",
                "--skip-simulation",
            ],
            cwd=contracts,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stdout + "\n" + result.stderr)
        path = contracts / "broadcast" / "M2Gas.s.sol" / "31337" / "run-latest.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload["transactions"], payload["receipts"]
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


def _hex_int(value: str) -> int:
    return int(value, 16) if value.startswith("0x") else int(value)


def _gas(receipt: dict[str, Any]) -> int:
    return _hex_int(str(receipt["gasUsed"]))


def _input_bytes(transaction: dict[str, Any]) -> int:
    return max(
        0, (len(str(transaction.get("transaction", {}).get("input", ""))) - 2) // 2
    )


def _summary(values: list[int]) -> tuple[int, int, int]:
    return (
        int(round(percentile(values, 0.05))),
        int(round(percentile(values, 0.50))),
        int(round(percentile(values, 0.95))),
    )


def _gas_rows(
    transactions: list[dict[str, Any]], receipts: list[dict[str, Any]]
) -> list[dict[str, object]]:
    """Join forge transactions and receipts into deterministic gas rows."""

    records = [
        {
            "tx": tx,
            "receipt": receipt,
            "gas": _gas(receipt),
            "calldata": _input_bytes(tx),
            "hash": receipt.get("transactionHash", tx.get("hash", "")),
        }
        for tx, receipt in zip(transactions, receipts)
    ]
    v0_verify = [
        record
        for record in records
        if (record["tx"].get("function") or "").startswith("verify(bytes32,uint8")
    ]
    v0_settle = [
        record
        for record in records
        if (record["tx"].get("function") or "").startswith("settle(")
    ]
    rows: list[dict[str, object]] = []
    pqc_schemes = [scheme for scheme in SCHEMES if scheme != "ecdsa-secp256k1"]
    verify_by_scheme: dict[str, list[dict[str, Any]]] = {
        scheme: [] for scheme in pqc_schemes
    }
    for record in records:
        function = record["tx"].get("function") or ""
        arguments = record["tx"].get("arguments") or []
        if (
            function.startswith("verify(bytes32,bytes,bytes,bytes,uint256)")
            and arguments
        ):
            scheme = TAG_TO_SCHEME.get(str(arguments[0]).lower())
            if scheme:
                verify_by_scheme[scheme].append(record)

    def add_row(
        variant: str,
        scheme: str,
        n_batch: int,
        verify_records: list[dict[str, Any]],
        settle_records: list[dict[str, Any]],
        mode: str,
    ) -> None:
        verify_gas = [int(record["gas"]) for record in verify_records] or [0]
        settle_gas = [int(record["gas"]) for record in settle_records] or [0]
        verify_p05, verify_p50, verify_p95 = _summary(verify_gas)
        settle_p05, settle_p50, settle_p95 = _summary(settle_gas)
        sample = settle_records[0] if settle_records else verify_records[0]
        rows.append(
            {
                "variant": variant,
                "scheme": scheme,
                "n_batch": n_batch,
                "g_verify": verify_p50,
                "g_settle": settle_p50,
                "g_total": verify_p50 + settle_p50,
                "g_verify_p05": verify_p05,
                "g_verify_p50": verify_p50,
                "g_verify_p95": verify_p95,
                "g_settle_p05": settle_p05,
                "g_settle_p50": settle_p50,
                "g_settle_p95": settle_p95,
                "tx_hash_sample": sample["hash"],
                "calldata_bytes": sample["calldata"],
                "verify_calldata_bytes": (
                    verify_records[0]["calldata"] if verify_records else 0
                ),
                "verification_mode": mode,
                "status": "measured",
            }
        )

    add_row("V0", "ecdsa-secp256k1", 1, v0_verify, v0_settle, "ecrecover")
    for scheme, records_for_scheme in verify_by_scheme.items():
        add_row(
            "V1", scheme, 1, records_for_scheme, records_for_scheme, "proxy_workload"
        )

    leaf_records: dict[str, list[dict[str, Any]]] = {
        scheme: [] for scheme in pqc_schemes
    }
    batch_records: dict[tuple[str, int], list[dict[str, Any]]] = {}
    proof_records: dict[tuple[str, int], list[dict[str, Any]]] = {}
    roots: dict[str, int] = {}
    for record in records:
        function = record["tx"].get("function") or ""
        args = record["tx"].get("arguments") or []
        if function.startswith("commitLeafForScheme") and args:
            scheme = TAG_TO_SCHEME.get(str(args[0]).lower())
            if scheme:
                leaf_records[scheme].append(record)
        elif function.startswith("commitBatchForScheme") and len(args) >= 3:
            scheme = TAG_TO_SCHEME.get(str(args[0]).lower())
            if scheme:
                n_batch = int(args[2])
                batch_records.setdefault((scheme, n_batch), []).append(record)
                roots[str(args[1]).lower()] = n_batch
        elif function.startswith("verifyAndRecordForScheme") and len(args) >= 2:
            scheme = TAG_TO_SCHEME.get(str(args[0]).lower())
            if scheme:
                n_batch = roots.get(str(args[1]).lower())
                if n_batch is not None:
                    proof_records.setdefault((scheme, n_batch), []).append(record)

    for scheme, leaf_samples in leaf_records.items():
        add_row("V2", scheme, 1, [], leaf_samples, "offchain_pqc_leaf")
    for key, commit_samples in batch_records.items():
        scheme, n_batch = key
        add_row(
            "V3",
            scheme,
            n_batch,
            proof_records.get(key, []),
            commit_samples,
            "merkle_inclusion",
        )
    variant_order = {"V0": 0, "V1": 1, "V2": 2, "V3": 3}
    scheme_order = {scheme: index for index, scheme in enumerate(SCHEMES)}
    rows.sort(
        key=lambda row: (
            variant_order[str(row["variant"])],
            scheme_order[str(row["scheme"])],
            int(row["n_batch"]),
        )
    )
    return rows


def _http_summary(
    scheme: str,
    transport: str,
    n: int,
    seed: int,
) -> tuple[dict[str, object], list[float]]:
    signer = make_signer(scheme, "auto")
    keypair = signer.keygen(derive_seed(seed, 0, "http-fixture"))
    payment = fixture_payment(signer, keypair, "0.10", 1, seed)
    application = ResourceApplication(
        Facilitator(signer, keypair.public_key),
        "header" if transport.startswith("header") else "body",
    )
    application.start()
    try:
        for _ in range(50):
            application.round_trip(payment, fallback=transport == "header-fallback")
        results = [
            application.round_trip(payment, fallback=transport == "header-fallback")
            for _ in range(n)
        ]
    finally:
        application.close()
    elapsed = [result.elapsed_us for result in results]
    successes = sum(result.status == 200 for result in results)
    initial_header_statuses = [result.header_attempt_status for result in results]
    exceeds = sum(status == 431 for status in initial_header_statuses)
    success_low, success_high = wilson_interval(successes, n)
    exceed_low, exceed_high = wilson_interval(exceeds, n)
    verify_values = [result.verify_us for result in results if result.verify_us > 0]
    row = {
        "scheme": scheme,
        "backend": signer.backend,
        "transport": transport,
        "n": n,
        "success_count": successes,
        "success_rate": f"{successes / n:.6f}",
        "success_ci_low": f"{success_low:.6f}",
        "success_ci_high": f"{success_high:.6f}",
        "header_exceed_count": exceeds,
        "header_exceed_rate": f"{exceeds / n:.6f}",
        "header_ci_low": f"{exceed_low:.6f}",
        "header_ci_high": f"{exceed_high:.6f}",
        "mean_us": f"{fmean(elapsed):.6f}",
        "sd_us": f"{pstdev(elapsed):.6f}",
        "p50_us": f"{percentile(elapsed, 0.50):.6f}",
        "p95_us": f"{percentile(elapsed, 0.95):.6f}",
        "verify_mean_us": f"{fmean(verify_values):.6f}" if verify_values else "",
        "header_bytes": len(b"X-PAYMENT: " + base64.b64encode(payment) + b"\r\n"),
        "body_bytes": len(payment),
        "fallback_count": sum(result.fallback_used for result in results),
        "status": "measured",
    }
    return row, elapsed


def run(
    repo_root: Path,
    n: int = 1_000,
    seed: int = 42,
    gas_output: Path | None = None,
    http_output: Path | None = None,
    metrics_output: Path | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    if n < 1_000:
        raise ValueError("M2 latency runs require --n >= 1000")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    transactions, receipts = _run_gas_script(repo_root)
    gas_rows = _gas_rows(transactions, receipts)
    http_rows: list[dict[str, object]] = []
    raw_latency: dict[str, list[float]] = {}
    for scheme in SCHEMES:
        try:
            for transport in ("header", "body", "header-fallback"):
                row, elapsed = _http_summary(scheme, transport, n, seed)
                http_rows.append(row)
                raw_latency[f"{scheme}:{transport}"] = elapsed
        except BackendUnavailable as exc:
            http_rows.append(
                {
                    "scheme": scheme,
                    "backend": "unavailable",
                    "transport": "all",
                    "n": 0,
                    "status": f"unavailable: {exc}",
                }
            )
    http_rows.sort(
        key=lambda row: (SCHEMES.index(str(row["scheme"])), str(row["transport"]))
    )
    artifact_dir = repo_root / "paper" / "artifacts"
    gas_output = gas_output or artifact_dir / "gas_table.csv"
    http_output = http_output or artifact_dir / "http402.csv"
    metrics_output = metrics_output or artifact_dir / "m2_metrics.json"
    write_csv(gas_output, GAS_FIELDS, gas_rows)
    write_csv(http_output, HTTP_FIELDS, http_rows)
    metrics_output.write_text(
        json.dumps(
            {
                "generated_by": "simulator/m2_runner.py",
                "dirty_before": dirty_before,
                "git_commit": commit,
                "gas_rows": gas_rows,
                "http_rows": http_rows,
                "raw_latency_us": raw_latency,
                "anvil": {"rpc": "http://127.0.0.1:8545", "chain_id": 31337},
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
            "run_id": f"{started_at}-m2-n{n}-s{seed}",
            "backend": "python",
            "params": {
                "seed": seed,
                "n": n,
                "warmup": 50,
                "p_gas_gwei": None,
                "p_eth_usd": None,
            },
            "artifacts": [
                str(gas_output.relative_to(repo_root)),
                str(http_output.relative_to(repo_root)),
                str(metrics_output.relative_to(repo_root)),
            ],
            "started_at": started_at,
            "notes": {
                "v1_verification_mode": "proxy_workload_not_pqc",
                "anvil": "local_only",
            },
        },
        dirty_before,
        commit,
    )
    return gas_rows, http_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    gas_rows, http_rows = run(repo_root, args.n, args.seed)
    print(
        json.dumps({"gas_rows": len(gas_rows), "http_rows": len(http_rows)}, indent=2)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

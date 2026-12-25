"""Shared deterministic measurements and x402 byte-accounting helpers."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import platform
import statistics
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Mapping, Sequence

OPS: tuple[str, ...] = ("keygen", "sign", "verify")
GENERATED_ARTIFACT_NAMES = {
    "microbench.csv",
    "microbench_replication_seed7.csv",
    "microbench_replication_seed123.csv",
    "microbench_native.csv",
    "microbench_native_replication2.csv",
    "size_table.csv",
    "run_manifest.json",
    "artifact_provenance.json",
    "gas_table.csv",
    "pqc_gas_real.csv",
    "pqc_gas_robustness.json",
    "pqc_verifier_provenance.json",
    "pqc_gas_tx_decompose.csv",
    "pqc_gas_tx_decompose.json",
    "l1_l2_eip7623_sensitivity.csv",
    "http402.csv",
    "http402_live.csv",
    "http402_proxy_sensitivity.csv",
    "http402_proxy_sensitivity_seed7.csv",
    "http402_proxy_sensitivity_seed123.csv",
    "related_work_matrix.csv",
    "m2_metrics.json",
    "m3_metrics.json",
    "economics.csv",
    "break_even.csv",
    "latency.csv",
    "v4_assumptions.json",
    "hypotheses.json",
    "fig_fee_to_value.svg",
    "fig_latency.svg",
    "reviewer_risk_summary.json",
}


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def derive_seed(seed: int, index: int, label: str) -> bytes:
    """Derive a stable 32-byte seed for one benchmark sample."""

    material = f"x402-pqc|{seed}|{index}|{label}".encode("utf-8")
    return hashlib.sha256(material).digest()


def payload_for(seed: int, index: int) -> bytes:
    """Return a deterministic synthetic payment authorization payload."""

    return hashlib.sha256(f"x402-payment|{seed}|{index}".encode("ascii")).digest()


def percentile(values: Sequence[float], fraction: float) -> float:
    """Compute an inclusive percentile without a third-party dependency."""

    if not values:
        raise ValueError("percentile requires at least one value")
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * weight


def wilson_interval(
    successes: int, trials: int, z: float = 1.96
) -> tuple[float, float]:
    """Return a Wilson score interval for a proportion."""

    if trials <= 0:
        return 0.0, 0.0
    proportion = successes / trials
    denominator = 1 + (z * z / trials)
    centre = proportion + (z * z / (2 * trials))
    radius = (
        z
        * ((proportion * (1 - proportion) / trials) + (z * z / (4 * trials * trials)))
        ** 0.5
    )
    return (centre - radius) / denominator, (centre + radius) / denominator


def summarize_us(times_ns: Iterable[int]) -> dict[str, float]:
    """Summarize nanosecond samples in microseconds."""

    values = [sample / 1_000 for sample in times_ns]
    return {
        "mean_us": statistics.fmean(values),
        "sd_us": statistics.pstdev(values),
        "p50_us": percentile(values, 0.50),
        "p95_us": percentile(values, 0.95),
    }


def padded_32(length: int) -> int:
    """Return ABI word-padded byte length."""

    return ((length + 31) // 32) * 32


def payment_json(signature: bytes, public_key: bytes, scheme: str) -> bytes:
    """Serialize a fixed-shape x402 payment envelope."""

    envelope = {
        "from": "0x" + "11" * 20,
        "nonce": "0x" + "22" * 32,
        "publicKey": base64.b64encode(public_key).decode("ascii"),
        "scheme": scheme,
        "signature": base64.b64encode(signature).decode("ascii"),
        "to": "0x" + "33" * 20,
        "validAfter": 0,
        "validBefore": 2_000_000_000,
        "value": "1",
    }
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True).encode("utf-8")


def header_bytes(signature: bytes, public_key: bytes, scheme: str) -> int:
    """Count an x402 ``X-PAYMENT`` header line including CRLF."""

    encoded = base64.b64encode(payment_json(signature, public_key, scheme))
    return len(b"X-PAYMENT: " + encoded + b"\r\n")


def calldata_bytes(signature: bytes, public_key: bytes, scheme: str) -> int:
    """Count ABI calldata for EIP-3009 or a PQC bytes-based transfer.

    ECDSA uses the nine static EIP-3009 arguments.  PQC and Hybrid use a
    local-only hypothetical function with six static authorization fields and
    two dynamic ``bytes`` arguments for signature and public key.
    """

    selector = 4
    if scheme == "ecdsa-secp256k1":
        return selector + (9 * 32)
    heads_and_lengths = (8 * 32) + (2 * 32)
    return (
        selector
        + heads_and_lengths
        + padded_32(len(signature))
        + padded_32(len(public_key))
    )


def write_csv(
    path: Path, fieldnames: Sequence[str], rows: Sequence[Mapping[str, object]]
) -> None:
    """Write a deterministic LF-terminated CSV artifact."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(fieldnames),
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def git_state(repo_root: Path) -> tuple[str, bool]:
    """Return HEAD and whether the tree was dirty before artifact creation."""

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
    status = [
        line
        for line in raw_status
        if Path(line[3:].replace("/", os.sep)).name not in GENERATED_ARTIFACT_NAMES
    ]
    return commit, bool(status)


def command_version(command: str, repo_root: Path) -> str:
    """Best-effort version capture for the run manifest."""

    try:
        result = subprocess.run(
            [command, "--version"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return f"unavailable: {exc}"
    first_line = (result.stdout or result.stderr).splitlines()
    return first_line[0] if first_line else f"exit={result.returncode}"


def append_manifest(
    repo_root: Path,
    entry: Mapping[str, object],
    dirty_before: bool,
    commit: str,
) -> None:
    """Append one run record without destroying previous experiment records."""

    path = repo_root / "paper" / "artifacts" / "run_manifest.json"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        records = existing if isinstance(existing, list) else [existing]
    else:
        records = []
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

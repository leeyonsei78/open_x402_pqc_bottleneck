"""Measure installed ML-DSA-87 and SLH-DSA schemes plus modeled EIP-7623 bytes."""

from __future__ import annotations

import argparse
import importlib
import statistics
import time
from pathlib import Path
from typing import Any

from benchmarks.common import derive_seed, percentile, write_csv
from benchmarks.p1_common import append_p1_manifest, p1_git_state

INTRINSIC_GAS = 21_000
STANDARD_TOKEN_COST = 4
TOTAL_COST_FLOOR_PER_TOKEN = 10
DEFAULT_N = 100
DEFAULT_WARMUP = 50

SCHEMES: tuple[tuple[str, str, str], ...] = (
    ("ML-DSA-87", "pqcrypto.sign.ml_dsa_87", "ML-DSA-87"),
    (
        "SLH-DSA-SHA2-128s",
        "pqcrypto.sign.sphincs_sha2_128s_simple",
        "SLH-DSA-SHA2-128s-simple",
    ),
    (
        "SLH-DSA-SHA2-128f",
        "pqcrypto.sign.sphincs_sha2_128f_simple",
        "SLH-DSA-SHA2-128f-simple",
    ),
)

OPERATIONS = ("keygen", "sign", "verify")
FIELDNAMES = (
    "scheme",
    "parameter_set",
    "backend",
    "status",
    "not_run_reason",
    "n",
    "warmup",
    "pk_bytes",
    "sk_bytes",
    "sig_bytes_p50",
    "sig_bytes_p95",
    "sig_bytes_max",
    "keygen_mean_us",
    "keygen_sd_us",
    "keygen_p50_us",
    "keygen_p95_us",
    "sign_mean_us",
    "sign_sd_us",
    "sign_p50_us",
    "sign_p95_us",
    "verify_mean_us",
    "verify_sd_us",
    "verify_p50_us",
    "verify_p95_us",
    "verify_ok",
    "size_status",
    "latency_status",
    "calldata_bytes",
    "calldata_zero_bytes",
    "calldata_nonzero_bytes",
    "eip7623_tokens",
    "legacy_calldata_gas",
    "eip7623_floor_gas",
    "eip7623_calldata_gas",
    "eip7623_total_gas_execution_zero",
    "eip7623_floor_binds_execution_zero",
    "calldata_status",
    "eip7623_status",
    "calldata_model",
    "execution_gas_assumption",
)


def _summary(samples_ns: list[int]) -> tuple[float, float, float, float]:
    values = [sample / 1_000 for sample in samples_ns]
    return (
        statistics.fmean(values),
        statistics.pstdev(values),
        percentile(values, 0.50),
        percentile(values, 0.95),
    )


def padded_32(length: int) -> int:
    """Return ABI word padding for one dynamic bytes value."""

    return ((length + 31) // 32) * 32


def modeled_calldata(signature: bytes, public_key: bytes) -> bytes:
    """Build the fixed-shape hypothetical PQC transfer calldata fixture."""

    selector = b"\x12\x34\x56\x78"
    heads_and_lengths = b"\x01" * (10 * 32)
    return (
        selector
        + heads_and_lengths
        + signature
        + b"\x00" * (padded_32(len(signature)) - len(signature))
        + public_key
        + b"\x00" * (padded_32(len(public_key)) - len(public_key))
    )


def eip7623_model(calldata: bytes) -> dict[str, int | bool]:
    """Return the modeled EIP-7623 calldata-only lower-bound components."""

    zero_bytes = calldata.count(0)
    nonzero_bytes = len(calldata) - zero_bytes
    tokens = zero_bytes + (4 * nonzero_bytes)
    legacy = STANDARD_TOKEN_COST * tokens
    floor = TOTAL_COST_FLOOR_PER_TOKEN * tokens
    calldata_gas = max(legacy, floor)
    return {
        "calldata_bytes": len(calldata),
        "zero_bytes": zero_bytes,
        "nonzero_bytes": nonzero_bytes,
        "tokens": tokens,
        "legacy_calldata_gas": legacy,
        "floor_gas": floor,
        "calldata_gas": calldata_gas,
        "total_gas_execution_zero": INTRINSIC_GAS + calldata_gas,
        "floor_binds_execution_zero": floor > legacy,
    }


def _time_calls(functions: list[Any]) -> list[int]:
    samples: list[int] = []
    for function in functions:
        started = time.perf_counter_ns()
        function()
        samples.append(time.perf_counter_ns() - started)
    return samples


def _not_run_row(
    scheme: str, parameter_set: str, reason: str, n: int, warmup: int
) -> dict[str, object]:
    row = {field: "" for field in FIELDNAMES}
    row.update(
        {
            "scheme": scheme,
            "parameter_set": parameter_set,
            "backend": "pqcrypto",
            "status": "not_run",
            "not_run_reason": reason,
            "n": n,
            "warmup": warmup,
            "size_status": "not_run",
            "latency_status": "not_run",
            "calldata_status": "not_run",
            "eip7623_status": "not_run",
        }
    )
    return row


def _measure_scheme(
    scheme: str,
    module_name: str,
    parameter_set: str,
    n: int,
    warmup: int,
    seed: int,
) -> dict[str, object]:
    try:
        algorithm = importlib.import_module(module_name)
    except (ImportError, ModuleNotFoundError) as exc:
        return _not_run_row(scheme, parameter_set, str(exc), n, warmup)

    keygen_samples = _time_calls(
        [algorithm.generate_keypair for _ in range(warmup + n)]
    )
    fixture_public, fixture_secret = algorithm.generate_keypair()
    payloads = [
        derive_seed(seed, index, f"p1-{scheme}-payload") for index in range(warmup + n)
    ]
    sign_samples: list[int] = []
    signatures: list[bytes] = []
    for payload in payloads:
        started = time.perf_counter_ns()
        signatures.append(algorithm.sign(fixture_secret, payload))
        sign_samples.append(time.perf_counter_ns() - started)
    verify_samples: list[int] = []
    verify_results: list[bool] = []
    for payload, signature in zip(payloads, signatures):
        started = time.perf_counter_ns()
        verify_results.append(
            bool(algorithm.verify(fixture_public, payload, signature))
        )
        verify_samples.append(time.perf_counter_ns() - started)
    measured_signatures = signatures[warmup:]
    measured_keygen = keygen_samples[warmup:]
    measured_sign = sign_samples[warmup:]
    measured_verify = verify_samples[warmup:]
    if not all(verify_results):
        return _not_run_row(
            scheme,
            parameter_set,
            "signature verification failed during measured fixture",
            n,
            warmup,
        )
    keygen = _summary(measured_keygen)
    sign = _summary(measured_sign)
    verify = _summary(measured_verify)
    sizes = [len(signature) for signature in measured_signatures]
    representative = measured_signatures[len(measured_signatures) // 2]
    model = eip7623_model(modeled_calldata(representative, fixture_public))
    row: dict[str, object] = {
        "scheme": scheme,
        "parameter_set": parameter_set,
        "backend": "pqcrypto",
        "status": "measured",
        "not_run_reason": "",
        "n": n,
        "warmup": warmup,
        "pk_bytes": len(fixture_public),
        "sk_bytes": len(fixture_secret),
        "sig_bytes_p50": int(round(percentile(sizes, 0.50))),
        "sig_bytes_p95": int(round(percentile(sizes, 0.95))),
        "sig_bytes_max": max(sizes),
        "keygen_mean_us": f"{keygen[0]:.6f}",
        "keygen_sd_us": f"{keygen[1]:.6f}",
        "keygen_p50_us": f"{keygen[2]:.6f}",
        "keygen_p95_us": f"{keygen[3]:.6f}",
        "sign_mean_us": f"{sign[0]:.6f}",
        "sign_sd_us": f"{sign[1]:.6f}",
        "sign_p50_us": f"{sign[2]:.6f}",
        "sign_p95_us": f"{sign[3]:.6f}",
        "verify_mean_us": f"{verify[0]:.6f}",
        "verify_sd_us": f"{verify[1]:.6f}",
        "verify_p50_us": f"{verify[2]:.6f}",
        "verify_p95_us": f"{verify[3]:.6f}",
        "verify_ok": sum(verify_results[warmup:]),
        "size_status": "measured",
        "latency_status": "measured",
        "calldata_status": "modeled_from_measured_fixture",
        "eip7623_status": "modeled",
        "calldata_model": "selector + 10 ABI words + padded signature/publicKey bytes",
        "execution_gas_assumption": "0; calldata-only lower bound, not a transaction measurement",
    }
    row.update(
        {
            "calldata_bytes": model["calldata_bytes"],
            "calldata_zero_bytes": model["zero_bytes"],
            "calldata_nonzero_bytes": model["nonzero_bytes"],
            "eip7623_tokens": model["tokens"],
            "legacy_calldata_gas": model["legacy_calldata_gas"],
            "eip7623_floor_gas": model["floor_gas"],
            "eip7623_calldata_gas": model["calldata_gas"],
            "eip7623_total_gas_execution_zero": model["total_gas_execution_zero"],
            "eip7623_floor_binds_execution_zero": model["floor_binds_execution_zero"],
        }
    )
    return row


def run(
    repo_root: Path,
    n: int,
    warmup: int,
    seed: int,
    output: Path,
) -> list[dict[str, object]]:
    if n < 100:
        raise ValueError("P1 requires --n >= 100")
    if warmup < 50:
        raise ValueError("P1 requires --warmup >= 50")
    commit, dirty_before = p1_git_state(repo_root)
    rows = [
        _measure_scheme(scheme, module, parameter, n, warmup, seed)
        for scheme, module, parameter in SCHEMES
    ]
    write_csv(output, FIELDNAMES, rows)
    append_p1_manifest(
        repo_root,
        {
            "run_id": f"p1-extended-schemes-n{n}-s{seed}",
            "experiment": "pqc_extended_schemes",
            "backend": "pqcrypto",
            "params": {
                "n": n,
                "warmup": warmup,
                "seed": seed,
                "schemes": [item[0] for item in SCHEMES],
            },
            "artifact": str(output.relative_to(repo_root)),
        },
        commit=commit,
        dirty_before=dirty_before,
    )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--warmup", type=int, default=DEFAULT_WARMUP)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/pqc_extended_schemes.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    for row in run(repo_root, args.n, args.warmup, args.seed, output.resolve()):
        print(row["scheme"], row["status"], row["pk_bytes"], row["sig_bytes_p50"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

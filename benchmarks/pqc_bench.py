"""Benchmark key generation, signing, and verification for M1."""

from __future__ import annotations

import argparse
import csv
import platform
import sys
import time
from pathlib import Path
from typing import Iterable

from benchmarks.common import (
    OPS,
    append_manifest,
    derive_seed,
    git_state,
    payload_for,
    summarize_us,
    utc_now,
    write_csv,
)
from simulator.signing import (
    BackendUnavailable,
    SCHEMES,
    Signer,
    canonical_scheme,
    make_signer,
)


FIELDNAMES = (
    "backend",
    "scheme",
    "op",
    "n",
    "mean_us",
    "sd_us",
    "p50_us",
    "p95_us",
    "host",
    "status",
    "error",
    "verify_ok",
)


def _timed_calls(callables: Iterable[object]) -> list[int]:
    samples: list[int] = []
    for operation in callables:
        started = time.perf_counter_ns()
        operation()  # type: ignore[operator]
        samples.append(time.perf_counter_ns() - started)
    return samples


def _row(
    signer: Signer,
    op: str,
    samples: list[int],
    requested_n: int,
    *,
    status: str = "ok",
    error: str = "",
    verify_ok: int | str = "",
) -> dict[str, object]:
    summary = (
        summarize_us(samples)
        if samples
        else {
            "mean_us": "",
            "sd_us": "",
            "p50_us": "",
            "p95_us": "",
        }
    )
    return {
        "backend": signer.backend,
        "scheme": signer.scheme,
        "op": op,
        "n": len(samples),
        "mean_us": (f"{summary['mean_us']:.6f}" if samples else ""),
        "sd_us": f"{summary['sd_us']:.6f}" if samples else "",
        "p50_us": f"{summary['p50_us']:.6f}" if samples else "",
        "p95_us": f"{summary['p95_us']:.6f}" if samples else "",
        "host": platform.node(),
        "status": status,
        "error": error,
        "verify_ok": verify_ok,
    }


def benchmark_signer(
    signer: Signer,
    n: int,
    warmup: int,
    seed: int,
) -> list[dict[str, object]]:
    """Run all three operations with an explicit 50-call warm-up."""

    rows: list[dict[str, object]] = []
    keygen_calls = [
        lambda index=index: signer.keygen(derive_seed(seed, index, "keygen"))
        for index in range(warmup + n)
    ]
    keygen_samples = _timed_calls(keygen_calls)
    rows.append(_row(signer, "keygen", keygen_samples[warmup:], n))

    keypair = signer.keygen(derive_seed(seed, 0, "fixture"))
    sign_payloads = [payload_for(seed, index) for index in range(warmup + n)]
    sign_calls = [
        lambda payload=payload: signer.sign(payload, keypair.secret_key)
        for payload in sign_payloads
    ]
    sign_samples = _timed_calls(sign_calls)
    rows.append(_row(signer, "sign", sign_samples[warmup:], n))

    verify_payloads = [payload_for(seed, index) for index in range(warmup + n)]
    verify_signatures = [
        signer.sign(payload, keypair.secret_key) for payload in verify_payloads
    ]
    verify_calls = [
        lambda payload=payload, signature=signature: signer.verify(
            payload, signature, keypair.public_key
        )
        for payload, signature in zip(verify_payloads, verify_signatures)
    ]
    verify_results: list[bool] = []
    verify_samples: list[int] = []
    for operation in verify_calls:
        started = time.perf_counter_ns()
        verify_results.append(bool(operation()))
        verify_samples.append(time.perf_counter_ns() - started)
    if not all(verify_results):
        raise AssertionError(f"{signer.scheme} produced an invalid signature")
    rows.append(
        _row(
            signer,
            "verify",
            verify_samples[warmup:],
            n,
            verify_ok=sum(verify_results[warmup:]),
        )
    )
    return rows


def unavailable_rows(
    scheme: str, backend: str, n: int, error: str
) -> list[dict[str, object]]:
    class Unavailable:
        pass

    signer = Unavailable()
    signer.scheme = scheme
    signer.backend = backend
    return [
        _row(signer, operation, [], n, status="unavailable", error=error)
        for operation in OPS
    ]


def run(
    repo_root: Path,
    schemes: Iterable[str],
    backend: str,
    n: int,
    warmup: int,
    seed: int,
    output: Path,
) -> list[dict[str, object]]:
    if n < 1_000:
        raise ValueError("M1 requires --n >= 1000")
    if warmup < 50:
        raise ValueError("M1 requires --warmup >= 50")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    rows: list[dict[str, object]] = []
    for scheme in schemes:
        try:
            signer = make_signer(scheme, backend)
        except (BackendUnavailable, ImportError) as exc:
            selected_backend = "python" if backend == "python" else "native"
            rows.extend(unavailable_rows(scheme, selected_backend, n, str(exc)))
            continue
        rows.extend(benchmark_signer(signer, n, warmup, seed))
    scheme_order = {scheme: index for index, scheme in enumerate(SCHEMES)}
    rows.sort(
        key=lambda row: (
            scheme_order[str(row["scheme"])],
            str(row["backend"]),
            OPS.index(str(row["op"])),
        )
    )
    write_csv(output, FIELDNAMES, rows)
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-microbench-n{n}-s{seed}",
            "backend": backend,
            "params": {
                "seed": seed,
                "n": n,
                "warmup": warmup,
                "schemes": list(schemes),
            },
            "artifact": str(output.relative_to(repo_root)),
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scheme",
        action="append",
        choices=("all",) + SCHEMES,
        default=None,
        help="repeatable scheme; defaults to all five study schemes",
    )
    parser.add_argument(
        "--backend", choices=("auto", "python", "native"), default="auto"
    )
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--warmup", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("paper/artifacts/microbench.csv"),
    )
    args = parser.parse_args()
    selected = args.scheme or ["all"]
    schemes = (
        SCHEMES
        if "all" in selected
        else tuple(canonical_scheme(scheme) for scheme in selected)
    )
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    rows = run(
        repo_root,
        schemes,
        args.backend,
        args.n,
        args.warmup,
        args.seed,
        output.resolve(),
    )
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDNAMES, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

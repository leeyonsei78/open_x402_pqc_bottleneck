"""Measure signature/public-key sizes and x402 wire footprints for M1."""

from __future__ import annotations

import argparse
import statistics
from pathlib import Path
from typing import Iterable

from benchmarks.common import (
    append_manifest,
    calldata_bytes,
    derive_seed,
    git_state,
    header_bytes,
    payload_for,
    percentile,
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
    "sig_bytes",
    "sig_bytes_mean",
    "sig_bytes_p50",
    "sig_bytes_p95",
    "sig_bytes_max",
    "pk_bytes",
    "sk_bytes",
    "header_bytes",
    "header_bytes_p95",
    "calldata_bytes",
    "header_limit_bytes",
    "header_exceeds",
    "source",
    "status",
    "error",
)


def _unavailable_row(scheme: str, backend: str, error: str) -> dict[str, object]:
    return {
        "backend": backend,
        "scheme": scheme,
        "sig_bytes": "",
        "sig_bytes_mean": "",
        "sig_bytes_p50": "",
        "sig_bytes_p95": "",
        "sig_bytes_max": "",
        "pk_bytes": "",
        "sk_bytes": "",
        "header_bytes": "",
        "header_bytes_p95": "",
        "calldata_bytes": "",
        "header_limit_bytes": 8_192,
        "header_exceeds": "",
        "source": "measured",
        "status": "unavailable",
        "error": error,
    }


def measure_sizes(signer: Signer, n: int, seed: int) -> dict[str, object]:
    """Generate deterministic fixtures and collect size distributions."""

    keypair = signer.keygen(derive_seed(seed, 0, "size-fixture"))
    signatures = [
        signer.sign(payload_for(seed, index), keypair.secret_key) for index in range(n)
    ]
    signature_sizes = [len(signature) for signature in signatures]
    p50_sig = int(round(percentile(signature_sizes, 0.50)))
    p95_sig = int(round(percentile(signature_sizes, 0.95)))
    max_sig = max(signature_sizes)
    representative_signature = signatures[signature_sizes.index(p50_sig)]
    representative_header = header_bytes(
        representative_signature, keypair.public_key, signer.scheme
    )
    p95_header = header_bytes(
        signatures[
            signature_sizes.index(
                min(signature_sizes, key=lambda size: abs(size - p95_sig))
            )
        ],
        keypair.public_key,
        signer.scheme,
    )
    return {
        "backend": signer.backend,
        "scheme": signer.scheme,
        "sig_bytes": p50_sig,
        "sig_bytes_mean": f"{statistics.fmean(signature_sizes):.3f}",
        "sig_bytes_p50": p50_sig,
        "sig_bytes_p95": p95_sig,
        "sig_bytes_max": max_sig,
        "pk_bytes": len(keypair.public_key),
        "sk_bytes": len(keypair.secret_key),
        "header_bytes": representative_header,
        "header_bytes_p95": p95_header,
        "calldata_bytes": calldata_bytes(
            representative_signature, keypair.public_key, signer.scheme
        ),
        "header_limit_bytes": 8_192,
        "header_exceeds": representative_header > 8_192,
        "source": "measured",
        "status": "ok",
        "error": "",
    }


def run(
    repo_root: Path,
    schemes: Iterable[str],
    backend: str,
    n: int,
    seed: int,
    output: Path,
) -> list[dict[str, object]]:
    if n < 1_000:
        raise ValueError("M1 requires --n >= 1000")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    rows: list[dict[str, object]] = []
    for scheme in schemes:
        try:
            signer = make_signer(scheme, backend)
        except (BackendUnavailable, ImportError) as exc:
            selected_backend = "python" if backend == "python" else "native"
            rows.append(_unavailable_row(scheme, selected_backend, str(exc)))
            continue
        rows.append(measure_sizes(signer, n, seed))
    scheme_order = {scheme: index for index, scheme in enumerate(SCHEMES)}
    rows.sort(key=lambda row: scheme_order[str(row["scheme"])])
    write_csv(output, FIELDNAMES, rows)
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-size-n{n}-s{seed}",
            "backend": backend,
            "params": {
                "seed": seed,
                "n": n,
                "header_limit_bytes": 8_192,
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
    )
    parser.add_argument(
        "--backend", choices=("auto", "python", "native"), default="auto"
    )
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("paper/artifacts/size_table.csv"),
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
        args.seed,
        output.resolve(),
    )
    for row in rows:
        print(
            row["scheme"],
            row["backend"],
            row["status"],
            row["sig_bytes"],
            row["pk_bytes"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

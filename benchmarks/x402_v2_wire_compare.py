"""Measure x402 v1/v2 header, base64url, HPACK, and body wire footprints."""

from __future__ import annotations

import argparse
import base64
import json
import statistics
from pathlib import Path
from typing import Any, Iterable, Mapping

from benchmarks.common import derive_seed, percentile, write_csv
from benchmarks.p1_common import append_p1_manifest, p1_git_state
from simulator.signing import BackendUnavailable, SCHEMES, Signer, make_signer

try:
    from hpack import Encoder
except ImportError:  # pragma: no cover - exercised only in minimal environments
    Encoder = None  # type: ignore[assignment,misc]

HEADER_LIMIT = 8_192
DEFAULT_N = 100
DEFAULT_WARMUP = 50
SEED = 42
V1_HEADER_NAMES = ("X-PAYMENT", "X-PAYMENT-RESPONSE")
V2_HEADER_NAMES = (
    "PAYMENT-REQUIRED",
    "PAYMENT-SIGNATURE",
    "PAYMENT-RESPONSE",
)

FIELDNAMES = (
    "scheme",
    "backend",
    "status",
    "n",
    "warmup",
    "wire_fixture",
    "encoding",
    "signature_bytes_p50",
    "signature_bytes_p95",
    "public_key_bytes",
    "v1_payment_json_bytes",
    "v1_payment_b64url_bytes_p50",
    "v1_payment_header_line_bytes_p50",
    "v1_payment_header_line_bytes_p95",
    "v1_response_json_bytes",
    "v1_response_b64url_bytes",
    "v1_response_header_line_bytes",
    "v1_header_total_bytes_p50",
    "v1_header_total_bytes_p95",
    "v1_over_8192",
    "v1_payment_over_8192",
    "v2_required_json_bytes",
    "v2_required_b64url_bytes",
    "v2_required_header_line_bytes",
    "v2_signature_json_bytes_p50",
    "v2_signature_b64url_bytes_p50",
    "v2_signature_header_line_bytes_p50",
    "v2_signature_header_line_bytes_p95",
    "v2_response_json_bytes",
    "v2_response_b64url_bytes",
    "v2_response_header_line_bytes",
    "v2_header_total_bytes_p50",
    "v2_header_total_bytes_p95",
    "v2_over_8192",
    "v2_required_over_8192",
    "v2_signature_over_8192",
    "v2_response_over_8192",
    "body_payment_json_bytes_v1",
    "body_payment_json_bytes_v2",
    "body_protocol_json_total_bytes_v1",
    "body_protocol_json_total_bytes_v2",
    "v1_header_vs_body_delta_bytes",
    "v2_header_vs_body_delta_bytes",
    "v1_body_comparison_status",
    "v2_body_comparison_status",
    "hpack_v1_total_bytes_p50",
    "hpack_v1_total_bytes_p95",
    "hpack_v2_total_bytes_p50",
    "hpack_v2_total_bytes_p95",
    "hpack_status",
    "hpack_scope",
    "not_run_reason",
)


def base64url_nopad(data: bytes) -> bytes:
    """Return RFC 4648 URL-safe base64 without padding."""

    return base64.urlsafe_b64encode(data).rstrip(b"=")


def json_bytes(value: Mapping[str, Any]) -> bytes:
    """Serialize the wire fixture deterministically as compact UTF-8 JSON."""

    return json.dumps(
        value, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")


def header_line_bytes(name: str, value: bytes) -> int:
    """Count one HTTP/1.1 header line including its CRLF framing."""

    return len(name.encode("ascii") + b": " + value + b"\r\n")


def _authorization(scheme: str) -> dict[str, str]:
    return {
        "from": "0x" + "11" * 20,
        "nonce": "0x" + "22" * 32,
        "to": "0x" + "33" * 20,
        "validAfter": "0",
        "validBefore": "2000000000",
        "value": "1",
    }


def _v1_payment(scheme: str, signature: bytes, public_key: bytes) -> dict[str, Any]:
    """Build the fixed-shape v1 payment envelope used for measurement."""

    return {
        "from": "0x" + "11" * 20,
        "nonce": "0x" + "22" * 32,
        "publicKey": base64url_nopad(public_key).decode("ascii"),
        "scheme": scheme,
        "signature": base64url_nopad(signature).decode("ascii"),
        "to": "0x" + "33" * 20,
        "validAfter": "0",
        "validBefore": "2000000000",
        "value": "1",
    }


def _v1_response() -> dict[str, Any]:
    return {
        "network": "local:31337",
        "payer": "0x" + "11" * 20,
        "success": True,
        "transaction": "0x" + "44" * 32,
    }


def _v2_required(scheme: str) -> dict[str, Any]:
    return {
        "accepts": [
            {
                "amount": "1",
                "asset": "0x" + "55" * 20,
                "extra": {"name": "USDC", "version": "2"},
                "maxTimeoutSeconds": 60,
                "network": "eip155:31337",
                "payTo": "0x" + "33" * 20,
                "scheme": scheme,
            }
        ],
        "error": "PAYMENT-SIGNATURE header is required",
        "resource": {
            "description": "Synthetic x402 P1 resource",
            "mimeType": "application/json",
            "url": "http://127.0.0.1/resource",
        },
        "x402Version": 2,
    }


def _v2_signature(scheme: str, signature: bytes, public_key: bytes) -> dict[str, Any]:
    accepted = {
        "amount": "1",
        "asset": "0x" + "55" * 20,
        "extra": {"name": "USDC", "version": "2"},
        "maxTimeoutSeconds": 60,
        "network": "eip155:31337",
        "payTo": "0x" + "33" * 20,
        "scheme": scheme,
    }
    return {
        "accepted": accepted,
        "payload": {
            "authorization": _authorization(scheme),
            "publicKey": base64url_nopad(public_key).decode("ascii"),
            "signature": base64url_nopad(signature).decode("ascii"),
        },
        "resource": {
            "description": "Synthetic x402 P1 resource",
            "mimeType": "application/json",
            "url": "http://127.0.0.1/resource",
        },
        "x402Version": 2,
    }


def _v2_response() -> dict[str, Any]:
    return {
        "network": "eip155:31337",
        "payer": "0x" + "11" * 20,
        "success": True,
        "transaction": "0x" + "44" * 32,
    }


def _stats(values: Iterable[int]) -> tuple[float, float, int, int]:
    samples = list(values)
    return (
        statistics.fmean(samples),
        percentile(samples, 0.50),
        int(round(percentile(samples, 0.95))),
        max(samples),
    )


def _wire_row(signer: Signer, n: int, warmup: int, seed: int) -> dict[str, object]:
    keypair = signer.keygen(derive_seed(seed, 0, "p1-wire-fixture"))
    signatures = [
        signer.sign(
            f"x402-p1-wire|{signer.scheme}|{index}".encode("ascii"),
            keypair.secret_key,
        )
        for index in range(warmup + n)
    ][warmup:]
    v1_response = json_bytes(_v1_response())
    v2_required = json_bytes(_v2_required(signer.scheme))
    v2_response = json_bytes(_v2_response())

    measurements: list[dict[str, Any]] = []
    for signature in signatures:
        v1_payment = json_bytes(
            _v1_payment(signer.scheme, signature, keypair.public_key)
        )
        v2_signature = json_bytes(
            _v2_signature(signer.scheme, signature, keypair.public_key)
        )
        v1_payment_value = base64url_nopad(v1_payment)
        v1_response_value = base64url_nopad(v1_response)
        v2_required_value = base64url_nopad(v2_required)
        v2_signature_value = base64url_nopad(v2_signature)
        v2_response_value = base64url_nopad(v2_response)
        v1_request_line = header_line_bytes("X-PAYMENT", v1_payment_value)
        v1_response_line = header_line_bytes("X-PAYMENT-RESPONSE", v1_response_value)
        v2_required_line = header_line_bytes("PAYMENT-REQUIRED", v2_required_value)
        v2_request_line = header_line_bytes("PAYMENT-SIGNATURE", v2_signature_value)
        v2_response_line = header_line_bytes("PAYMENT-RESPONSE", v2_response_value)
        if Encoder is None:
            hpack_v1 = 0
            hpack_v2 = 0
        else:
            hpack_encoder = Encoder()
            hpack_v1 = len(
                hpack_encoder.encode(
                    [
                        (b"x-payment", v1_payment_value),
                        (b"x-payment-response", v1_response_value),
                    ]
                )
            )
            hpack_encoder = Encoder()
            hpack_v2 = len(
                hpack_encoder.encode(
                    [
                        (b"payment-required", v2_required_value),
                        (b"payment-signature", v2_signature_value),
                        (b"payment-response", v2_response_value),
                    ]
                )
            )
        measurements.append(
            {
                "v1_payment": v1_payment,
                "v1_payment_value": v1_payment_value,
                "v1_request_line": v1_request_line,
                "v1_total": v1_request_line + v1_response_line,
                "v1_hpack": hpack_v1,
                "v2_signature": v2_signature,
                "v2_signature_value": v2_signature_value,
                "v2_signature_line": v2_request_line,
                "v2_total": v2_required_line + v2_request_line + v2_response_line,
                "v2_hpack": hpack_v2,
                "sig_len": len(signature),
            }
        )

    v1_headers = [item["v1_total"] for item in measurements]
    v2_headers = [item["v2_total"] for item in measurements]
    _, v1_total_p50, v1_total_p95, _ = _stats(v1_headers)
    _, v2_total_p50, v2_total_p95, _ = _stats(v2_headers)
    _, v1_line_p50, v1_line_p95, _ = _stats(
        [item["v1_request_line"] for item in measurements]
    )
    _, v2_line_p50, v2_line_p95, _ = _stats(
        [item["v2_signature_line"] for item in measurements]
    )
    _, v1_b64_p50, _, _ = _stats(
        [len(item["v1_payment_value"]) for item in measurements]
    )
    _, v2_b64_p50, _, _ = _stats(
        [len(item["v2_signature_value"]) for item in measurements]
    )
    _, sig_p50, sig_p95, _ = _stats([item["sig_len"] for item in measurements])
    _, hpack_v1_p50, hpack_v1_p95, _ = _stats(
        [item["v1_hpack"] for item in measurements]
    )
    _, hpack_v2_p50, hpack_v2_p95, _ = _stats(
        [item["v2_hpack"] for item in measurements]
    )
    v1_body_total = len(measurements[0]["v1_payment"]) + len(v1_response)
    v2_body_total = (
        len(v2_required) + len(measurements[0]["v2_signature"]) + len(v2_response)
    )
    v1_total_delta = int(v1_total_p50) - v1_body_total
    v2_total_delta = int(v2_total_p50) - v2_body_total
    return {
        "scheme": signer.scheme,
        "backend": signer.backend,
        "status": "measured",
        "n": n,
        "warmup": warmup,
        "wire_fixture": "x402-v1/v2-schema-compatible-local-synthetic",
        "encoding": "base64url-without-padding",
        "signature_bytes_p50": int(round(sig_p50)),
        "signature_bytes_p95": sig_p95,
        "public_key_bytes": len(keypair.public_key),
        "v1_payment_json_bytes": len(measurements[0]["v1_payment"]),
        "v1_payment_b64url_bytes_p50": int(round(v1_b64_p50)),
        "v1_payment_header_line_bytes_p50": int(round(v1_line_p50)),
        "v1_payment_header_line_bytes_p95": v1_line_p95,
        "v1_response_json_bytes": len(v1_response),
        "v1_response_b64url_bytes": len(base64url_nopad(v1_response)),
        "v1_response_header_line_bytes": header_line_bytes(
            "X-PAYMENT-RESPONSE", base64url_nopad(v1_response)
        ),
        "v1_header_total_bytes_p50": int(v1_total_p50),
        "v1_header_total_bytes_p95": v1_total_p95,
        "v1_over_8192": int(v1_total_p50) > HEADER_LIMIT,
        "v1_payment_over_8192": int(v1_line_p50) > HEADER_LIMIT,
        "v2_required_json_bytes": len(v2_required),
        "v2_required_b64url_bytes": len(base64url_nopad(v2_required)),
        "v2_required_header_line_bytes": header_line_bytes(
            "PAYMENT-REQUIRED", base64url_nopad(v2_required)
        ),
        "v2_signature_json_bytes_p50": len(measurements[0]["v2_signature"]),
        "v2_signature_b64url_bytes_p50": int(round(v2_b64_p50)),
        "v2_signature_header_line_bytes_p50": int(round(v2_line_p50)),
        "v2_signature_header_line_bytes_p95": v2_line_p95,
        "v2_response_json_bytes": len(v2_response),
        "v2_response_b64url_bytes": len(base64url_nopad(v2_response)),
        "v2_response_header_line_bytes": header_line_bytes(
            "PAYMENT-RESPONSE", base64url_nopad(v2_response)
        ),
        "v2_header_total_bytes_p50": int(v2_total_p50),
        "v2_header_total_bytes_p95": v2_total_p95,
        "v2_over_8192": int(v2_total_p50) > HEADER_LIMIT,
        "v2_required_over_8192": header_line_bytes(
            "PAYMENT-REQUIRED", base64url_nopad(v2_required)
        )
        > HEADER_LIMIT,
        "v2_signature_over_8192": int(v2_line_p50) > HEADER_LIMIT,
        "v2_response_over_8192": header_line_bytes(
            "PAYMENT-RESPONSE", base64url_nopad(v2_response)
        )
        > HEADER_LIMIT,
        "body_payment_json_bytes_v1": len(measurements[0]["v1_payment"]),
        "body_payment_json_bytes_v2": len(measurements[0]["v2_signature"]),
        "body_protocol_json_total_bytes_v1": v1_body_total,
        "body_protocol_json_total_bytes_v2": v2_body_total,
        "v1_header_vs_body_delta_bytes": v1_total_delta,
        "v2_header_vs_body_delta_bytes": v2_total_delta,
        "v1_body_comparison_status": "modeled_from_measured_json",
        "v2_body_comparison_status": "modeled_from_measured_json",
        "hpack_v1_total_bytes_p50": int(hpack_v1_p50),
        "hpack_v1_total_bytes_p95": int(hpack_v1_p95),
        "hpack_v2_total_bytes_p50": int(hpack_v2_p50),
        "hpack_v2_total_bytes_p95": int(hpack_v2_p95),
        "hpack_status": "measured" if Encoder is not None else "not_run",
        "hpack_scope": (
            "local hpack.Encoder, fresh connection context per sample"
            if Encoder is not None
            else "hpack package unavailable"
        ),
        "not_run_reason": "",
    }


def _not_run_row(scheme: str, reason: str, n: int, warmup: int) -> dict[str, object]:
    return {
        "scheme": scheme,
        "backend": "",
        "status": "not_run",
        "n": n,
        "warmup": warmup,
        "wire_fixture": "",
        "encoding": "",
        **{
            field: ""
            for field in FIELDNAMES
            if field
            not in {
                "scheme",
                "backend",
                "status",
                "n",
                "warmup",
                "wire_fixture",
                "encoding",
                "not_run_reason",
            }
        },
        "not_run_reason": reason,
    }


def run(
    repo_root: Path,
    schemes: Iterable[str],
    n: int,
    warmup: int,
    seed: int,
    output: Path,
) -> list[dict[str, object]]:
    if n < 1:
        raise ValueError("--n must be positive")
    if warmup < 50:
        raise ValueError("P1 requires --warmup >= 50")
    commit, dirty_before = p1_git_state(repo_root)
    rows: list[dict[str, object]] = []
    for scheme in schemes:
        try:
            signer = make_signer(scheme, "auto")
        except (BackendUnavailable, ImportError) as exc:
            rows.append(_not_run_row(scheme, str(exc), n, warmup))
        else:
            rows.append(_wire_row(signer, n, warmup, seed))
    order = {scheme: index for index, scheme in enumerate(SCHEMES)}
    rows.sort(key=lambda row: order.get(str(row["scheme"]), len(order)))
    write_csv(output, FIELDNAMES, rows)
    append_p1_manifest(
        repo_root,
        {
            "run_id": f"p1-wire-{n}-s{seed}",
            "experiment": "x402_v2_wire_compare",
            "backend": "installed-auto",
            "params": {
                "n": n,
                "warmup": warmup,
                "seed": seed,
                "header_limit": HEADER_LIMIT,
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
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/x402_v2_wire_compare.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    for row in run(
        repo_root, SCHEMES, args.n, args.warmup, args.seed, output.resolve()
    ):
        print(row["scheme"], row["status"], row.get("v1_header_total_bytes_p50", ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Measure a live FastAPI/Uvicorn server and a Docker Node HTTP server."""

from __future__ import annotations

import argparse
import base64
import csv
import http.client
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from statistics import fmean, pstdev
from typing import Iterable

from benchmarks.common import (
    append_manifest,
    derive_seed,
    git_state,
    percentile,
    utc_now,
    wilson_interval,
    write_csv,
)
from simulator.http402 import encode_payment
from simulator.signing import BackendUnavailable, SCHEMES, Signer, make_signer


FIELDNAMES = (
    "server",
    "framework",
    "scheme",
    "backend",
    "transport",
    "n",
    "t1_status",
    "t1_mean_us",
    "t1_sd_us",
    "t1_p50_us",
    "t1_p95_us",
    "t2_success_count",
    "t2_success_rate",
    "t2_success_ci_low",
    "t2_success_ci_high",
    "t2_mean_us",
    "t2_sd_us",
    "t2_p50_us",
    "t2_p95_us",
    "t2_status_200",
    "t2_status_402",
    "t2_status_400",
    "t2_status_431",
    "header_bytes",
    "body_bytes",
    "header_431_count",
    "header_exceed_count",
    "header_exceed_rate",
    "header_reject_count",
    "header_reject_rate",
    "fallback_count",
    "verification_mode",
    "status",
)

HOST = "127.0.0.1"
HEADER_LIMIT = 8_192


def _wait_for_http(port: int, expected: int = 402, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() < deadline:
        try:
            status, _, _ = _request_once(port, "GET", "/resource")
            if status == expected:
                return
            last_error = f"status={status}"
        except OSError as exc:
            last_error = str(exc)
        time.sleep(0.1)
    raise RuntimeError(f"HTTP server did not become ready: {last_error}")


def _request_once(
    port: int,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, float, bytes]:
    started = time.perf_counter_ns()
    connection = http.client.HTTPConnection(HOST, port, timeout=15)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        status = response.status
        payload = response.read()
    finally:
        connection.close()
    return status, (time.perf_counter_ns() - started) / 1_000, payload


class _PersistentClient:
    """Reuse one HTTP/1.1 connection until a server closes it."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.connection: http.client.HTTPConnection | None = None

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
    ) -> tuple[int, float, bytes]:
        if self.connection is None:
            self.connection = http.client.HTTPConnection(HOST, self.port, timeout=15)
        started = time.perf_counter_ns()
        try:
            self.connection.request(method, path, body=body, headers=headers or {})
            response = self.connection.getresponse()
            status = response.status
            payload = response.read()
        except OSError:
            self.close()
            raise
        elapsed_us = (time.perf_counter_ns() - started) / 1_000
        if status == 431:
            self.close()
        return status, elapsed_us, payload

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None


def _payment_fixture(signer: Signer, seed: int) -> tuple[bytes, int, int]:
    keypair = signer.keygen(derive_seed(seed, 0, "live-http"))
    message = f"x402|{signer.scheme}|0.10|1|{seed}".encode("ascii")
    signature = signer.sign(message, keypair.secret_key)
    payment = encode_payment(
        signer.scheme,
        message,
        signature,
        keypair.public_key,
        "0.10",
        1,
    )
    encoded = base64.b64encode(payment)
    return payment, len(b"X-PAYMENT: " + encoded + b"\r\n"), len(payment)


def _summary(samples: Iterable[float]) -> dict[str, float]:
    values = list(samples)
    if not values:
        return {"mean_us": 0.0, "sd_us": 0.0, "p50_us": 0.0, "p95_us": 0.0}
    return {
        "mean_us": fmean(values),
        "sd_us": pstdev(values),
        "p50_us": percentile(values, 0.50),
        "p95_us": percentile(values, 0.95),
    }


def _measure(
    port: int,
    signer: Signer,
    server: str,
    framework: str,
    transport: str,
    n: int,
    seed: int,
    verification_mode: str,
) -> dict[str, object]:
    payment, header_bytes, body_bytes = _payment_fixture(signer, seed)
    encoded = base64.b64encode(payment).decode("ascii")
    header = {"X-PAYMENT": encoded}
    client = _PersistentClient(port)

    try:
        for _ in range(50):
            client.request("GET", "/resource")
            if transport == "body":
                client.request("POST", "/resource", body=payment)
            else:
                client.request("GET", "/resource", headers=header)

        t1_samples: list[float] = []
        t2_samples: list[float] = []
        t1_statuses: list[int] = []
        t2_statuses: list[int] = []
        header_attempt_statuses: list[int] = []
        fallback_count = 0
        for _ in range(n):
            t1_status, t1_us, _ = client.request("GET", "/resource")
            t1_statuses.append(t1_status)
            t1_samples.append(t1_us)

            if transport == "body":
                t2_status, t2_us, _ = client.request("POST", "/resource", body=payment)
            else:
                t2_status, t2_us, _ = client.request("GET", "/resource", headers=header)
                header_attempt_statuses.append(t2_status)
                if transport == "header-fallback" and t2_status == 431:
                    fallback_count += 1
                    t2_status, fallback_us, _ = client.request(
                        "POST", "/resource", body=payment
                    )
                    t2_us += fallback_us
            t2_statuses.append(t2_status)
            t2_samples.append(t2_us)
    finally:
        client.close()

    t1 = _summary(t1_samples)
    t2 = _summary(t2_samples)
    success_count = sum(status == 200 for status in t2_statuses)
    ci_low, ci_high = wilson_interval(success_count, n)
    header_431_count = sum(status == 431 for status in header_attempt_statuses)
    header_reject_count = sum(status != 200 for status in header_attempt_statuses)
    return {
        "server": server,
        "framework": framework,
        "scheme": signer.scheme,
        "backend": signer.backend,
        "transport": transport,
        "n": n,
        "t1_status": json.dumps(sorted(set(t1_statuses))),
        "t1_mean_us": f"{t1['mean_us']:.6f}",
        "t1_sd_us": f"{t1['sd_us']:.6f}",
        "t1_p50_us": f"{t1['p50_us']:.6f}",
        "t1_p95_us": f"{t1['p95_us']:.6f}",
        "t2_success_count": success_count,
        "t2_success_rate": f"{success_count / n:.6f}",
        "t2_success_ci_low": f"{ci_low:.6f}",
        "t2_success_ci_high": f"{ci_high:.6f}",
        "t2_mean_us": f"{t2['mean_us']:.6f}",
        "t2_sd_us": f"{t2['sd_us']:.6f}",
        "t2_p50_us": f"{t2['p50_us']:.6f}",
        "t2_p95_us": f"{t2['p95_us']:.6f}",
        "t2_status_200": sum(status == 200 for status in t2_statuses),
        "t2_status_402": sum(status == 402 for status in t2_statuses),
        "t2_status_400": sum(status == 400 for status in t2_statuses),
        "t2_status_431": sum(status == 431 for status in t2_statuses),
        "header_bytes": header_bytes,
        "body_bytes": body_bytes,
        "header_431_count": header_431_count,
        # A reverse proxy may use 400 rather than 431 for an oversized
        # request header. Preserve the exact 431 count separately, while
        # exposing the observed header rejection as the exceedance measure.
        "header_exceed_count": header_reject_count,
        "header_exceed_rate": f"{header_reject_count / n:.6f}",
        "header_reject_count": header_reject_count,
        "header_reject_rate": f"{header_reject_count / n:.6f}",
        "fallback_count": fallback_count,
        "verification_mode": verification_mode,
        "status": "measured",
    }


def _start_fastapi(repo_root: Path, scheme: str, seed: int) -> subprocess.Popen[str]:
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(repo_root),
            "X402_SCHEME": scheme,
            "X402_SEED": str(seed),
            "X402_VERIFY": "1",
        }
    )
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "benchmarks.http402_live_app:app",
            "--host",
            HOST,
            "--port",
            "18081",
            "--log-level",
            "error",
        ],
        cwd=repo_root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _wait_for_http(18081)
    except Exception:
        process.terminate()
        stderr = process.stderr.read() if process.stderr else ""
        raise RuntimeError(f"FastAPI/Uvicorn startup failed: {stderr}") from None
    return process


def _start_node_docker(repo_root: Path) -> subprocess.Popen[str]:
    script = (repo_root / "benchmarks" / "node402_server.js").resolve()
    command = [
        "docker",
        "run",
        "--rm",
        "--name",
        "x402-node-live",
        "-p",
        "127.0.0.1:18082:8080",
        "--mount",
        f"type=bind,source={script},target=/app/server.js,readonly",
        "node:22-alpine",
        "node",
        "/app/server.js",
    ]
    process = subprocess.Popen(
        command,
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _wait_for_http(18082)
    except Exception:
        process.terminate()
        stderr = process.stderr.read() if process.stderr else ""
        raise RuntimeError(f"Docker Node startup failed: {stderr}") from None
    return process


def _stop(process: subprocess.Popen[str]) -> None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    subprocess.run(
        ["docker", "rm", "-f", "x402-node-live"],
        capture_output=True,
        text=True,
        check=False,
    )


def _available_signers(seed: int) -> list[Signer]:
    signers: list[Signer] = []
    for scheme in SCHEMES:
        try:
            signers.append(make_signer(scheme, "auto"))
        except (BackendUnavailable, ImportError) as exc:
            print(f"skip {scheme}: {exc}", file=sys.stderr)
    return signers


def run(repo_root: Path, n: int, seed: int, output: Path) -> list[dict[str, object]]:
    if n < 1_000:
        raise ValueError("live HTTP measurement requires --n >= 1000")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    rows: list[dict[str, object]] = []
    signers = _available_signers(seed)

    node = _start_node_docker(repo_root)
    try:
        for signer in signers:
            for transport in ("header", "header-fallback", "body"):
                rows.append(
                    _measure(
                        18082,
                        signer,
                        "node-docker",
                        "Node.js/http",
                        transport,
                        n,
                        seed,
                        "transport_only",
                    )
                )
    finally:
        _stop(node)

    for signer in signers:
        fastapi = _start_fastapi(repo_root, signer.scheme, seed)
        try:
            for transport in ("header", "header-fallback", "body"):
                rows.append(
                    _measure(
                        18081,
                        signer,
                        "fastapi-uvicorn",
                        "FastAPI/Uvicorn",
                        transport,
                        n,
                        seed,
                        "signer_verify",
                    )
                )
        finally:
            _stop(fastapi)

    server_order = {"node-docker": 0, "fastapi-uvicorn": 1}
    transport_order = {"header": 0, "header-fallback": 1, "body": 2}
    scheme_order = {scheme: index for index, scheme in enumerate(SCHEMES)}
    rows.sort(
        key=lambda row: (
            server_order[str(row["server"])],
            scheme_order[str(row["scheme"])],
            transport_order[str(row["transport"])],
        )
    )
    write_csv(output, FIELDNAMES, rows)
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-http402-live-n{n}-s{seed}",
            "backend": "live-http",
            "params": {
                "seed": seed,
                "n": n,
                "warmup": 50,
                "header_limit": HEADER_LIMIT,
                "servers": ["fastapi-uvicorn", "node-docker"],
                "transports": ["header", "header-fallback", "body"],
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
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/http402_live.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    rows = run(repo_root, args.n, args.seed, output.resolve())
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDNAMES, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

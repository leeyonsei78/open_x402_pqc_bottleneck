"""Measure x402 transport through a real Dockerized Nginx reverse proxy."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from benchmarks.common import append_manifest, git_state, utc_now, write_csv
from benchmarks.http402_live import (
    _available_signers,
    _measure,
    _wait_for_http,
)


NETWORK = "x402-pqc-nginx-network"
BACKEND_NAME = "x402-nginx-backend"
PROXY_NAME = "x402-nginx-proxy"
PROXY_PORT = 18083
NODE_IMAGE = "node:22-alpine"
NGINX_IMAGE = "nginx:1.27-alpine"
HEADER_LIMITS: tuple[int, ...] = (4_096, 8_192, 16_384)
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
    "header_limit_bytes",
    "status",
)


def _docker(*args: str, check: bool = True) -> None:
    import subprocess

    subprocess.run(["docker", *args], check=check, capture_output=True, text=True)


def _remove_container(name: str) -> None:
    _docker("rm", "--force", name, check=False)


def _nginx_config(header_limit: int) -> str:
    if header_limit % 1024 != 0:
        raise ValueError("Nginx sensitivity limits must be KiB-aligned")
    kib = header_limit // 1024
    return f"""large_client_header_buffers 4 {kib}k;
server {{
    listen 80;
    location / {{
        proxy_pass http://{BACKEND_NAME}:8080;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }}
}}
"""


def _start_backend(repo_root: Path) -> None:
    script = (repo_root / "benchmarks" / "node402_server.js").resolve()
    _docker(
        "run",
        "--detach",
        "--rm",
        "--name",
        BACKEND_NAME,
        "--network",
        NETWORK,
        "--env",
        "MAX_HEADER_SIZE=65536",
        "--mount",
        f"type=bind,source={script},target=/app/server.js,readonly",
        NODE_IMAGE,
        "node",
        "/app/server.js",
    )


def _start_proxy(config: Path) -> None:
    _docker(
        "run",
        "--detach",
        "--rm",
        "--name",
        PROXY_NAME,
        "--network",
        NETWORK,
        "--publish",
        f"127.0.0.1:{PROXY_PORT}:80",
        "--mount",
        (
            f"type=bind,source={config.resolve()},"
            "target=/etc/nginx/conf.d/default.conf,readonly"
        ),
        NGINX_IMAGE,
    )
    _wait_for_http(PROXY_PORT)


def run(repo_root: Path, n: int, seed: int, output: Path) -> list[dict[str, object]]:
    if n < 1_000:
        raise ValueError("proxy sensitivity requires --n >= 1000")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    rows: list[dict[str, object]] = []
    signers = _available_signers(seed)

    _remove_container(PROXY_NAME)
    _remove_container(BACKEND_NAME)
    _docker("network", "rm", NETWORK, check=False)
    _docker("network", "create", NETWORK)
    try:
        _start_backend(repo_root)
        with tempfile.TemporaryDirectory(prefix="x402-nginx-") as temp_dir:
            config = Path(temp_dir) / "default.conf"
            for header_limit in HEADER_LIMITS:
                config.write_text(
                    _nginx_config(header_limit),
                    encoding="utf-8",
                    newline="\n",
                )
                _start_proxy(config)
                try:
                    for signer in signers:
                        for transport in ("header", "body"):
                            row = _measure(
                                PROXY_PORT,
                                signer,
                                f"nginx-proxy-{header_limit}",
                                "Nginx/1.27 reverse proxy",
                                transport,
                                n,
                                seed,
                                "transport_only",
                            )
                            row["header_limit_bytes"] = header_limit
                            rows.append(row)
                finally:
                    _remove_container(PROXY_NAME)
    finally:
        _remove_container(PROXY_NAME)
        _remove_container(BACKEND_NAME)
        _docker("network", "rm", NETWORK, check=False)

    rows.sort(
        key=lambda row: (
            int(row["header_limit_bytes"]),
            str(row["scheme"]),
            str(row["transport"]),
        )
    )
    write_csv(output, FIELDNAMES, rows)
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-http402-proxy-n{n}-s{seed}",
            "backend": "live-nginx-reverse-proxy",
            "params": {
                "seed": seed,
                "n": n,
                "warmup": 50,
                "header_limits": list(HEADER_LIMITS),
                "nginx_image": NGINX_IMAGE,
                "node_image": NODE_IMAGE,
                "transports": ["header", "body"],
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
        "--out",
        type=Path,
        default=Path("paper/artifacts/http402_proxy_sensitivity.csv"),
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    run(repo_root, args.n, args.seed, output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

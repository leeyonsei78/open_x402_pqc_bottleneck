"""Run the single-process Docker C/liboqs benchmark."""

from __future__ import annotations

import argparse
import platform
import subprocess
from pathlib import Path

from benchmarks.common import append_manifest, git_state, utc_now


LIBOQS_COMMIT = "94b421ebb82405c843dba4e9aa521a56ee5a333d"
IMAGE = "x402-pqc-native:liboqs-0.14.0"


def run(repo_root: Path, n: int, warmup: int, output: Path) -> None:
    if n < 1_000 or warmup < 50:
        raise ValueError("native benchmark requires --n >= 1000 and --warmup >= 50")
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    native_dir = repo_root / "benchmarks" / "native"
    subprocess.run(
        [
            "docker",
            "build",
            "--tag",
            IMAGE,
            "--build-arg",
            f"LIBOQS_COMMIT={LIBOQS_COMMIT}",
            "--file",
            str(native_dir / "Dockerfile"),
            str(native_dir),
        ],
        cwd=repo_root,
        check=True,
    )
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--env",
            f"BENCH_N={n}",
            "--env",
            f"BENCH_WARMUP={warmup}",
            "--env",
            f"BENCH_HOST={platform.node()}",
            IMAGE,
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    if not lines or not lines[0].startswith("backend,scheme,op,"):
        raise RuntimeError(f"native benchmark emitted invalid CSV: {result.stdout}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-microbench-native-n{n}",
            "backend": "native-c-liboqs-openssl",
            "params": {
                "n": n,
                "warmup": warmup,
                "schemes": [
                    "ecdsa-secp256k1",
                    "ml-dsa-44",
                    "ml-dsa-65",
                    "falcon-512",
                ],
                "docker_image": IMAGE,
                "liboqs_commit": LIBOQS_COMMIT,
                "ecdsa_backend": "OpenSSL C API",
            },
            "artifact": str(output.relative_to(repo_root)),
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--warmup", type=int, default=50)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/microbench_native.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    run(repo_root, args.n, args.warmup, output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Run the local Anvil settlement smoke test and record its transaction hash.

This script intentionally uses only local Anvil state.  It never contacts a
public RPC endpoint and uses Anvil's documented default development key.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence


ANVIL_PRIVATE_KEY = (
    "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
)
TX_HASH_RE = re.compile(r"0x[0-9a-fA-F]{64}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _run(command: Sequence[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(command),
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _wait_for_anvil(rpc_url: str, cwd: Path, env: dict[str, str]) -> None:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        result = _run(["cast", "chain-id", "--rpc-url", rpc_url], cwd, env)
        if result.returncode == 0 and result.stdout.strip() == "31337":
            return
        time.sleep(0.25)
    raise RuntimeError("Anvil did not become ready on the local RPC endpoint")


def run_smoke(repo_root: Path) -> dict[str, object]:
    contracts = repo_root / "contracts"
    artifacts = repo_root / "paper" / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    rpc_url = "http://127.0.0.1:8545"
    env = os.environ.copy()
    env["ANVIL_PRIVATE_KEY"] = ANVIL_PRIVATE_KEY
    started_at = _utc_now()
    anvil = subprocess.Popen(
        ["anvil", "--port", "8545", "--chain-id", "31337", "--silent"],
        cwd=repo_root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    try:
        _wait_for_anvil(rpc_url, repo_root, env)
        result = _run(
            [
                "forge",
                "script",
                "script/AnvilSettlement.s.sol:AnvilSettlementScript",
                "--rpc-url",
                rpc_url,
                "--broadcast",
                "--start-fresh",
            ],
            contracts,
            env,
        )
        output = result.stdout + "\n" + result.stderr
        if result.returncode != 0:
            raise RuntimeError(
                "forge script failed:\n" + output[-8_000:]
            )
        tx_hashes = TX_HASH_RE.findall(output)
        broadcast_file = (
            contracts
            / "broadcast"
            / "AnvilSettlement.s.sol"
            / "31337"
            / "run-latest.json"
        )
        if not tx_hashes and broadcast_file.exists():
            broadcast = json.loads(broadcast_file.read_text(encoding="utf-8"))
            tx_hashes = [
                tx["hash"]
                for tx in broadcast.get("transactions", [])
                if isinstance(tx, dict) and isinstance(tx.get("hash"), str)
            ]
        if not tx_hashes:
            raise RuntimeError(
                "forge script completed without a transaction hash:\n" + output[-8_000:]
            )
        record: dict[str, object] = {
            "generated_by": "paper/scripts/m0_smoke.py",
            "started_at": started_at,
            "finished_at": _utc_now(),
            "os": platform.platform(),
            "chain_id": 31337,
            "rpc": rpc_url,
            "settlement_tx_count": 5,
            "tx_hash_sample": tx_hashes[-1],
            "tx_hashes_seen": tx_hashes,
            "broadcast_file": str(broadcast_file.relative_to(repo_root)),
        }
        (artifacts / "m0_smoke.json").write_text(
            json.dumps(record, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return record
    finally:
        if anvil.poll() is None:
            anvil.terminate()
            try:
                anvil.wait(timeout=5)
            except subprocess.TimeoutExpired:
                anvil.kill()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    args = parser.parse_args()
    record = run_smoke(args.repo_root.resolve())
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

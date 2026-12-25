"""End-to-end transaction gas decomposition and EIP-7623 / L2 sensitivity.

This script produces three artifacts for the JISA revision v2:

* ``paper/artifacts/pqc_gas_tx_decompose.csv``
    One row per scheme and decomposition mode.  With Foundry available it
    submits real end-to-end verification transactions on a local Anvil chain
    (``mode=measured_end_to_end_tx``) and decomposes each receipt into the
    Yellow Paper base cost (21,000), calldata cost, and EIP-7623 floor.  It
    also emits a *modeled* wire-calldata row per scheme that combines the
    committed wire sizes (``size_table.csv``) with the committed KAT verifier
    deltas (``pqc_gas_real.csv``).  If Foundry is unavailable only the modeled
    rows are produced and the JSON records ``foundry_available=false``.
* ``paper/artifacts/pqc_gas_tx_decompose.json``
    Method, environment, source artifact list, assumptions, measured
    transaction metadata, and block-limit probe results.
* ``paper/artifacts/l1_l2_eip7623_sensitivity.csv``
    Batch size (N = 1, 10, 50, 100, 500, 1000) x L1 gas price scenarios and
    explicitly *assumed* Base / Optimism / Arbitrum L2 scenarios.  Every
    gas-price, ETH-price, and L1 data-fee-scalar input is marked with an
    ``_assumed`` column; only the batch gas and calldata bytes are measured
    or extrapolated from measured rows.

The EIP-7623 (Prague/Pectra) transaction cost formula implemented here is:

    tokens       = zero_bytes + 4 * nonzero_bytes
    legacy_cost  = 4 * tokens                       (= 4*zero + 16*nonzero)
    floor_cost   = 10 * tokens                      (TOTAL_COST_FLOOR_PER_TOKEN)
    tx.gasUsed   = 21000 + max(legacy_cost + execution_gas, floor_cost)

where ``STANDARD_TOKEN_COST = 4`` and ``TOTAL_COST_FLOOR_PER_TOKEN = 10``.
Nothing in this file invents a benchmark number: every measured value comes
from a receipt returned by the local Anvil node, and every modeled value
comes from a committed artifact or a stated constant/assumption.

Usage::

    python3 benchmarks/pqc_gas_tx_decompose.py
    python3 benchmarks/pqc_gas_tx_decompose.py --skip-foundry   # modeled only
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Sequence

_REPO_ROOT_FOR_IMPORT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT_FOR_IMPORT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT_FOR_IMPORT))

from benchmarks.common import append_manifest, git_state, utc_now  # noqa: E402

# --------------------------------------------------------------------------
# EIP-7623 and block-limit constants (the brief's fixed protocol parameters)
# --------------------------------------------------------------------------
INTRINSIC_GAS = 21_000
STANDARD_TOKEN_COST = 4
TOTAL_COST_FLOOR_PER_TOKEN = 10
EIP7825_TX_GAS_CAP = 16_777_216  # 2^24, EIP-7825 transaction gas limit cap
BLOCK_GAS_LIMIT_30M = 30_000_000
BLOCK_GAS_LIMIT_36M = 36_000_000

# The deployment genesis key of local Anvil nodes (never used on a public
# chain and deterministic across runs).
ANVIL_PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
ANVIL_CHAIN_ID = 31337
HIGH_BLOCK_GAS_LIMIT = 100_000_000
DEFAULT_MEASURE_TX_GAS = 60_000_000

# Sensitivity model assumptions (all labelled `_assumed` in the CSV).
ETH_PRICE_USD_ASSUMED = 3000.0
L1_GAS_PRICE_SCENARIOS_GWEI = (
    ("l1_low", 0.001),
    ("l1_base", 0.01),
    ("l1_high", 0.1),
)
L1_GAS_PRICE_FOR_L2_USD_ASSUMED_GWEI = 0.01
L1_DATA_FEE_SCALAR_ASSUMED = 1.0
L2_ASSUMED_SCENARIOS = (
    # environment, scenario label, assumed L2 execution gas price (gwei)
    ("base", "l2_base_assumed", 0.001),
    ("optimism", "l2_base_assumed", 0.001),
    ("arbitrum", "l2_base_assumed", 0.01),
)
PAYMENT_VALUES_USD = (0.01, 0.10, 1.00)
V3_BATCH_SIZES_MEASURED = (10, 50, 100)
V3_BATCH_SIZES = (10, 50, 100, 500, 1000)

DECOMPOSE_FIELDS = (
    "scheme",
    "parameter_set",
    "arm",
    "mode",
    "status",
    "tx_input_bytes",
    "zero_bytes",
    "nonzero_bytes",
    "tokens_in_calldata",
    "intrinsic_gas",
    "legacy_calldata_gas",
    "eip7623_floor_gas",
    "execution_gas",
    "execution_gas_source",
    "total_tx_gas_eip7623",
    "receipt_gas_used",
    "floor_binds",
    "formula_matches_receipt",
    "exceeds_tx_cap_eip7825_16777216",
    "exceeds_30m_block_limit",
    "exceeds_36m_block_limit",
    "verifier_calldata_scope",
    "evidence_source",
    "tx_hash",
    "notes",
)

SENSITIVITY_FIELDS = (
    "architecture",
    "scheme",
    "n_batch",
    "environment",
    "scenario",
    "gas_basis_status",
    "batch_total_gas",
    "calldata_bytes_total",
    "tokens_basis",
    "tokens_total",
    "eip7623_floor_gas_total",
    "effective_gas_per_payment",
    "l2_gas_price_gwei_assumed",
    "l1_gas_price_gwei",
    "l1_data_fee_scalar_assumed",
    "eth_price_usd_assumed",
    "execution_cost_usd",
    "l1_data_cost_usd",
    "total_cost_usd",
    "fee_per_payment_usd",
    "payment_value_usd",
    "svr",
    "meets_target_phi_0_01",
    "meets_target_phi_0_001",
    "assumption_note",
)

SCHEME_META: dict[str, dict[str, str]] = {
    "ecdsa-secp256k1": {"parameter_set": "ECDSA-secp256k1"},
    "ml-dsa-44": {"parameter_set": "ML-DSA-44"},
    "ml-dsa-65": {"parameter_set": "ML-DSA-65"},
    "falcon-512": {"parameter_set": "Falcon-512"},
    "hybrid": {"parameter_set": "ECDSA+ML-DSA-65 hybrid"},
}
SCHEME_ORDER = ("ecdsa-secp256k1", "ml-dsa-44", "ml-dsa-65", "falcon-512", "hybrid")
PQC_SCHEMES = ("ml-dsa-44", "ml-dsa-65", "falcon-512")
KAT_SCHEME_TO_REPO_SCHEME = {
    "ml-dsa-44": "ml-dsa-44",
    "ml-dsa-65": "ml-dsa-65",
    "falcon-512": "falcon-512",
}


# --------------------------------------------------------------------------
# Pure helpers (unit-testable, deterministic)
# --------------------------------------------------------------------------
def byte_stats(data: bytes) -> tuple[int, int, int]:
    """Return (zero_bytes, nonzero_bytes, tokens) for EIP-7623."""

    zero = sum(1 for value in data if value == 0)
    nonzero = len(data) - zero
    return zero, nonzero, zero + 4 * nonzero


def eip7623_tx_gas(execution_gas: int, zero_bytes: int, nonzero_bytes: int) -> dict[str, int | bool]:
    """Apply the EIP-7623 transaction gas formula to one transaction."""

    tokens = zero_bytes + 4 * nonzero_bytes
    legacy_calldata = STANDARD_TOKEN_COST * tokens  # 4*zero + 16*nonzero
    floor = TOTAL_COST_FLOOR_PER_TOKEN * tokens
    legacy_total = legacy_calldata + execution_gas
    total = INTRINSIC_GAS + max(legacy_total, floor)
    return {
        "tokens": tokens,
        "legacy_calldata_gas": legacy_calldata,
        "eip7623_floor_gas": floor,
        "total_tx_gas": total,
        "floor_binds": floor > legacy_total,
    }


def expected_zero_bytes(total_bytes: int) -> int:
    """Expected zero bytes under a uniform byte distribution (1/256)."""

    return int(round(total_bytes / 256))


def format_number(value: float, digits: int = 10) -> str:
    """Format a float deterministically without trailing zeros."""

    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, fieldnames: Sequence[str], rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fieldnames), extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def _bool(value: bool) -> str:
    return "true" if value else "false"


# --------------------------------------------------------------------------
# Foundry discovery and JSON-RPC / Anvil plumbing
# --------------------------------------------------------------------------
def _foundry_candidates() -> list[Path]:
    candidates: list[Path] = []
    env_dir = os.environ.get("FOUNDRY_BIN")
    if env_dir:
        candidates.append(Path(env_dir))
    for name in ("forge", "anvil"):
        located = shutil.which(name)
        if located:
            candidates.append(Path(located).resolve().parent)
    candidates.extend(
        [
            Path.home() / ".foundry" / "bin",
            Path("/workspace/.foundry/bin"),
        ]
    )
    return candidates


def find_foundry() -> dict[str, Any]:
    """Locate forge/anvil on PATH or in common Foundry install locations."""

    exe = ".exe" if os.name == "nt" else ""
    for directory in _foundry_candidates():
        forge = directory / f"forge{exe}"
        anvil = directory / f"anvil{exe}"
        if forge.exists() and anvil.exists():
            return {
                "available": True,
                "bin_dir": str(directory),
                "forge": str(forge),
                "anvil": str(anvil),
                "forge_version": _command_first_line([str(forge), "--version"]),
                "anvil_version": _command_first_line([str(anvil), "--version"]),
            }
    return {
        "available": False,
        "bin_dir": "",
        "forge": "forge",
        "anvil": "anvil",
        "forge_version": "unavailable",
        "anvil_version": "unavailable",
    }


def _command_first_line(command: Sequence[str]) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable: {exc}"
    lines = (result.stdout or result.stderr).splitlines()
    return lines[0].strip() if lines else f"exit={result.returncode}"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as handle:
        handle.bind(("127.0.0.1", 0))
        return int(handle.getsockname()[1])


class RpcError(RuntimeError):
    """Raised when a JSON-RPC call returns an error object."""


class RpcClient:
    """Minimal JSON-RPC client over urllib (no third-party web3 dependency)."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._id = 0

    def call(self, method: str, params: Sequence[Any] | None = None) -> Any:
        self._id += 1
        payload = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method, "params": list(params or [])}).encode()
        request = urllib.request.Request(self.url, data=payload, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                body = json.loads(response.read())
        except urllib.error.URLError as exc:
            raise RpcError(f"{method}: transport error: {exc}") from exc
        if "error" in body:
            error = body["error"]
            raise RpcError(f"{method}: {error.get('message', error)}")
        return body.get("result")

    def wait_receipt(self, tx_hash: str, attempts: int = 200, interval: float = 0.1) -> dict[str, Any]:
        for _ in range(attempts):
            receipt = self.call("eth_getTransactionReceipt", [tx_hash])
            if receipt is not None:
                return receipt
            time.sleep(interval)
        raise RpcError(f"receipt timeout for {tx_hash}")


class AnvilNode:
    """Context manager that launches a local Anvil node on a free port."""

    def __init__(self, anvil: str, *, hardfork: str, gas_limit: int, extra_args: Sequence[str] = ()) -> None:
        self.anvil = anvil
        self.hardfork = hardfork
        self.gas_limit = gas_limit
        self.extra_args = list(extra_args)
        self.port = _free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.process: subprocess.Popen[bytes] | None = None
        self.error_log: Path | None = None

    def __enter__(self) -> "AnvilNode":
        env = os.environ.copy()
        command = [
            self.anvil,
            "--port",
            str(self.port),
            "--chain-id",
            str(ANVIL_CHAIN_ID),
            "--hardfork",
            self.hardfork,
            "--gas-limit",
            str(self.gas_limit),
            "--silent",
            *self.extra_args,
        ]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env)
        client = RpcClient(self.url)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                stderr = self.process.stderr.read().decode(errors="replace") if self.process.stderr else ""
                raise RuntimeError(f"anvil exited early: {stderr[-500:]}")
            try:
                chain_id = client.call("eth_chainId")
                if int(str(chain_id), 16) == ANVIL_CHAIN_ID:
                    return self
            except (RpcError, ValueError, urllib.error.URLError):
                pass
            time.sleep(0.2)
        self.__exit__(None, None, None)
        raise RuntimeError("anvil did not become ready within 30 s")

    def __exit__(self, *_exc: object) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)


class TxSender:
    """Signs and submits legacy-free (type 2) transactions with eth_account."""

    def __init__(self, client: RpcClient, private_key: str = ANVIL_PRIVATE_KEY) -> None:
        from eth_account import Account

        self.client = client
        self.account = Account.from_key(private_key)
        self.address = self.account.address

    def send(
        self,
        *,
        to: str | None,
        data: bytes | str,
        gas: int,
        value: int = 0,
        max_fee_gwei: int = 10,
        priority_fee_gwei: int = 1,
    ) -> tuple[str, dict[str, Any]]:
        if isinstance(data, str):
            data = bytes.fromhex(data[2:] if data.startswith("0x") else data)
        nonce = int(self.client.call("eth_getTransactionCount", [self.address, "pending"]), 16)
        tx: dict[str, Any] = {
            "to": to,
            "value": value,
            "gas": gas,
            "maxFeePerGas": max_fee_gwei * 10**9,
            "maxPriorityFeePerGas": priority_fee_gwei * 10**9,
            "nonce": nonce,
            "chainId": ANVIL_CHAIN_ID,
            "data": "0x" + data.hex(),
        }
        signed = self.account.sign_transaction(tx)
        raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction")
        tx_hash = self.client.call("eth_sendRawTransaction", ["0x" + raw.hex()])
        receipt = self.client.wait_receipt(tx_hash)
        return tx_hash, receipt

    def eth_call(self, *, to: str, data: bytes, gas: int | None = None) -> bytes:
        call: dict[str, Any] = {"from": self.address, "to": to, "data": "0x" + data.hex()}
        if gas is not None:
            call["gas"] = hex(gas)
        result = self.client.call("eth_call", [call, "latest"])
        return bytes.fromhex(result[2:])


def _selector(signature: str) -> bytes:
    from eth_utils import keccak

    return keccak(text=signature)[:4]


def deploy_contract(forge: str, bin_dir: str, rpc_url: str, contracts_dir: Path, target: str) -> str:
    """Deploy a contract with ``forge create`` and return its address."""

    env = os.environ.copy()
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [forge, "create", target, "--rpc-url", rpc_url, "--private-key", ANVIL_PRIVATE_KEY, "--broadcast"],
        cwd=contracts_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    output = result.stdout + result.stderr
    match = re.search(r"Deployed to: (0x[0-9a-fA-F]{40})", output)
    if result.returncode != 0 or match is None:
        raise RuntimeError(f"forge create {target} failed: {output[-1500:]}")
    return match.group(1)


# --------------------------------------------------------------------------
# Committed KAT vector extraction
# --------------------------------------------------------------------------
def _parse_mldsa44_vector0(contracts_dir: Path) -> dict[str, Any]:
    """Extract the ML-DSA-44 KAT vector 0 literals from the committed test."""

    text = (contracts_dir / "test" / "ZKNOX_MLDSA44_KAT.t.sol").read_text(encoding="utf-8")
    ahat = [[[0] * 32 for _ in range(4)] for _ in range(4)]
    for i, j, k, value in re.findall(r"aHat\[(\d+)\]\[(\d+)\]\[(\d+)\] = uint256\(0x([0-9a-fA-F]+)\)", text):
        ahat[int(i)][int(j)][int(k)] = int(value, 16)
    t1 = [[0] * 32 for _ in range(4)]
    for i, k, value in re.findall(r"t1\[(\d+)\]\[(\d+)\] = uint256\(0x([0-9a-fA-F]+)\)", text):
        t1[int(i)][int(k)] = int(value, 16)
    tr = bytes.fromhex(re.search(r'bytes memory tr =\s*hex"([0-9a-fA-F]+)"', text).group(1))
    signature = bytes.fromhex(re.search(r'bytes memory sig =\s*hex"([0-9a-fA-F]+)"', text).group(1))
    message = bytes.fromhex(re.search(r'bytes memory msgs = hex"([0-9a-fA-F]+)"', text).group(1))
    if sum(1 for value in ahat[0][0] if value) == 0 and ahat[0][0][0] == 0:
        raise RuntimeError("failed to parse aHat entries from ZKNOX_MLDSA44_KAT.t.sol")
    return {"ahat": ahat, "tr": tr, "t1": t1, "signature": signature, "message": message}


def _parse_falcon512_vector0(contracts_dir: Path) -> dict[str, Any]:
    """Extract the Falcon-512 KAT vector 0 literals from the committed test."""

    text = (contracts_dir / "test" / "ZKNOX_Falcon512_KAT.t.sol").read_text(encoding="utf-8")
    pk = bytes.fromhex(re.search(r'bytes memory pk=hex"([0-9a-fA-F]+)"', text).group(1))
    sm = bytes.fromhex(re.search(r'bytes memory sm=hex"([0-9a-fA-F]+)"', text).group(1))
    mlen_match = re.search(r"decompress_KAT\(pk, sm, (\d+)\)", text)
    mlen = int(mlen_match.group(1)) if mlen_match else 33
    return {"pk": pk, "sm": sm, "mlen": mlen}


def _load_mldsa65_vector0(contracts_dir: Path) -> dict[str, bytes]:
    vectors = json.loads((contracts_dir / "test" / "vectors" / "ml_dsa_65_verify.json").read_text(encoding="utf-8"))
    vector = next(item for item in vectors if item.get("expected") is True)
    return {
        "pk": bytes.fromhex(vector["pkey"][2:]),
        "message": bytes.fromhex(vector["msg"][2:]),
        "ctx": bytes.fromhex(vector["ctx"][2:]),
        "signature": bytes.fromhex(vector["sig"][2:]),
    }


# --------------------------------------------------------------------------
# End-to-end measurement
# --------------------------------------------------------------------------
def _tx_evidence(tx_hash: str, receipt: dict[str, Any], data: bytes, gas_requested: int) -> dict[str, Any]:
    zero, nonzero, tokens = byte_stats(data)
    gas_used = int(str(receipt["gasUsed"]), 16)
    status = int(str(receipt["status"]), 16)
    evidence: dict[str, Any] = {
        "tx_hash": tx_hash,
        "status": "success" if status == 1 else f"failed_status_{status}",
        "receipt_status": status,
        "gas_used": gas_used,
        "gas_requested": gas_requested,
        "tx_input_bytes": len(data),
        "zero_bytes": zero,
        "nonzero_bytes": nonzero,
        "tokens_in_calldata": tokens,
        "legacy_calldata_gas": STANDARD_TOKEN_COST * tokens,
        "eip7623_floor_gas": TOTAL_COST_FLOOR_PER_TOKEN * tokens,
    }
    if status == 1:
        execution = gas_used - INTRINSIC_GAS - STANDARD_TOKEN_COST * tokens
        evidence["execution_gas_implied"] = execution
        formula = eip7623_tx_gas(execution, zero, nonzero)
        evidence["formula_total_tx_gas"] = formula["total_tx_gas"]
        evidence["floor_binds"] = formula["floor_binds"]
        evidence["formula_matches_receipt"] = formula["total_tx_gas"] == gas_used
    return evidence


def _measure_ml_dsa_44(
    forge: str, bin_dir: str, rpc_url: str, contracts_dir: Path, node: AnvilNode, sender: TxSender, addresses: dict[str, str]
) -> dict[str, Any]:
    """Measure ML-DSA-44 setKey (one-time) and verify transactions."""

    from eth_abi import decode as abi_decode, encode as abi_encode

    vector = _parse_mldsa44_vector0(contracts_dir)
    ahat_encoded = abi_encode(["uint256[][][]"], [vector["ahat"]])
    t1_encoded = abi_encode(["uint256[][]"], [vector["t1"]])
    public_key_data = abi_encode(["bytes", "bytes", "bytes"], [ahat_encoded, vector["tr"], t1_encoded])
    set_key_data = _selector("setKey(bytes)") + abi_encode(["bytes"], [public_key_data])
    # eth_call simulates SSTORE2.write without changing state: the returned
    # 20-byte pointer is the deterministic CREATE address of the data contract.
    pointer = abi_decode(["bytes"], sender.eth_call(to=addresses["ZKNOX_dilithium"], data=set_key_data))[0]
    set_key_hash, set_key_receipt = sender.send(to=addresses["ZKNOX_dilithium"], data=set_key_data, gas=10_000_000)
    set_key_evidence = _tx_evidence(set_key_hash, set_key_receipt, set_key_data, 10_000_000)
    set_key_evidence["public_key_data_bytes"] = len(public_key_data)

    verify_data = _selector("verifyMLDSA44(address,bytes,bytes,bytes)") + abi_encode(
        ["address", "bytes", "bytes", "bytes"],
        [addresses["ZKNOX_dilithium"], pointer, vector["message"], vector["signature"]],
    )
    preflight = sender.eth_call(to=addresses["TxGasHarness"], data=verify_data, gas=DEFAULT_MEASURE_TX_GAS)
    verified_bool = bool(int.from_bytes(preflight[-32:], "big")) if len(preflight) >= 32 else False
    tx_hash, receipt = sender.send(to=addresses["TxGasHarness"], data=verify_data, gas=DEFAULT_MEASURE_TX_GAS)
    evidence = _tx_evidence(tx_hash, receipt, verify_data, DEFAULT_MEASURE_TX_GAS)
    evidence["preflight_returns_true"] = verified_bool
    evidence["signature_bytes"] = len(vector["signature"])
    evidence["message_bytes"] = len(vector["message"])
    evidence["public_key_pointer_bytes"] = len(pointer)
    evidence["one_time_key_registration"] = set_key_evidence
    return evidence


def _measure_ml_dsa_65(
    contracts_dir: Path, node: AnvilNode, sender: TxSender, addresses: dict[str, str]
) -> dict[str, Any]:
    from eth_abi import encode as abi_encode

    vector = _load_mldsa65_vector0(contracts_dir)
    data = _selector("verifyMLDSA65(bytes,bytes,bytes,bytes)") + abi_encode(
        ["bytes", "bytes", "bytes", "bytes"], [vector["pk"], vector["message"], vector["signature"], vector["ctx"]]
    )
    preflight = sender.eth_call(to=addresses["TxGasHarness"], data=data, gas=DEFAULT_MEASURE_TX_GAS)
    tx_hash, receipt = sender.send(to=addresses["TxGasHarness"], data=data, gas=DEFAULT_MEASURE_TX_GAS)
    evidence = _tx_evidence(tx_hash, receipt, data, DEFAULT_MEASURE_TX_GAS)
    evidence["preflight_returns_true"] = bool(int.from_bytes(preflight[-32:], "big"))
    evidence["public_key_bytes"] = len(vector["pk"])
    evidence["signature_bytes"] = len(vector["signature"])
    evidence["message_bytes"] = len(vector["message"])
    evidence["ctx_bytes"] = len(vector["ctx"])
    return evidence


def _measure_falcon_512(
    contracts_dir: Path, node: AnvilNode, sender: TxSender, addresses: dict[str, str]
) -> dict[str, Any]:
    from eth_abi import decode as abi_decode, encode as abi_encode

    vector = _parse_falcon512_vector0(contracts_dir)
    inputs_data = _selector("falconInputs(bytes,bytes,uint256)") + abi_encode(
        ["bytes", "bytes", "uint256"], [vector["pk"], vector["sm"], vector["mlen"]]
    )
    salt, cs2, ntth, message = abi_decode(
        ["bytes", "uint256[]", "uint256[]", "bytes"],
        sender.eth_call(to=addresses["TxGasHarness"], data=inputs_data),
    )
    verify_data = _selector("verify(bytes,bytes,uint256[],uint256[])") + abi_encode(
        ["bytes", "bytes", "uint256[]", "uint256[]"], [message, salt, cs2, ntth]
    )
    preflight = sender.eth_call(to=addresses["ZKNOX_falcon"], data=verify_data, gas=20_000_000)
    tx_hash, receipt = sender.send(to=addresses["ZKNOX_falcon"], data=verify_data, gas=20_000_000)
    evidence = _tx_evidence(tx_hash, receipt, verify_data, 20_000_000)
    evidence["preflight_returns_true"] = bool(int.from_bytes(preflight[-32:], "big"))
    evidence["compressed_public_key_bytes"] = len(vector["pk"])
    evidence["compressed_signature_sm_bytes"] = len(vector["sm"])
    evidence["compact_ntth_words"] = len(ntth)
    evidence["compact_cs2_words"] = len(cs2)
    evidence["salt_bytes"] = len(salt)
    evidence["message_bytes"] = len(message)
    return evidence


def _measure_ecdsa(sender: TxSender, addresses: dict[str, str]) -> dict[str, Any]:
    from eth_abi import encode as abi_encode
    from eth_account import Account

    digest = bytes.fromhex("11" * 32)
    signed = Account.unsafe_sign_hash(digest, private_key=ANVIL_PRIVATE_KEY)
    r = int(signed.r).to_bytes(32, "big")
    s = int(signed.s).to_bytes(32, "big")
    data = _selector("verify(bytes32,uint8,bytes32,bytes32,address)") + abi_encode(
        ["bytes32", "uint8", "bytes32", "bytes32", "address"],
        [digest, signed.v, r, s, sender.address],
    )
    tx_hash, receipt = sender.send(to=addresses["ECDSAVerifier"], data=data, gas=200_000)
    return _tx_evidence(tx_hash, receipt, data, 200_000)


def _probe_block_limit(
    forge: str,
    bin_dir: str,
    contracts_dir: Path,
    anvil: str,
    *,
    block_gas_limit: int,
    vector65: dict[str, bytes],
    hardfork: str = "prague",
    enable_tx_gas_limit: bool = False,
) -> dict[str, Any]:
    """Deploy the harness on a fresh node and attempt the ML-DSA-65 tx.

    Three outcomes are recorded without raising: ``rejected`` (the node
    refuses the transaction), ``out_of_gas`` (receipt status 0), or
    ``success`` (receipt status 1 with the measured gas).
    """

    from eth_abi import encode as abi_encode

    result: dict[str, Any] = {
        "block_gas_limit": block_gas_limit,
        "hardfork": hardfork,
        "enable_tx_gas_limit": enable_tx_gas_limit,
        "outcome": "not_run",
    }
    extra_args = ["--enable-tx-gas-limit"] if enable_tx_gas_limit else []
    try:
        with AnvilNode(anvil, hardfork=hardfork, gas_limit=block_gas_limit, extra_args=extra_args) as node:
            client = RpcClient(node.url)
            sender = TxSender(client)
            harness = deploy_contract(forge, bin_dir, node.url, contracts_dir, "src/TxGasHarness.sol:TxGasHarness")
            data = _selector("verifyMLDSA65(bytes,bytes,bytes,bytes)") + abi_encode(
                ["bytes", "bytes", "bytes", "bytes"],
                [vector65["pk"], vector65["message"], vector65["signature"], vector65["ctx"]],
            )
            # (a) tx gas limit above the block gas limit: node refuses the tx.
            overflow_gas = block_gas_limit + 1_000_000
            try:
                sender.send(to=harness, data=data, gas=overflow_gas)
                result["above_block_limit_send"] = "accepted"
            except RpcError as exc:
                result["above_block_limit_send"] = "rejected"
                result["above_block_limit_error"] = str(exc)[:300]
            # (b) tx gas limit just below the block gas limit: executes or runs out of gas.
            nonce = int(client.call("eth_getTransactionCount", [sender.address, "pending"]), 16)
            gas_try = min(block_gas_limit - 100_000, EIP7825_TX_GAS_CAP if enable_tx_gas_limit else block_gas_limit - 100_000)
            try:
                tx_obj = {
                    "to": harness,
                    "value": 0,
                    "gas": gas_try,
                    "maxFeePerGas": 10 * 10**9,
                    "maxPriorityFeePerGas": 1 * 10**9,
                    "nonce": nonce,
                    "chainId": ANVIL_CHAIN_ID,
                    "data": "0x" + data.hex(),
                }
                signed = sender.account.sign_transaction(tx_obj)
                raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction")
                tx_hash = client.call("eth_sendRawTransaction", ["0x" + raw.hex()])
                receipt = client.wait_receipt(tx_hash)
                status = int(str(receipt["status"]), 16)
                result["tx_hash"] = tx_hash
                result["gas_requested"] = gas_try
                result["gas_used"] = int(str(receipt["gasUsed"]), 16)
                result["outcome"] = "success" if status == 1 else "out_of_gas"
            except RpcError as exc:
                result["tx_error"] = str(exc)[:300]
                result["outcome"] = "send_rejected"
    except Exception as exc:  # pragma: no cover - environment dependent
        result["outcome"] = "probe_error"
        result["error"] = f"{type(exc).__name__}: {exc}"[:400]
    return result


def measure_with_foundry(foundry: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    """Run all end-to-end measurements on local Anvil nodes."""

    contracts_dir = repo_root / "contracts"
    forge = foundry["forge"]
    anvil = foundry["anvil"]
    bin_dir = foundry["bin_dir"]
    env = os.environ.copy()
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    build = subprocess.run(
        [forge, "build"], cwd=contracts_dir, env=env, capture_output=True, text=True, timeout=900, check=False
    )
    if build.returncode != 0:
        raise RuntimeError(f"forge build failed: {(build.stdout + build.stderr)[-1500:]}")

    measurements: dict[str, Any] = {"transactions": {}, "auxiliary": {}, "probes": {}}
    with AnvilNode(anvil, hardfork="prague", gas_limit=HIGH_BLOCK_GAS_LIMIT) as node:
        client = RpcClient(node.url)
        sender = TxSender(client)
        addresses = {
            "TxGasHarness": deploy_contract(forge, bin_dir, node.url, contracts_dir, "src/TxGasHarness.sol:TxGasHarness"),
            "ZKNOX_dilithium": deploy_contract(
                forge, bin_dir, node.url, contracts_dir, "lib/zknox-ethdilithium/src/ZKNOX_dilithium.sol:ZKNOX_dilithium"
            ),
            "ZKNOX_falcon": deploy_contract(
                forge, bin_dir, node.url, contracts_dir, "lib/zknox-ethfalcon/src/ZKNOX_falcon.sol:ZKNOX_falcon"
            ),
            "ECDSAVerifier": deploy_contract(forge, bin_dir, node.url, contracts_dir, "src/ECDSAVerifier.sol:ECDSAVerifier"),
        }
        measurements["node"] = {
            "hardfork": "prague",
            "block_gas_limit": HIGH_BLOCK_GAS_LIMIT,
            "chain_id": ANVIL_CHAIN_ID,
            "contracts": addresses,
        }
        measurements["transactions"]["ecdsa-secp256k1"] = _measure_ecdsa(sender, addresses)
        mldsa44 = _measure_ml_dsa_44(forge, bin_dir, node.url, contracts_dir, node, sender, addresses)
        measurements["auxiliary"]["ml-dsa-44_key_registration"] = mldsa44.pop("one_time_key_registration")
        measurements["transactions"]["ml-dsa-44"] = mldsa44
        measurements["transactions"]["ml-dsa-65"] = _measure_ml_dsa_65(contracts_dir, node, sender, addresses)
        measurements["transactions"]["falcon-512"] = _measure_falcon_512(contracts_dir, node, sender, addresses)

    vector65 = _load_mldsa65_vector0(contracts_dir)
    measurements["probes"]["block_limit_30m"] = _probe_block_limit(
        forge, bin_dir, contracts_dir, anvil, block_gas_limit=BLOCK_GAS_LIMIT_30M, vector65=vector65
    )
    measurements["probes"]["block_limit_36m"] = _probe_block_limit(
        forge, bin_dir, contracts_dir, anvil, block_gas_limit=BLOCK_GAS_LIMIT_36M, vector65=vector65
    )
    measurements["probes"]["eip7825_tx_gas_cap_osaka"] = _probe_block_limit(
        forge,
        bin_dir,
        contracts_dir,
        anvil,
        block_gas_limit=HIGH_BLOCK_GAS_LIMIT,
        vector65=vector65,
        hardfork="osaka",
        enable_tx_gas_limit=True,
    )
    return measurements


# --------------------------------------------------------------------------
# Artifact loading and decomposition rows
# --------------------------------------------------------------------------
def load_source_artifacts(repo_root: Path) -> dict[str, Any]:
    artifacts = repo_root / "paper" / "artifacts"
    size_rows = _load_csv(artifacts / "size_table.csv")
    kat_rows = _load_csv(artifacts / "pqc_gas_real.csv")
    gas_rows = _load_csv(artifacts / "gas_table.csv")
    robustness = json.loads((artifacts / "pqc_gas_robustness.json").read_text(encoding="utf-8"))
    return {
        "size_table": {row["scheme"]: row for row in size_rows},
        "pqc_gas_real": {row["scheme"]: row for row in kat_rows},
        "gas_table": gas_rows,
        "robustness": robustness,
    }


def _flags(total_tx_gas: int) -> dict[str, str]:
    return {
        "exceeds_tx_cap_eip7825_16777216": _bool(total_tx_gas > EIP7825_TX_GAS_CAP),
        "exceeds_30m_block_limit": _bool(total_tx_gas > BLOCK_GAS_LIMIT_30M),
        "exceeds_36m_block_limit": _bool(total_tx_gas > BLOCK_GAS_LIMIT_36M),
    }


def build_decomposition_rows(
    sources: dict[str, Any], measurements: dict[str, Any] | None
) -> list[dict[str, Any]]:
    """Build every row of pqc_gas_tx_decompose.csv."""

    rows: list[dict[str, Any]] = []
    measured_txs = (measurements or {}).get("transactions", {})

    for scheme in SCHEME_ORDER:
        meta = SCHEME_META[scheme]

        # --- measured end-to-end transaction (Foundry/Anvil only) ---
        evidence = measured_txs.get(scheme)
        if evidence and evidence.get("status") == "success":
            zero = int(evidence["zero_bytes"])
            nonzero = int(evidence["nonzero_bytes"])
            execution = int(evidence["execution_gas_implied"])
            formula = eip7623_tx_gas(execution, zero, nonzero)
            total = formula["total_tx_gas"]
            scope = {
                "ecdsa-secp256k1": "ecrecover_verify_args_5_static_fields",
                "ml-dsa-44": "onchain_registered_key_pointer_20B_plus_33B_message_plus_2420B_signature",
                "ml-dsa-65": "public_key_1952B_plus_message_2793B_plus_signature_3309B_plus_ctx_183B_in_calldata",
                "falcon-512": "ntth_1024B_plus_message_33B_plus_salt_40B_plus_cs2_1024B_in_calldata",
            }.get(scheme, "measured_transaction")
            rows.append(
                {
                    "scheme": scheme,
                    "parameter_set": meta["parameter_set"],
                    "arm": "direct_verifier_tx",
                    "mode": "measured_end_to_end_tx",
                    "status": "measured",
                    "tx_input_bytes": evidence["tx_input_bytes"],
                    "zero_bytes": zero,
                    "nonzero_bytes": nonzero,
                    "tokens_in_calldata": formula["tokens"],
                    "intrinsic_gas": INTRINSIC_GAS,
                    "legacy_calldata_gas": formula["legacy_calldata_gas"],
                    "eip7623_floor_gas": formula["eip7623_floor_gas"],
                    "execution_gas": execution,
                    "execution_gas_source": "measured_receipt_minus_intrinsic_and_calldata",
                    "total_tx_gas_eip7623": total,
                    "receipt_gas_used": evidence["gas_used"],
                    "floor_binds": _bool(formula["floor_binds"]),
                    "formula_matches_receipt": _bool(formula["total_tx_gas"] == evidence["gas_used"]),
                    **_flags(total),
                    "verifier_calldata_scope": scope,
                    "evidence_source": "local_anvil_receipt",
                    "tx_hash": evidence["tx_hash"],
                    "notes": (
                        "Receipt from a real transaction on local Anvil (Prague, block gas limit 100,000,000); "
                        "execution_gas is implied as receipt.gasUsed - 21000 - 4*tokens."
                    ),
                }
            )
            if scheme == "ml-dsa-44":
                reg = measurements["auxiliary"]["ml-dsa-44_key_registration"]  # type: ignore[index]
                reg_zero = int(reg["zero_bytes"])
                reg_nonzero = int(reg["nonzero_bytes"])
                reg_exec = int(reg["gas_used"]) - INTRINSIC_GAS - STANDARD_TOKEN_COST * (reg_zero + 4 * reg_nonzero)
                reg_formula = eip7623_tx_gas(reg_exec, reg_zero, reg_nonzero)
                reg_total = reg_formula["total_tx_gas"]
                rows.append(
                    {
                        "scheme": scheme,
                        "parameter_set": meta["parameter_set"],
                        "arm": "key_registration_tx",
                        "mode": "measured_key_registration_tx",
                        "status": "measured",
                        "tx_input_bytes": reg["tx_input_bytes"],
                        "zero_bytes": reg_zero,
                        "nonzero_bytes": reg_nonzero,
                        "tokens_in_calldata": reg_formula["tokens"],
                        "intrinsic_gas": INTRINSIC_GAS,
                        "legacy_calldata_gas": reg_formula["legacy_calldata_gas"],
                        "eip7623_floor_gas": reg_formula["eip7623_floor_gas"],
                        "execution_gas": reg_exec,
                        "execution_gas_source": "measured_receipt_minus_intrinsic_and_calldata",
                        "total_tx_gas_eip7623": reg_total,
                        "receipt_gas_used": reg["gas_used"],
                        "floor_binds": _bool(reg_formula["floor_binds"]),
                        "formula_matches_receipt": _bool(reg_formula["total_tx_gas"] == reg["gas_used"]),
                        **_flags(reg_total),
                        "verifier_calldata_scope": f"sstore2_public_key_data_{reg.get('public_key_data_bytes', '')}B_upload",
                        "evidence_source": "local_anvil_receipt",
                        "tx_hash": reg["tx_hash"],
                        "notes": (
                            "One-time ZKNOX ML-DSA-44 setKey transaction (SSTORE2 upload of the expanded public key); "
                            "amortized over payments that reuse the registered key."
                        ),
                    }
                )

        # --- modeled wire-calldata EIP-7623 decomposition ---
        size_row = sources["size_table"][scheme]
        calldata_bytes = int(size_row["calldata_bytes"])
        zero = expected_zero_bytes(calldata_bytes)
        nonzero = calldata_bytes - zero
        if scheme == "ecdsa-secp256k1":
            v0_verify = next(
                row for row in sources["gas_table"] if row["variant"] == "V0" and row["scheme"] == scheme
            )
            execution = int(v0_verify["g_verify"])
            execution_source = "measured_upstream_artifact_gas_table_V0_verify"
        elif scheme == "hybrid":
            v0_verify = next(
                row for row in sources["gas_table"] if row["variant"] == "V0" and row["scheme"] == "ecdsa-secp256k1"
            )
            execution = int(v0_verify["g_verify"]) + int(sources["pqc_gas_real"]["ml-dsa-65"]["gas_used"])
            execution_source = "modeled_sum_of_measured_components_ecrecover_plus_VeriPQ_MLDSA65"
        else:
            execution = int(sources["pqc_gas_real"][scheme]["gas_used"])
            execution_source = "measured_upstream_kat_pqc_gas_real_csv"
        formula = eip7623_tx_gas(execution, zero, nonzero)
        total = formula["total_tx_gas"]
        rows.append(
            {
                "scheme": scheme,
                "parameter_set": meta["parameter_set"],
                "arm": "direct_verifier_tx_modeled_wire",
                "mode": "modeled_wire_calldata_eip7623",
                "status": "modeled",
                "tx_input_bytes": calldata_bytes,
                "zero_bytes": zero,
                "nonzero_bytes": nonzero,
                "tokens_in_calldata": formula["tokens"],
                "intrinsic_gas": INTRINSIC_GAS,
                "legacy_calldata_gas": formula["legacy_calldata_gas"],
                "eip7623_floor_gas": formula["eip7623_floor_gas"],
                "execution_gas": execution,
                "execution_gas_source": execution_source,
                "total_tx_gas_eip7623": total,
                "receipt_gas_used": "",
                "floor_binds": _bool(formula["floor_binds"]),
                "formula_matches_receipt": "",
                **_flags(total),
                "verifier_calldata_scope": "hypothetical_6_static_fields_plus_signature_and_public_key_bytes",
                "evidence_source": "size_table.csv + pqc_gas_real.csv (modeled EIP-7623)",
                "tx_hash": "",
                "notes": (
                    "Modeled: calldata bytes copied from committed size_table.csv; zero-byte count is the "
                    "expected value under a uniform byte distribution (1/256); execution gas is the committed "
                    "KAT gasleft delta (or the V0 verify row for ECDSA baseline)."
                ),
            }
        )

    return rows


def _v3_batch_gas_and_calldata(
    gas_rows: list[dict[str, str]], scheme: str, n_batch: int
) -> tuple[int, int, str]:
    """Return (batch_total_gas, calldata_bytes_total, status) for V3 at N."""

    by_n = {
        int(row["n_batch"]): row
        for row in gas_rows
        if row["variant"] == "V3" and row["scheme"] == scheme
    }
    if n_batch in by_n:
        row = by_n[n_batch]
        total = int(row["g_verify"]) + int(row["g_settle"])
        calldata_total = int(row["calldata_bytes"]) + int(row["verify_calldata_bytes"])
        return total, calldata_total, "measured"
    # Modeled extrapolation from the measured N=10, 50, 100 rows: Merkle depth
    # is ceil(log2(N)); the per-level marginal is the measured slope between
    # depth 4 (N=10) and depth 7 (N=100).
    import math

    depth_10 = 4
    depth_100 = 7
    base = by_n[100]
    base_total = int(base["g_verify"]) + int(base["g_settle"])
    slope = (base_total - (int(by_n[10]["g_verify"]) + int(by_n[10]["g_settle"]))) / (depth_100 - depth_10)
    depth = math.ceil(math.log2(n_batch))
    total = int(round(base_total + slope * (depth - depth_100)))
    # verifyAndRecordForScheme calldata = 196 fixed bytes + 32 bytes per proof level
    calldata_total = int(base["calldata_bytes"]) + (196 + 32 * depth)
    return total, calldata_total, "modeled_extrapolation_from_measured_N10_50_100"


def build_sensitivity_rows(
    sources: dict[str, Any], measurements: dict[str, Any] | None
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build l1_l2_eip7623_sensitivity.csv rows plus the assumption metadata."""

    gas_rows = sources["gas_table"]
    measured_txs = (measurements or {}).get("transactions", {})

    # Architecture / scheme / N gas basis definitions
    specs: list[dict[str, Any]] = []
    v0_rows = [row for row in gas_rows if row["variant"] == "V0"]
    v0 = v0_rows[0]
    specs.append(
        {
            "architecture": "V0_ecdsa_settle",
            "scheme": "ecdsa-secp256k1",
            "n_batch": 1,
            "gas": int(v0["g_settle"]),
            "calldata": int(v0["calldata_bytes"]),
            "gas_basis_status": "measured",
            "tokens_basis": "assumed_uniform_1_per_256",
        }
    )
    for scheme in PQC_SCHEMES:
        evidence = measured_txs.get(scheme)
        if evidence and evidence.get("status") == "success":
            specs.append(
                {
                    "architecture": "V1_direct_verify_tx",
                    "scheme": scheme,
                    "n_batch": 1,
                    "gas": int(evidence["gas_used"]),
                    "calldata": int(evidence["tx_input_bytes"]),
                    "gas_basis_status": "measured",
                    "tokens_basis": "measured_tx_input",
                    "tokens": int(evidence["tokens_in_calldata"]),
                }
            )
        else:
            size_row = sources["size_table"][scheme]
            execution = int(sources["pqc_gas_real"][scheme]["gas_used"])
            calldata = int(size_row["calldata_bytes"])
            zero = expected_zero_bytes(calldata)
            specs.append(
                {
                    "architecture": "V1_direct_verify_tx",
                    "scheme": scheme,
                    "n_batch": 1,
                    "gas": eip7623_tx_gas(execution, zero, calldata - zero)["total_tx_gas"],
                    "calldata": calldata,
                    "gas_basis_status": "modeled_no_foundry",
                    "tokens_basis": "assumed_uniform_1_per_256",
                }
            )
    for scheme in PQC_SCHEMES:
        v2 = next(
            row for row in gas_rows if row["variant"] == "V2" and row["scheme"] == scheme
        )
        specs.append(
            {
                "architecture": "V2_leaf_commitment",
                "scheme": scheme,
                "n_batch": 1,
                "gas": int(v2["g_settle"]),
                "calldata": int(v2["calldata_bytes"]),
                "gas_basis_status": "measured",
                "tokens_basis": "assumed_uniform_1_per_256",
            }
        )
    for scheme in PQC_SCHEMES:
        for n_batch in V3_BATCH_SIZES:
            gas, calldata, status = _v3_batch_gas_and_calldata(gas_rows, scheme, n_batch)
            specs.append(
                {
                    "architecture": "V3_commitment_batch",
                    "scheme": scheme,
                    "n_batch": n_batch,
                    "gas": gas,
                    "calldata": calldata,
                    "gas_basis_status": status,
                    "tokens_basis": "assumed_uniform_1_per_256",
                }
            )

    rows: list[dict[str, Any]] = []
    for spec in specs:
        calldata_total = int(spec["calldata"])
        if spec["tokens_basis"] == "measured_tx_input":
            tokens_total = int(spec["tokens"])
        else:
            zero = expected_zero_bytes(calldata_total)
            tokens_total = zero + 4 * (calldata_total - zero)
        floor_total = TOTAL_COST_FLOOR_PER_TOKEN * tokens_total
        batch_gas = int(spec["gas"])
        n_batch = int(spec["n_batch"])
        effective = batch_gas / n_batch
        # ---- Ethereum L1 scenarios ----
        for scenario, l1_gas_price in L1_GAS_PRICE_SCENARIOS_GWEI:
            execution_cost = batch_gas * l1_gas_price * 1e-9 * ETH_PRICE_USD_ASSUMED
            for payment_value in PAYMENT_VALUES_USD:
                fee_per_payment = execution_cost / n_batch
                svr = fee_per_payment / payment_value
                rows.append(
                    {
                        "architecture": spec["architecture"],
                        "scheme": spec["scheme"],
                        "n_batch": n_batch,
                        "environment": "ethereum_l1",
                        "scenario": scenario,
                        "gas_basis_status": spec["gas_basis_status"],
                        "batch_total_gas": batch_gas,
                        "calldata_bytes_total": calldata_total,
                        "tokens_basis": spec["tokens_basis"],
                        "tokens_total": tokens_total,
                        "eip7623_floor_gas_total": floor_total,
                        "effective_gas_per_payment": format_number(effective, 4),
                        "l2_gas_price_gwei_assumed": "",
                        "l1_gas_price_gwei": format_number(l1_gas_price, 6),
                        "l1_data_fee_scalar_assumed": "",
                        "eth_price_usd_assumed": format_number(ETH_PRICE_USD_ASSUMED, 2),
                        "execution_cost_usd": format_number(execution_cost, 10),
                        "l1_data_cost_usd": "0",
                        "total_cost_usd": format_number(execution_cost, 10),
                        "fee_per_payment_usd": format_number(fee_per_payment, 10),
                        "payment_value_usd": f"{payment_value:.2f}",
                        "svr": format_number(svr, 8),
                        "meets_target_phi_0_01": _bool(svr <= 0.01),
                        "meets_target_phi_0_001": _bool(svr <= 0.001),
                        "assumption_note": (
                            "L1: batch_total_gas is measured or modeled EVM gas (EIP-7623 floor included); "
                            "L1 gas price is a scenario assumption matching economics.csv; ETH price assumed."
                        ),
                    }
                )
        # ---- modelded L2 scenarios ----
        for environment, scenario, l2_gas_price in L2_ASSUMED_SCENARIOS:
            l2_exec_cost = batch_gas * l2_gas_price * 1e-9 * ETH_PRICE_USD_ASSUMED
            l1_data_cost = (
                STANDARD_TOKEN_COST
                * tokens_total
                * L1_GAS_PRICE_FOR_L2_USD_ASSUMED_GWEI
                * L1_DATA_FEE_SCALAR_ASSUMED
                * 1e-9
                * ETH_PRICE_USD_ASSUMED
            )
            total_cost = l2_exec_cost + l1_data_cost
            for payment_value in PAYMENT_VALUES_USD:
                fee_per_payment = total_cost / n_batch
                svr = fee_per_payment / payment_value
                rows.append(
                    {
                        "architecture": spec["architecture"],
                        "scheme": spec["scheme"],
                        "n_batch": n_batch,
                        "environment": environment,
                        "scenario": scenario,
                        "gas_basis_status": spec["gas_basis_status"],
                        "batch_total_gas": batch_gas,
                        "calldata_bytes_total": calldata_total,
                        "tokens_basis": spec["tokens_basis"],
                        "tokens_total": tokens_total,
                        "eip7623_floor_gas_total": floor_total,
                        "effective_gas_per_payment": format_number(effective, 4),
                        "l2_gas_price_gwei_assumed": format_number(l2_gas_price, 6),
                        "l1_gas_price_gwei": format_number(L1_GAS_PRICE_FOR_L2_USD_ASSUMED_GWEI, 6),
                        "l1_data_fee_scalar_assumed": format_number(L1_DATA_FEE_SCALAR_ASSUMED, 2),
                        "eth_price_usd_assumed": format_number(ETH_PRICE_USD_ASSUMED, 2),
                        "execution_cost_usd": format_number(l2_exec_cost, 10),
                        "l1_data_cost_usd": format_number(l1_data_cost, 10),
                        "total_cost_usd": format_number(total_cost, 10),
                        "fee_per_payment_usd": format_number(fee_per_payment, 10),
                        "payment_value_usd": f"{payment_value:.2f}",
                        "svr": format_number(svr, 8),
                        "meets_target_phi_0_01": _bool(svr <= 0.01),
                        "meets_target_phi_0_001": _bool(svr <= 0.001),
                        "assumption_note": (
                            "L2 (modeled, not measured): l2_exec = batch_total_gas * assumed L2 gas price; "
                            "l1_data = 4*tokens * assumed L1 gas price * assumed scalar; simplified linear DA model, "
                            "no blob/compression modelling."
                        ),
                    }
                )

    assumptions_meta = {
        "eth_price_usd_assumed": ETH_PRICE_USD_ASSUMED,
        "l1_gas_price_scenarios_gwei": {label: price for label, price in L1_GAS_PRICE_SCENARIOS_GWEI},
        "l1_gas_price_for_l2_gwei_assumed": L1_GAS_PRICE_FOR_L2_USD_ASSUMED_GWEI,
        "l1_data_fee_scalar_assumed": L1_DATA_FEE_SCALAR_ASSUMED,
        "l2_assumed_scenarios": [
            {"environment": env, "scenario": label, "l2_gas_price_gwei_assumed": price}
            for env, label, price in L2_ASSUMED_SCENARIOS
        ],
        "payment_values_usd": list(PAYMENT_VALUES_USD),
        "l1_cost_formula": "batch_total_gas * l1_gas_price_gwei * 1e-9 * eth_price_usd",
        "l2_cost_formula": (
            "batch_total_gas * l2_gas_price_gwei * 1e-9 * eth_price_usd "
            "+ 4 * tokens_total * l1_gas_price_gwei * scalar * 1e-9 * eth_price_usd"
        ),
        "zero_byte_assumption": "expected zeros = round(calldata_bytes / 256) unless measured_tx_input",
        "v3_batch_convention": (
            "V3 batch_total_gas follows simulator/cost_model.py effective_gas: "
            "(g_verify + g_settle) for the batch, divided by N per payment; one batch-root commit plus "
            "one inclusion verification are shared across N payments (modeling convention)."
        ),
        "labels": {
            "assumed": [
                "all gas prices",
                "ETH price",
                "L1 data fee scalar",
                "zero-byte counts for modeled rows",
                "L2 execution/data-fee model structure",
            ],
            "measured_or_modeled_gas": [
                "V0 settle gas (gas_table.csv)",
                "V1 direct verify tx gas (this script, Anvil receipt)",
                "V2 leaf commitment gas (gas_table.csv)",
                "V3 N=10/50/100 batch gas (gas_table.csv)",
                "V3 N=500/1000 (linear Merkle-depth extrapolation)",
            ],
        },
    }
    return rows, assumptions_meta


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def run(repo_root: Path, out_dir: Path, skip_foundry: bool = False) -> dict[str, Any]:
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    foundry = find_foundry()
    foundry_available = bool(foundry["available"]) and not skip_foundry
    measurements: dict[str, Any] | None = None
    measurement_error: str | None = None
    if foundry_available:
        try:
            measurements = measure_with_foundry(foundry, repo_root)
        except Exception as exc:  # pragma: no cover - environment dependent
            measurement_error = f"{type(exc).__name__}: {exc}"[:800]
            measurements = None
            foundry_available = False

    sources = load_source_artifacts(repo_root)
    decompose_rows = build_decomposition_rows(sources, measurements)
    sensitivity_rows, sensitivity_assumptions = build_sensitivity_rows(sources, measurements)
    http_rows = _load_csv(repo_root / "paper" / "artifacts" / "http402.csv")
    wire_reference = {}
    for scheme in SCHEME_ORDER:
        if scheme not in sources["size_table"]:
            continue
        size_row = sources["size_table"][scheme]
        http_row = next((row for row in http_rows if row["scheme"] == scheme and row["transport"] == "header"), None)
        wire_reference[scheme] = {
            "size_table_calldata_bytes": int(size_row["calldata_bytes"]),
            "size_table_header_bytes": int(size_row["header_bytes"]),
            "http402_header_bytes": int(http_row["header_bytes"]) if http_row else None,
            "note": "HTTP header bytes (transport layer) are not transaction calldata and are not added to tx gas.",
        }

    out_dir.mkdir(parents=True, exist_ok=True)
    decompose_csv = out_dir / "pqc_gas_tx_decompose.csv"
    decompose_json = out_dir / "pqc_gas_tx_decompose.json"
    sensitivity_csv = out_dir / "l1_l2_eip7623_sensitivity.csv"
    _write_csv(decompose_csv, DECOMPOSE_FIELDS, decompose_rows)
    _write_csv(sensitivity_csv, SENSITIVITY_FIELDS, sensitivity_rows)

    source_artifacts = [
        "paper/artifacts/size_table.csv",
        "paper/artifacts/pqc_gas_real.csv",
        "paper/artifacts/pqc_gas_robustness.json",
        "paper/artifacts/gas_table.csv",
        "paper/artifacts/http402.csv",
    ]
    metadata: dict[str, Any] = {
        "generated_by": "benchmarks/pqc_gas_tx_decompose.py",
        "git_commit": commit,
        "dirty_before": dirty_before,
        "started_at": started_at,
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "foundry_available": foundry_available,
            "foundry_discovery": {
                "available": foundry["available"],
                "bin_dir": foundry["bin_dir"],
                "forge_version": foundry["forge_version"],
                "anvil_version": foundry["anvil_version"],
            },
            "measurement_node": (measurements or {}).get("node", {}),
            "solc_version": "0.8.24",
            "optimizer": True,
            "optimizer_runs": 200,
        },
        "method": {
            "eip7623_formula": (
                "tx.gasUsed = 21000 + max(STANDARD_TOKEN_COST*tokens + execution_gas, "
                "TOTAL_COST_FLOOR_PER_TOKEN*tokens); tokens = zero_bytes + 4*nonzero_bytes"
            ),
            "measured_rows": (
                "With Foundry available, transactions are signed with eth_account and submitted to a local "
                "anvil --hardfork prague node (block gas limit 100,000,000). Receipt gasUsed is decomposed "
                "with execution_gas = gasUsed - 21000 - 4*tokens, and the EIP-7623 formula is re-applied as "
                "a consistency check (formula_matches_receipt)."
            ),
            "modeled_rows": (
                "Without Foundry (or for the wire-calldata comparison), calldata bytes come from committed "
                "size_table.csv, zero-byte count is the uniform-distribution expectation (1/256), and the "
                "execution gas is the committed KAT verifier delta from pqc_gas_real.csv."
            ),
            "block_limit_probes": (
                "Fresh Anvil nodes with block gas limits 30,000,000 and 36,000,000 attempt the same ML-DSA-65 "
                "verification transaction and record whether the node rejects it, it runs out of gas, or it "
                "succeeds. A third probe enables the EIP-7825 transaction gas limit check (--enable-tx-gas-limit, "
                "Osaka hardfork) with a 16,777,216 cap."
            ),
            "sensitivity": (
                "L1 scenarios convert batch_total_gas to USD with scenario gas prices; L2 scenarios are "
                "explicit linear models combining an assumed L2 execution gas price with an assumed L1 data "
                "fee (4*tokens * L1 gas price * scalar). No L2 value is measured from a live chain."
            ),
        },
        "foundry_available": foundry_available,
        "measurement_error": measurement_error,
        "constants": {
            "intrinsic_gas": INTRINSIC_GAS,
            "standard_token_cost": STANDARD_TOKEN_COST,
            "total_cost_floor_per_token": TOTAL_COST_FLOOR_PER_TOKEN,
            "eip7825_tx_gas_cap": EIP7825_TX_GAS_CAP,
            "block_gas_limit_30m": BLOCK_GAS_LIMIT_30M,
            "block_gas_limit_36m": BLOCK_GAS_LIMIT_36M,
        },
        "source_artifacts": [
            {"path": path, "sha256": sha256_file(repo_root / path)} for path in source_artifacts
        ],
        "assumptions": [
            "KAT verifier gas in pqc_gas_real.csv is a gasleft() delta inside an inlined verifier call; it excludes transaction base cost and calldata.",
            "Modeled rows assume a uniform calldata byte distribution for the zero-byte count (1/256); measured rows use the actual zero/nonzero counts of the submitted transaction input.",
            "The hybrid execution gas is modeled as ecrecover (26,993 gas, V0 verify) plus VeriPQ ML-DSA-65 (31,050,059 gas); no hybrid Solidity verifier exists in this repository.",
            "The measured ML-DSA-44 path uses the ZKNOX 4-argument verify(pk, m, signature, ctx) overload whose public key is an SSTORE2 pointer registered by a separate one-time setKey transaction (recorded as its own row).",
            "The measured Falcon-512 path calls the 4-argument verify(h, salt, s2, ntth) overload (the same overload as the KAT measurement); the ERC-7913-style 3-argument entry point requires a 32-byte digest while the committed KAT message is 33 bytes, so it was not the measured path.",
            "The measured ML-DSA-65 transaction carries the committed KAT vector 0 message (2,793 bytes) and context (183 bytes); its calldata is therefore larger than a payment-shaped 32-byte-message envelope (see size_table.csv, 5,604 calldata bytes).",
            "Local Anvil execution is not a public-chain measurement; public-chain inclusion, L1/L2 fee markets, blob DA, and L2 block gas limits are not measured.",
            "EIP-7623 floor constants: STANDARD_TOKEN_COST=4, TOTAL_COST_FLOOR_PER_TOKEN=10; refunds are not modelled (none of the measured verifier calls produce state refunds).",
            "L1 gas prices (0.001/0.01/0.1 gwei), ETH price ($3,000), L2 execution gas prices and L1 data fee scalars (1.0) are stated scenario assumptions, not observed market values.",
        ],
        "sensitivity_assumptions": sensitivity_assumptions,
        "wire_reference": wire_reference,
        "measured_transactions": (measurements or {}).get("transactions", {}),
        "auxiliary_measured": (measurements or {}).get("auxiliary", {}),
        "block_limit_probes": (measurements or {}).get("probes", {}),
    }
    decompose_json.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-pqc-gas-tx-decompose",
            "backend": "foundry-anvil-e2e-tx" if foundry_available else "modeled-eip7623",
            "params": {
                "foundry_available": foundry_available,
                "skip_foundry": skip_foundry,
                "measurement_error": measurement_error,
            },
            "artifacts": [
                str(decompose_csv.relative_to(repo_root)),
                str(decompose_json.relative_to(repo_root)),
                str(sensitivity_csv.relative_to(repo_root)),
            ],
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )
    return {
        "decompose_rows": len(decompose_rows),
        "sensitivity_rows": len(sensitivity_rows),
        "foundry_available": foundry_available,
        "measurement_error": measurement_error,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", type=Path, default=Path("paper/artifacts"))
    parser.add_argument(
        "--skip-foundry",
        action="store_true",
        help="do not start Anvil or submit transactions; emit the modeled EIP-7623 rows only",
    )
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = args.out_dir if args.out_dir.is_absolute() else repo_root / args.out_dir
    summary = run(repo_root, out_dir.resolve(), skip_foundry=args.skip_foundry)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Unit tests for P1 byte accounting and modeled cost helpers."""

from __future__ import annotations

from benchmarks.multi_proxy_matrix import find_failure
from benchmarks.pqc_extended_schemes import eip7623_model, modeled_calldata
from benchmarks.x402_v2_wire_compare import base64url_nopad, header_line_bytes


def test_base64url_is_unpadded_and_header_line_includes_crlf() -> None:
    encoded = base64url_nopad(b"\xfb\xef")
    assert encoded == b"--8"
    assert header_line_bytes("PAYMENT-SIGNATURE", encoded) == len(
        b"PAYMENT-SIGNATURE: --8\r\n"
    )


def test_p1_eip7623_model_is_explicitly_calldata_only() -> None:
    calldata = modeled_calldata(b"\x01" * 33, b"\x02" * 32)
    result = eip7623_model(calldata)
    assert result["calldata_bytes"] > 0
    assert result["tokens"] == result["zero_bytes"] + (4 * result["nonzero_bytes"])
    assert result["total_gas_execution_zero"] >= 21_000
    assert result["floor_binds_execution_zero"] is True


def test_binary_search_helper_finds_minimum_failure() -> None:
    def probe(payload_bytes: int) -> dict[str, object]:
        return {
            "status": 431 if payload_bytes >= 100 else 200,
            "header_line_bytes": payload_bytes + 10,
            "header_block_bytes": payload_bytes + 30,
            "response_line": "HTTP/1.1 431 Request Header Fields Too Large",
            "response_sha256": "fixture",
            "error": "",
        }

    last_success, first_failure = find_failure(probe, 256)
    assert last_success is not None
    assert first_failure is not None
    assert first_failure["status"] == 431
    assert first_failure["header_block_bytes"] == 130

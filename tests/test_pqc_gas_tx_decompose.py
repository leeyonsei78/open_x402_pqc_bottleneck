"""Unit tests for the EIP-7623 transaction decomposition helpers."""

from __future__ import annotations

from benchmarks.pqc_gas_tx_decompose import byte_stats, eip7623_tx_gas, expected_zero_bytes


def test_byte_stats_counts_zero_and_nonzero_bytes() -> None:
    assert byte_stats(b"\x00\x01\x02") == (1, 2, 9)
    assert byte_stats(b"") == (0, 0, 0)


def test_eip7623_floor_binds_for_calldata_heavy_transaction() -> None:
    # Matches the local anvil --hardfork prague check: 5,000 nonzero calldata
    # bytes to a no-op give tokens = 20,000, legacy = 80,000, floor = 200,000
    # and a receipt gasUsed of 221,000.
    result = eip7623_tx_gas(execution_gas=0, zero_bytes=0, nonzero_bytes=5_000)
    assert result == {
        "tokens": 20_000,
        "legacy_calldata_gas": 80_000,
        "eip7623_floor_gas": 200_000,
        "total_tx_gas": 221_000,
        "floor_binds": True,
    }


def test_eip7623_floor_does_not_bind_when_execution_dominates() -> None:
    result = eip7623_tx_gas(execution_gas=3_000_000, zero_bytes=10, nonzero_bytes=100)
    assert result["tokens"] == 410
    assert result["legacy_calldata_gas"] == 1_640
    assert result["eip7623_floor_gas"] == 4_100
    assert result["floor_binds"] is False
    assert result["total_tx_gas"] == 21_000 + 1_640 + 3_000_000


def test_expected_zero_bytes_uniform_assumption() -> None:
    assert expected_zero_bytes(0) == 0
    assert expected_zero_bytes(256) == 1
    assert expected_zero_bytes(5_604) == 22

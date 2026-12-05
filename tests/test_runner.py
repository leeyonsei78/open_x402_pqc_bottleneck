"""Regression tests for the measured-direct-verifier economics arm."""

from __future__ import annotations

from simulator.runner import _break_even_rows, _gas_sources


def test_direct_verifier_arm_uses_measured_verifier_plus_settlement_tail() -> None:
    sources = _gas_sources(
        [
            {
                "variant": "V0",
                "scheme": "ecdsa-secp256k1",
                "n_batch": "1",
                "g_verify": "26993",
                "g_settle": "107194",
                "status": "measured",
                "verification_mode": "ecrecover",
            }
        ],
        ("ecdsa-secp256k1", "ml-dsa-44"),
        ("V0", "V1-direct"),
        [
            {
                "scheme": "ml-dsa-44",
                "gas_used": "8330558",
                "status": "measured",
            }
        ],
    )

    direct = next(source for source in sources if source["variant"] == "V1-direct")
    assert direct["g_verify"] == 8_330_558
    assert direct["g_settle"] == 8_410_759
    assert direct["effective_gas"] == 8_410_759
    assert direct["extrapolated"] is True
    assert direct["status"] == "modeled_from_measured_verifier"


def test_break_even_rows_preserve_direct_verifier_columns() -> None:
    rows = _break_even_rows(
        [
            {
                "variant": "V1-direct",
                "scheme": "ml-dsa-44",
                "n_batch": 1,
                "effective_gas": 8_410_759,
                "gas_basis_gas": 8_410_759,
                "status": "modeled_from_measured_verifier",
            }
        ],
        0.01,
        3000.0,
        (0.01,),
        ("ml-dsa-44",),
    )

    row = next(
        row
        for row in rows
        if row["value_usd"] == "0.1" and row["gas_scenario"] == "base"
    )
    assert row["direct_verifier_effective_gas"] == "8410759"
    assert row["direct_verifier_cost_usd"] == "0.25232277"
    assert row["direct_verifier_svr"] == "2.5232277"
    assert row["direct_verifier_breakeven_usd"] == "25.232277"
    assert row["direct_verifier_status"] == "modeled_from_measured_verifier"

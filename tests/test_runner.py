"""Regression tests for the measured-direct-verifier economics arm."""

from __future__ import annotations

from simulator.runner import _gas_sources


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

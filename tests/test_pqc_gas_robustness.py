"""Unit tests for ML-DSA-65 vector-level gas artifact parsing."""

from __future__ import annotations

from benchmarks.pqc_gas_robustness import parse_vector_gas, summarize_gas


def test_parse_vector_gas_and_summary() -> None:
    output = "\n".join(
        (
            'emit RealPQCGasVector(scheme: "ml-dsa-65", vectorIndex: 0, gasUsed: 10)',
            'emit RealPQCGasVector(scheme: "ml-dsa-65", vectorIndex: 4, gasUsed: 20)',
            'emit RealPQCGasVector(scheme: "ml-dsa-65", vectorIndex: 6, gasUsed: 30)',
        )
    )

    measurements = parse_vector_gas(output)

    assert measurements == {0: 10, 4: 20, 6: 30}
    assert summarize_gas(measurements) == {
        "count": 3,
        "min": 10,
        "max": 30,
        "mean": 20,
        "stddev_population": 8.16496580927726,
        "p50": 20,
    }

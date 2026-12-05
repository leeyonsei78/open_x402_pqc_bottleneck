"""Unit tests for the M3 economics equations."""

from __future__ import annotations

import pytest

from simulator.cost_model import (
    breakeven_value_usd,
    fee_to_value,
    onchain_cost_usd,
    required_batch_size,
)


def test_cost_and_fee_ratio_are_deterministic() -> None:
    cost = onchain_cost_usd(100_000, 0.01, 3_000)

    assert cost == pytest.approx(0.003)
    assert fee_to_value(cost, 0.10) == pytest.approx(0.03)
    assert breakeven_value_usd(cost, 0.01) == pytest.approx(0.30)


def test_required_batch_size_rounds_up() -> None:
    assert required_batch_size(100_000, 0.10, 0.01, 0.01, 3_000) == 3


def test_invalid_cost_parameters_are_rejected() -> None:
    with pytest.raises(ValueError):
        fee_to_value(1.0, 0.0)
    with pytest.raises(ValueError):
        breakeven_value_usd(1.0, 0.0)

"""Deterministic M3 fee-to-value and break-even calculations."""

from __future__ import annotations

import math


def onchain_cost_usd(gas: float, p_gas_gwei: float, p_eth_usd: float) -> float:
    """Convert gas usage to USD using run-time parameters."""

    if gas < 0 or p_gas_gwei < 0 or p_eth_usd < 0:
        raise ValueError("gas, gas price, and ETH price must be non-negative")
    return gas * p_gas_gwei * 1e-9 * p_eth_usd


def fee_to_value(cost_usd: float, value_usd: float) -> float:
    """Return the settlement fee divided by payment value."""

    if cost_usd < 0 or value_usd <= 0:
        raise ValueError("cost must be non-negative and value must be positive")
    return cost_usd / value_usd


def breakeven_value_usd(cost_usd: float, phi: float) -> float:
    """Return the minimum value whose fee ratio is at most ``phi``."""

    if cost_usd < 0 or phi <= 0:
        raise ValueError("cost must be non-negative and phi must be positive")
    return cost_usd / phi


def required_batch_size(
    single_batch_gas: float,
    value_usd: float,
    phi: float,
    p_gas_gwei: float,
    p_eth_usd: float,
) -> int:
    """Return the first integer batch size meeting the fee ratio target."""

    single_cost = onchain_cost_usd(single_batch_gas, p_gas_gwei, p_eth_usd)
    ratio = single_cost / (value_usd * phi)
    return max(1, math.ceil(ratio - 1e-12))


def measured_gas_for_cost(
    variant: str,
    g_verify: float,
    g_settle: float,
) -> float:
    """Select the gas represented by one settlement operation."""

    if variant == "V3":
        return g_verify + g_settle
    return g_settle


def effective_gas(
    variant: str,
    g_verify: float,
    g_settle: float,
    n_batch: int,
) -> float:
    """Return gas charged to one payment in a measured architecture row."""

    if n_batch <= 0:
        raise ValueError("batch size must be positive")
    batch_gas = measured_gas_for_cost(variant, g_verify, g_settle)
    return batch_gas / n_batch if variant == "V3" else batch_gas

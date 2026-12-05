"""Generate M3 economics, break-even, latency, and figure artifacts.

The runner consumes committed M1/M2 artifacts.  It does not rerun a
cryptographic benchmark, so the economic table is deterministic for a given
gas-price/ETH-price input and a given artifact revision.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from benchmarks.common import (
    append_manifest,
    git_state,
    utc_now,
    write_csv,
)
from simulator.cost_model import (
    breakeven_value_usd,
    effective_gas,
    fee_to_value,
    onchain_cost_usd,
)
from simulator.signing import SCHEMES

VALUES_USD: tuple[float, ...] = (0.01, 0.10, 1.0, 10.0)
BATCHES: tuple[int, ...] = (1, 10, 50, 100)
PHI_SENSITIVITY: tuple[float, ...] = (0.001, 0.01, 0.05)
VARIANTS: tuple[str, ...] = ("V0", "V1", "V1-direct", "V2", "V3")
V4_GAS_ASSUMPTIONS: tuple[int, ...] = (3_000, 10_000, 100_000, 1_000_000)
GAS_SCENARIO_ORDER: tuple[str, ...] = ("low", "base", "high")
VARIANT_ORDER = {variant: index for index, variant in enumerate(VARIANTS)}
SCHEME_ORDER = {scheme: index for index, scheme in enumerate(SCHEMES)}

ECONOMICS_FIELDS: tuple[str, ...] = (
    "gas_scenario",
    "variant",
    "scheme",
    "n_batch",
    "value_usd",
    "gas_basis_gas",
    "effective_gas",
    "p_gas_gwei",
    "p_eth_usd",
    "cost_usd",
    "svr",
    "svr_percent",
    "phi",
    "breakeven_usd",
    "breakeven_usd_phi_0_001",
    "breakeven_usd_phi_0_01",
    "breakeven_usd_phi_0_05",
    "extrapolated",
    "verification_mode",
    "status",
)

BREAK_EVEN_FIELDS: tuple[str, ...] = (
    "gas_scenario",
    "scheme",
    "value_usd",
    "phi",
    "p_gas_gwei",
    "p_eth_usd",
    "break_even_n",
    "break_even_variant",
    "break_even_svr",
    "direct_verifier_effective_gas",
    "direct_verifier_cost_usd",
    "direct_verifier_svr",
    "direct_verifier_breakeven_usd",
    "direct_verifier_status",
    "v3_break_even_n_measured",
    "v3_extrapolated_n_from_n100",
    "extrapolation_basis",
    "status",
)

LATENCY_FIELDS: tuple[str, ...] = (
    "source",
    "backend",
    "scheme",
    "metric",
    "transport",
    "n",
    "mean_us",
    "sd_us",
    "p50_us",
    "p95_us",
    "status",
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _float(row: Mapping[str, str], key: str) -> float:
    value = row.get(key, "")
    if value in {"", None}:  # type: ignore[comparison-overlap]
        return 0.0
    return float(value)


def _int(row: Mapping[str, str], key: str) -> int:
    return int(float(row[key]))


def _format(value: float) -> str:
    """Format numeric artifact values without platform-dependent noise."""

    return f"{value:.12g}"


def _selected(
    values: Iterable[str] | None, all_values: Sequence[str]
) -> tuple[str, ...]:
    requested = tuple(values or ("all",))
    if "all" in requested:
        return tuple(all_values)
    return tuple(value for value in all_values if value in requested)


def _gas_sources(
    gas_rows: Sequence[Mapping[str, str]],
    schemes: Sequence[str],
    variants: Sequence[str],
    real_pqc_rows: Sequence[Mapping[str, str]] = (),
) -> list[dict[str, Any]]:
    """Create measured architecture choices plus explicit extrapolations.

    V0 has only an N=1 measurement.  The N>1 ECDSA rows are retained as
    amortization scenarios and marked ``extrapolated``; no unmeasured ECDSA
    batch transaction is presented as an Anvil measurement.
    """

    measured = [
        row
        for row in gas_rows
        if row.get("status") == "measured"
        and (
            row.get("variant") in variants
            or (row.get("variant") == "V0" and "V1-direct" in variants)
        )
        and row.get("scheme") in schemes
    ]
    sources: list[dict[str, Any]] = []
    v0 = next(
        (
            row
            for row in measured
            if row.get("variant") == "V0" and row.get("scheme") == "ecdsa-secp256k1"
        ),
        None,
    )
    if v0 is not None and "V0" in variants:
        for n_batch in BATCHES:
            sources.append(
                {
                    "variant": "V0",
                    "scheme": "ecdsa-secp256k1",
                    "n_batch": n_batch,
                    "g_verify": _float(v0, "g_verify"),
                    "g_settle": _float(v0, "g_settle"),
                    "gas_basis_gas": _float(v0, "g_settle") / n_batch,
                    "effective_gas": _float(v0, "g_settle") / n_batch,
                    "extrapolated": n_batch != 1,
                    "verification_mode": v0.get("verification_mode", "ecrecover"),
                    "status": "measured" if n_batch == 1 else "extrapolated",
                }
            )

    for row in measured:
        variant = str(row["variant"])
        scheme = str(row["scheme"])
        if variant not in variants or scheme not in schemes:
            continue
        if variant == "V0":
            # V0 is expanded above to make the N=10/50/100 amortization
            # scenarios explicit; do not add the measured N=1 row twice.
            continue
        n_batch = _int(row, "n_batch")
        if variant == "V1" and n_batch != 1:
            continue
        if variant == "V2" and n_batch != 1:
            continue
        if variant == "V3" and n_batch not in BATCHES:
            continue
        sources.append(
            {
                "variant": variant,
                "scheme": scheme,
                "n_batch": n_batch,
                "g_verify": _float(row, "g_verify"),
                "g_settle": _float(row, "g_settle"),
                "gas_basis_gas": effective_gas(
                    variant,
                    _float(row, "g_verify"),
                    _float(row, "g_settle"),
                    n_batch,
                )
                * (n_batch if variant == "V3" else 1),
                "effective_gas": effective_gas(
                    variant,
                    _float(row, "g_verify"),
                    _float(row, "g_settle"),
                    n_batch,
                ),
                "extrapolated": False,
                "verification_mode": row.get("verification_mode", ""),
                "status": "measured",
            }
        )
    if "V1-direct" in variants and v0 is not None:
        non_verifier_settlement = _float(v0, "g_settle") - _float(v0, "g_verify")
        for row in real_pqc_rows:
            scheme = row.get("scheme", "")
            if row.get("status") != "measured" or scheme not in schemes:
                continue
            verifier_gas = _float(row, "gas_used")
            settlement_gas = verifier_gas + non_verifier_settlement
            sources.append(
                {
                    "variant": "V1-direct",
                    "scheme": scheme,
                    "n_batch": 1,
                    "g_verify": verifier_gas,
                    "g_settle": settlement_gas,
                    "gas_basis_gas": settlement_gas,
                    "effective_gas": settlement_gas,
                    "extrapolated": True,
                    "verification_mode": "direct_kat_plus_v0_settlement",
                    "status": "modeled_from_measured_verifier",
                }
            )
    sources.sort(
        key=lambda row: (
            SCHEME_ORDER[str(row["scheme"])],
            int(row["n_batch"]),
            VARIANT_ORDER[str(row["variant"])],
        )
    )
    return sources


def _gas_prices(p_gas_gwei: float) -> dict[str, float]:
    return {
        "low": p_gas_gwei / 10,
        "base": p_gas_gwei,
        "high": p_gas_gwei * 10,
    }


def _economics_rows(
    sources: Sequence[Mapping[str, Any]],
    p_gas_gwei: float,
    p_eth_usd: float,
    phi: float,
    schemes: Sequence[str],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for gas_scenario in GAS_SCENARIO_ORDER:
        scenario_gas = _gas_prices(p_gas_gwei)[gas_scenario]
        for source in sources:
            if str(source["scheme"]) not in schemes:
                continue
            for value_usd in VALUES_USD:
                cost_usd = onchain_cost_usd(
                    float(source["effective_gas"]),
                    scenario_gas,
                    p_eth_usd,
                )
                rows.append(
                    {
                        "gas_scenario": gas_scenario,
                        "variant": source["variant"],
                        "scheme": source["scheme"],
                        "n_batch": source["n_batch"],
                        "value_usd": _format(value_usd),
                        "gas_basis_gas": _format(float(source["gas_basis_gas"])),
                        "effective_gas": _format(float(source["effective_gas"])),
                        "p_gas_gwei": _format(scenario_gas),
                        "p_eth_usd": _format(p_eth_usd),
                        "cost_usd": _format(cost_usd),
                        "svr": _format(fee_to_value(cost_usd, value_usd)),
                        "svr_percent": _format(fee_to_value(cost_usd, value_usd) * 100),
                        "phi": _format(phi),
                        "breakeven_usd": _format(breakeven_value_usd(cost_usd, phi)),
                        "breakeven_usd_phi_0_001": _format(
                            breakeven_value_usd(cost_usd, 0.001)
                        ),
                        "breakeven_usd_phi_0_01": _format(
                            breakeven_value_usd(cost_usd, 0.01)
                        ),
                        "breakeven_usd_phi_0_05": _format(
                            breakeven_value_usd(cost_usd, 0.05)
                        ),
                        "extrapolated": str(bool(source["extrapolated"])).lower(),
                        "verification_mode": source["verification_mode"],
                        "status": source["status"],
                    }
                )
    rows.sort(
        key=lambda row: (
            GAS_SCENARIO_ORDER.index(str(row["gas_scenario"])),
            SCHEME_ORDER[str(row["scheme"])],
            VARIANT_ORDER[str(row["variant"])],
            int(row["n_batch"]),
            float(str(row["value_usd"])),
        )
    )
    return rows


def _break_even_rows(
    sources: Sequence[Mapping[str, Any]],
    p_gas_gwei: float,
    p_eth_usd: float,
    phis: Sequence[float],
    schemes: Sequence[str],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    prices = _gas_prices(p_gas_gwei)
    for gas_scenario in GAS_SCENARIO_ORDER:
        scenario_gas = prices[gas_scenario]
        for scheme in schemes:
            scheme_sources = [
                source for source in sources if str(source["scheme"]) == scheme
            ]
            for value_usd in VALUES_USD:
                for phi in phis:
                    candidates: list[tuple[Mapping[str, Any], float]] = []
                    for source in scheme_sources:
                        cost_usd = onchain_cost_usd(
                            float(source["effective_gas"]),
                            scenario_gas,
                            p_eth_usd,
                        )
                        candidates.append(
                            (
                                source,
                                fee_to_value(cost_usd, value_usd),
                            )
                        )
                    candidates.sort(
                        key=lambda item: (
                            int(item[0]["n_batch"]),
                            item[1],
                            VARIANT_ORDER[str(item[0]["variant"])],
                        )
                    )
                    met = next(
                        (item for item in candidates if item[1] <= phi),
                        None,
                    )
                    v3_candidates = [
                        item for item in candidates if item[0]["variant"] == "V3"
                    ]
                    v3_measured = next(
                        (item for item in v3_candidates if item[1] <= phi),
                        None,
                    )
                    v3_n100 = next(
                        (
                            item[0]
                            for item in v3_candidates
                            if int(item[0]["n_batch"]) == 100
                        ),
                        None,
                    )
                    direct_source = next(
                        (
                            source
                            for source in scheme_sources
                            if source["variant"] == "V1-direct"
                        ),
                        None,
                    )
                    if direct_source is None:
                        direct_cost_usd = 0.0
                        direct_svr = 0.0
                        direct_breakeven_usd = 0.0
                    else:
                        direct_cost_usd = onchain_cost_usd(
                            float(direct_source["effective_gas"]),
                            scenario_gas,
                            p_eth_usd,
                        )
                        direct_svr = fee_to_value(direct_cost_usd, value_usd)
                        direct_breakeven_usd = breakeven_value_usd(direct_cost_usd, phi)
                    if v3_n100 is None:
                        extrapolated_n = ""
                    else:
                        gas_limit = (
                            value_usd * phi / (scenario_gas * 1e-9 * p_eth_usd)
                            if scenario_gas > 0 and p_eth_usd > 0
                            else math.inf
                        )
                        extrapolated_n = (
                            1
                            if math.isinf(gas_limit)
                            else max(
                                1,
                                math.ceil(float(v3_n100["gas_basis_gas"]) / gas_limit),
                            )
                        )
                    rows.append(
                        {
                            "gas_scenario": gas_scenario,
                            "scheme": scheme,
                            "value_usd": _format(value_usd),
                            "phi": _format(phi),
                            "p_gas_gwei": _format(scenario_gas),
                            "p_eth_usd": _format(p_eth_usd),
                            "break_even_n": (
                                met[0]["n_batch"] if met is not None else ""
                            ),
                            "break_even_variant": (
                                met[0]["variant"] if met is not None else ""
                            ),
                            "break_even_svr": (
                                _format(met[1]) if met is not None else ""
                            ),
                            "direct_verifier_effective_gas": (
                                _format(float(direct_source["effective_gas"]))
                                if direct_source is not None
                                else ""
                            ),
                            "direct_verifier_cost_usd": (
                                _format(direct_cost_usd)
                                if direct_source is not None
                                else ""
                            ),
                            "direct_verifier_svr": (
                                _format(direct_svr) if direct_source is not None else ""
                            ),
                            "direct_verifier_breakeven_usd": (
                                _format(direct_breakeven_usd)
                                if direct_source is not None
                                else ""
                            ),
                            "direct_verifier_status": (
                                str(direct_source["status"])
                                if direct_source is not None
                                else ""
                            ),
                            "v3_break_even_n_measured": (
                                v3_measured[0]["n_batch"]
                                if v3_measured is not None
                                else ""
                            ),
                            "v3_extrapolated_n_from_n100": extrapolated_n,
                            "extrapolation_basis": (
                                "V3 N=100 measured total gas held constant; model only"
                                if v3_n100 is not None
                                else "no V3 N=100 measurement"
                            ),
                            "status": (
                                "met" if met is not None else "not_met_by_measured_n"
                            ),
                        }
                    )
    rows.sort(
        key=lambda row: (
            GAS_SCENARIO_ORDER.index(str(row["gas_scenario"])),
            SCHEME_ORDER[str(row["scheme"])],
            float(str(row["value_usd"])),
            float(str(row["phi"])),
        )
    )
    return rows


def _latency_rows(
    microbench_rows: Sequence[Mapping[str, str]],
    http_rows: Sequence[Mapping[str, str]],
    minimum_n: int,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in microbench_rows:
        if row.get("status") != "ok" or not row.get("p50_us"):
            continue
        rows.append(
            {
                "source": "M1_microbench",
                "backend": row["backend"],
                "scheme": row["scheme"],
                "metric": row["op"],
                "transport": "",
                "n": row["n"],
                "mean_us": row["mean_us"],
                "sd_us": row["sd_us"],
                "p50_us": row["p50_us"],
                "p95_us": row["p95_us"],
                "status": (
                    "measured" if int(row["n"]) >= minimum_n else "below_requested_n"
                ),
            }
        )
    for row in http_rows:
        if row.get("status") != "measured" or not row.get("p50_us"):
            continue
        rows.append(
            {
                "source": "M2_http402",
                "backend": row["backend"],
                "scheme": row["scheme"],
                "metric": "round_trip",
                "transport": row["transport"],
                "n": row["n"],
                "mean_us": row["mean_us"],
                "sd_us": row["sd_us"],
                "p50_us": row["p50_us"],
                "p95_us": row["p95_us"],
                "status": (
                    "measured" if int(row["n"]) >= minimum_n else "below_requested_n"
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            0 if row["source"] == "M1_microbench" else 1,
            SCHEME_ORDER.get(str(row["scheme"]), 99),
            str(row["metric"]),
            str(row["transport"]),
        )
    )
    return rows


def _v4_assumptions(
    p_gas_gwei: float,
    p_eth_usd: float,
    phi: float,
) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for assumed_gas in V4_GAS_ASSUMPTIONS:
        for value_usd in VALUES_USD:
            cost_usd = onchain_cost_usd(assumed_gas, p_gas_gwei, p_eth_usd)
            rows.append(
                {
                    "assumed_precompile_gas": assumed_gas,
                    "value_usd": _format(value_usd),
                    "cost_usd": _format(cost_usd),
                    "svr": _format(fee_to_value(cost_usd, value_usd)),
                    "breakeven_usd": _format(breakeven_value_usd(cost_usd, phi)),
                }
            )
    return {
        "generated_by": "simulator/runner.py",
        "status": "assumption_not_measurement",
        "verification_mode": "V4_precompile_assumption",
        "p_gas_gwei": p_gas_gwei,
        "p_eth_usd": p_eth_usd,
        "phi": phi,
        "assumption_scenarios": [
            {
                "label": f"assumed_{assumed_gas}_gas",
                "precompile_gas": assumed_gas,
                "measured": False,
            }
            for assumed_gas in V4_GAS_ASSUMPTIONS
        ],
        "rows": rows,
    }


def _hypotheses(
    size_rows: Sequence[Mapping[str, str]],
    gas_rows: Sequence[Mapping[str, str]],
    http_rows: Sequence[Mapping[str, str]],
    microbench_rows: Sequence[Mapping[str, str]],
    economics_rows: Sequence[Mapping[str, object]],
    real_pqc_rows: Sequence[Mapping[str, str]] = (),
) -> dict[str, object]:
    size_by_scheme = {row["scheme"]: row for row in size_rows}
    mldsa65 = size_by_scheme.get("ml-dsa-65", {})
    header_65 = _float(mldsa65, "header_bytes")
    header_limit = _float(mldsa65, "header_limit_bytes") or 8192
    v0 = next(
        row
        for row in gas_rows
        if row.get("variant") == "V0" and row.get("scheme") == "ecdsa-secp256k1"
    )
    v1_65 = next(
        row
        for row in gas_rows
        if row.get("variant") == "V1" and row.get("scheme") == "ml-dsa-65"
    )
    v3_65_100 = next(
        row
        for row in gas_rows
        if row.get("variant") == "V3"
        and row.get("scheme") == "ml-dsa-65"
        and row.get("n_batch") == "100"
    )
    direct_ratio = _float(v1_65, "g_verify") / _float(v0, "g_verify")
    batch_ratio = (
        (_float(v3_65_100, "g_verify") + _float(v3_65_100, "g_settle")) / 100
    ) / _float(v1_65, "g_verify")
    h3_row = next(
        row
        for row in economics_rows
        if row["gas_scenario"] == "base"
        and row["scheme"] == "ml-dsa-65"
        and row["variant"] == "V3"
        and row["n_batch"] == 100
        and row["value_usd"] == "0.1"
    )
    http_65 = next(
        row
        for row in http_rows
        if row.get("scheme") == "ml-dsa-65" and row.get("transport") == "header"
    )
    http_65_body = next(
        row
        for row in http_rows
        if row.get("scheme") == "ml-dsa-65" and row.get("transport") == "body"
    )
    falcon_size = size_by_scheme.get("falcon-512", {})
    falcon_bench = {
        row["op"]: row
        for row in microbench_rows
        if row.get("scheme") == "falcon-512" and row.get("status") == "ok"
    }
    mldsa_bench = {
        row["op"]: row
        for row in microbench_rows
        if row.get("scheme") == "ml-dsa-65" and row.get("status") == "ok"
    }
    same_backend_latency = all(
        falcon_bench.get(op, {}).get("backend")
        == mldsa_bench.get(op, {}).get("backend")
        for op in ("sign", "verify")
    )
    real_mldsa = next(
        (
            row
            for preferred_scheme in ("ml-dsa-65", "ml-dsa-44")
            for row in real_pqc_rows
            if row.get("scheme") == preferred_scheme
            and row.get("status") == "measured"
        ),
        None,
    )
    if real_mldsa is None:
        h2_verdict = "insufficient"
        h2_observed = {
            "proxy_workload_ratio_v1_ml_dsa_65_to_v0_verify": direct_ratio,
            "v1_verification_mode": v1_65.get("verification_mode"),
        }
        h2_note = (
            "V1 is proxy_workload, not an ML-DSA verifier; this result cannot "
            "confirm or reject an actual PQC gas claim."
        )
    else:
        real_gas = _float(real_mldsa, "gas_used")
        real_ratio = real_gas / _float(v0, "g_verify")
        h2_verdict = "supported" if real_ratio >= 1_000 else "rejected"
        h2_observed = {
            "real_ml_dsa_scheme": real_mldsa.get("scheme"),
            "real_ml_dsa_gas": int(real_gas),
            "real_ml_dsa_to_v0_verify_ratio": real_ratio,
            "real_verification_mode": real_mldsa.get("verification_mode"),
            "v0_verify_gas": int(_float(v0, "g_verify")),
        }
        h2_note = (
            "The KAT verifier is a real cryptographic measurement. The stated "
            "10^3 ratio criterion is evaluated against the measured V0 verifier "
            "call, not the proxy workload."
        )
    hypotheses = [
        {
            "id": "H1",
            "verdict": "supported" if header_65 >= header_limit else "rejected",
            "observed": {
                "ml_dsa_65_header_bytes": int(header_65),
                "header_limit_bytes": int(header_limit),
            },
            "note": "Measured header exceeds the configured 8 KiB limit.",
        },
        {
            "id": "H2",
            "verdict": h2_verdict,
            "observed": h2_observed,
            "note": h2_note,
        },
        {
            "id": "H3",
            "verdict": (
                "supported"
                if batch_ratio <= 0.02 and _float(h3_row, "svr") <= 0.01
                else "rejected"
            ),
            "observed": {
                "v3_n100_to_v1_ratio": batch_ratio,
                "ml_dsa_65_v3_n100_svr_at_0_10_usd": _float(h3_row, "svr"),
            },
            "note": "Uses measured V3 N=100 gas and the supplied economic parameters.",
        },
        {
            "id": "H4",
            "verdict": (
                "supported_bytes_insufficient_latency"
                if not same_backend_latency
                else "supported"
            ),
            "observed": {
                "falcon_sig_bytes": int(_float(falcon_size, "sig_bytes")),
                "ml_dsa_65_sig_bytes": int(_float(mldsa65, "sig_bytes")),
                "same_latency_backend": same_backend_latency,
            },
            "note": (
                "Byte comparison is measured; latency comparison is not made across "
                "native Falcon and Python ML-DSA backends."
            ),
        },
        {
            "id": "H5",
            "verdict": (
                "supported"
                if int(http_65.get("header_exceed_count", "0")) > 0
                and int(http_65_body.get("success_count", "0"))
                == int(http_65_body.get("n", "0"))
                else "rejected"
            ),
            "observed": {
                "ml_dsa_65_header_exceed_count": int(
                    http_65.get("header_exceed_count", "0")
                ),
                "ml_dsa_65_body_success_count": int(
                    http_65_body.get("success_count", "0")
                ),
            },
            "note": "Header failure and successful body fallback are measured separately.",
        },
    ]
    return {
        "generated_by": "simulator/runner.py",
        "hypotheses": hypotheses,
        "source_artifacts": [
            "paper/artifacts/size_table.csv",
            "paper/artifacts/gas_table.csv",
            "paper/artifacts/http402.csv",
            "paper/artifacts/microbench.csv",
            "paper/artifacts/pqc_gas_real.csv",
        ],
    }


def _svg_text(
    x: float, y: float, text: str, size: int = 12, anchor: str = "start"
) -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial,sans-serif" '
        f'font-size="{size}" text-anchor="{anchor}" fill="#1f2937">'
        f"{html.escape(text)}</text>"
    )


def _fee_figure(economics_rows: Sequence[Mapping[str, object]]) -> str:
    width, height = 1280, 860
    panel_w, panel_h = 600, 365
    margins = (70, 48, 40, 55)
    colors = {
        "ecdsa-secp256k1": "#2563eb",
        "ml-dsa-44": "#059669",
        "ml-dsa-65": "#dc2626",
        "falcon-512": "#7c3aed",
        "hybrid": "#d97706",
    }
    base_rows = [row for row in economics_rows if row["gas_scenario"] == "base"]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        _svg_text(
            width / 2,
            28,
            "Fee-to-value ratio (SVR), best available measured path",
            18,
            "middle",
        ),
        _svg_text(
            width / 2,
            height - 10,
            "Payment value (USD, logarithmic positions)",
            13,
            "middle",
        ),
    ]
    for panel_index, n_batch in enumerate(BATCHES):
        col, row_index = panel_index % 2, panel_index // 2
        left = col * panel_w + margins[0]
        top = row_index * panel_h + 48
        plot_w = panel_w - margins[0] - margins[2]
        plot_h = panel_h - margins[1] - margins[3]
        panel_rows = [r for r in base_rows if int(r["n_batch"]) == n_batch]
        max_percent = max(
            (float(str(r["svr_percent"])) for r in panel_rows),
            default=1.0,
        )
        y_max = max(1.0, math.ceil(max_percent / 10) * 10)
        svg.append(_svg_text(left, top - 14, f"N={n_batch}", 14))
        svg.append(
            f'<rect x="{left}" y="{top}" width="{plot_w}" height="{plot_h}" '
            'fill="#f8fafc" stroke="#cbd5e1"/>'
        )
        for tick in range(0, 6):
            y_value = y_max * tick / 5
            y = top + plot_h - plot_h * y_value / y_max
            svg.append(
                f'<line x1="{left}" y1="{y:.2f}" x2="{left + plot_w}" y2="{y:.2f}" '
                'stroke="#e2e8f0"/>'
            )
            svg.append(_svg_text(left - 8, y + 4, f"{y_value:.1f}%", 10, "end"))
        x_positions = []
        for value_index, value in enumerate(VALUES_USD):
            x = left + plot_w * value_index / (len(VALUES_USD) - 1)
            x_positions.append(x)
            svg.append(_svg_text(x, top + plot_h + 20, f"${value:g}", 10, "middle"))
        for scheme in SCHEMES:
            scheme_rows = [r for r in panel_rows if r["scheme"] == scheme]
            points: list[str] = []
            for value_index, value in enumerate(VALUES_USD):
                same_value = [
                    r for r in scheme_rows if float(str(r["value_usd"])) == value
                ]
                if not same_value:
                    continue
                best = min(same_value, key=lambda r: float(str(r["effective_gas"])))
                percent = float(str(best["svr_percent"]))
                x = x_positions[value_index]
                y = top + plot_h - plot_h * percent / y_max
                points.append(f"{x:.2f},{y:.2f}")
                svg.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" '
                    f'fill="{colors[scheme]}"/>'
                )
            if len(points) > 1:
                svg.append(
                    f'<polyline points="{" ".join(points)}" fill="none" '
                    f'stroke="{colors[scheme]}" stroke-width="2"/>'
                )
    legend_y = height - 42
    for index, scheme in enumerate(SCHEMES):
        x = 80 + index * 235
        svg.append(
            f'<line x1="{x}" y1="{legend_y - 4}" x2="{x + 20}" y2="{legend_y - 4}" '
            f'stroke="{colors[scheme]}" stroke-width="3"/>'
        )
        svg.append(_svg_text(x + 26, legend_y, scheme, 11))
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


def _latency_figure(latency_rows: Sequence[Mapping[str, object]]) -> str:
    width, height = 1280, 650
    colors = ("#2563eb", "#dc2626")
    panels = [
        (
            "M1 signature verification latency (backend labels retained)",
            [
                row
                for row in latency_rows
                if row["source"] == "M1_microbench" and row["metric"] == "verify"
            ],
        ),
        (
            "M2 successful HTTP body round-trip latency",
            [
                row
                for row in latency_rows
                if row["source"] == "M2_http402"
                and row["metric"] == "round_trip"
                and row["transport"] == "body"
            ],
        ),
    ]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        _svg_text(width / 2, 28, "Latency summaries (µs; p50 and p95)", 18, "middle"),
    ]
    panel_height = 285
    for panel_index, (title, rows) in enumerate(panels):
        top = 48 + panel_index * panel_height
        left = 100
        plot_w = width - 160
        plot_h = 190
        svg.append(_svg_text(left, top, title, 14))
        max_value = max(
            [float(str(row["p95_us"])) for row in rows],
            default=1.0,
        )
        y_max = max(1.0, math.ceil(max_value / 1000) * 1000)
        svg.append(
            f'<rect x="{left}" y="{top + 12}" width="{plot_w}" height="{plot_h}" '
            'fill="#f8fafc" stroke="#cbd5e1"/>'
        )
        for tick in range(0, 5):
            value = y_max * tick / 4
            y = top + 12 + plot_h - plot_h * value / y_max
            svg.append(
                f'<line x1="{left}" y1="{y:.2f}" x2="{left + plot_w}" y2="{y:.2f}" '
                'stroke="#e2e8f0"/>'
            )
            svg.append(_svg_text(left - 8, y + 4, f"{value:.0f}", 10, "end"))
        group_w = plot_w / max(len(SCHEMES), 1)
        for index, scheme in enumerate(SCHEMES):
            scheme_rows = [row for row in rows if row["scheme"] == scheme]
            center = left + group_w * (index + 0.5)
            bar_w = min(24, group_w / 4)
            for metric_index, metric in enumerate(("p50_us", "p95_us")):
                found = next(
                    (row for row in scheme_rows if row.get(metric) not in {"", None}),
                    None,
                )
                if found is None:
                    continue
                value = float(str(found[metric]))
                bar_h = plot_h * value / y_max
                x = center - bar_w + metric_index * bar_w
                y = top + 12 + plot_h - bar_h
                svg.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{bar_w - 2:.2f}" '
                    f'height="{bar_h:.2f}" fill="{colors[metric_index]}"/>'
                )
            backend = str(scheme_rows[0]["backend"]) if scheme_rows else ""
            svg.append(_svg_text(center, top + 218, scheme, 10, "middle"))
            if backend:
                svg.append(_svg_text(center, top + 232, backend, 9, "middle"))
    svg.append(
        '<rect x="1010" y="27" width="12" height="12" fill="#2563eb"/>'
        + _svg_text(1028, 38, "p50", 11)
        + '<rect x="1080" y="27" width="12" height="12" fill="#dc2626"/>'
        + _svg_text(1098, 38, "p95", 11)
    )
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


def run(
    repo_root: Path,
    *,
    variant: Iterable[str] | None = None,
    scheme: Iterable[str] | None = None,
    n: int = 1_000,
    seed: int = 42,
    p_gas_gwei: float | None = None,
    p_eth_usd: float | None = None,
    phi: float = 0.01,
    phis: Sequence[float] = PHI_SENSITIVITY,
    output_dir: Path | None = None,
) -> dict[str, list[dict[str, object]]]:
    """Create all M3 artifacts from committed M1/M2 measurements."""

    if n < 1_000:
        raise ValueError("M3 requires --n >= 1000")
    if p_gas_gwei is None or p_eth_usd is None:
        raise ValueError("p_gas_gwei and p_eth_usd are required run parameters")
    if p_gas_gwei < 0 or p_eth_usd < 0:
        raise ValueError("gas price and ETH price must be non-negative")
    selected_variants = _selected(variant, VARIANTS)
    selected_schemes = _selected(scheme, SCHEMES)
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    artifact_dir = output_dir or repo_root / "paper" / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    source_dir = repo_root / "paper" / "artifacts"
    gas_rows = _read_csv(source_dir / "gas_table.csv")
    size_rows = _read_csv(source_dir / "size_table.csv")
    microbench_rows = _read_csv(source_dir / "microbench.csv")
    http_rows = _read_csv(source_dir / "http402.csv")
    real_pqc_rows = _read_csv(source_dir / "pqc_gas_real.csv")
    sources = _gas_sources(
        gas_rows,
        selected_schemes,
        selected_variants,
        real_pqc_rows,
    )
    economics_rows = _economics_rows(
        sources,
        p_gas_gwei,
        p_eth_usd,
        phi,
        selected_schemes,
    )
    break_even_rows = _break_even_rows(
        sources,
        p_gas_gwei,
        p_eth_usd,
        phis,
        selected_schemes,
    )
    latency_rows = _latency_rows(microbench_rows, http_rows, n)
    v4 = _v4_assumptions(p_gas_gwei, p_eth_usd, phi)
    hypotheses = _hypotheses(
        size_rows,
        gas_rows,
        http_rows,
        microbench_rows,
        economics_rows,
        real_pqc_rows,
    )

    economics_path = artifact_dir / "economics.csv"
    break_even_path = artifact_dir / "break_even.csv"
    latency_path = artifact_dir / "latency.csv"
    v4_path = artifact_dir / "v4_assumptions.json"
    hypotheses_path = artifact_dir / "hypotheses.json"
    fee_figure_path = artifact_dir / "fig_fee_to_value.svg"
    latency_figure_path = artifact_dir / "fig_latency.svg"
    metrics_path = artifact_dir / "m3_metrics.json"
    write_csv(economics_path, ECONOMICS_FIELDS, economics_rows)
    write_csv(break_even_path, BREAK_EVEN_FIELDS, break_even_rows)
    write_csv(latency_path, LATENCY_FIELDS, latency_rows)
    fee_figure_path.write_text(
        _fee_figure(economics_rows),
        encoding="utf-8",
        newline="\n",
    )
    latency_figure_path.write_text(
        _latency_figure(latency_rows),
        encoding="utf-8",
        newline="\n",
    )
    v4_path.write_text(
        json.dumps(v4, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    hypotheses_path.write_text(
        json.dumps(hypotheses, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    metrics_path.write_text(
        json.dumps(
            {
                "generated_by": "simulator/runner.py",
                "git_commit": commit,
                "dirty_before": dirty_before,
                "params": {
                    "seed": seed,
                    "n": n,
                    "p_gas_gwei": p_gas_gwei,
                    "p_eth_usd": p_eth_usd,
                    "phi": phi,
                    "phi_sensitivity": list(phis),
                    "values_usd": list(VALUES_USD),
                    "batch_sizes": list(BATCHES),
                    "gas_scenarios": _gas_prices(p_gas_gwei),
                },
                "source_artifacts": [
                    "paper/artifacts/gas_table.csv",
                    "paper/artifacts/size_table.csv",
                    "paper/artifacts/microbench.csv",
                    "paper/artifacts/http402.csv",
                    "paper/artifacts/pqc_gas_real.csv",
                    "paper/artifacts/pqc_verifier_provenance.json",
                ],
                "row_counts": {
                    "economics": len(economics_rows),
                    "break_even": len(break_even_rows),
                    "latency": len(latency_rows),
                },
                "v4_status": "assumption_not_measurement",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    artifacts = [
        economics_path,
        break_even_path,
        latency_path,
        v4_path,
        hypotheses_path,
        fee_figure_path,
        latency_figure_path,
        metrics_path,
    ]
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-m3-n{n}-s{seed}",
            "backend": "model_from_committed_artifacts",
            "params": {
                "seed": seed,
                "n": n,
                "p_gas_gwei": p_gas_gwei,
                "p_eth_usd": p_eth_usd,
                "phi": phi,
                "phi_sensitivity": list(phis),
                "values_usd": list(VALUES_USD),
                "batch_sizes": list(BATCHES),
                "gas_scenarios": _gas_prices(p_gas_gwei),
                "variants": list(selected_variants),
                "schemes": list(selected_schemes),
            },
            "artifacts": [
                str(path.relative_to(repo_root)).replace("\\", "/")
                for path in artifacts
            ],
            "started_at": started_at,
            "notes": {
                "v4": "assumption_not_measurement",
                "v1": "proxy_workload_not_pqc",
                "m2_anvil": "local_only",
            },
        },
        dirty_before,
        commit,
    )
    return {
        "economics": economics_rows,
        "break_even": break_even_rows,
        "latency": latency_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--variant",
        action="append",
        choices=("all", "V0", "V1", "V1-direct", "V2", "V3"),
    )
    parser.add_argument("--scheme", action="append", choices=("all",) + SCHEMES)
    parser.add_argument("--n", type=int, default=1_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--p-gas", type=float, required=True, help="Base gas price in gwei"
    )
    parser.add_argument("--p-eth", type=float, required=True, help="ETH/USD assumption")
    parser.add_argument("--phi", type=float, default=0.01)
    parser.add_argument("--out", type=Path, default=Path("paper/artifacts"))
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output_dir = args.out if args.out.is_absolute() else repo_root / args.out
    result = run(
        repo_root,
        variant=args.variant,
        scheme=args.scheme,
        n=args.n,
        seed=args.seed,
        p_gas_gwei=args.p_gas,
        p_eth_usd=args.p_eth,
        phi=args.phi,
        output_dir=output_dir.resolve(),
    )
    print(
        json.dumps(
            {
                "economics_rows": len(result["economics"]),
                "break_even_rows": len(result["break_even"]),
                "latency_rows": len(result["latency"]),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

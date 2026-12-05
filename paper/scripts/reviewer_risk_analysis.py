"""Summarize independent repetitions aimed at likely reviewer objections."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable

from benchmarks.common import append_manifest, git_state, utc_now


PYTHON_ARTIFACTS = (
    "paper/artifacts/microbench.csv",
    "paper/artifacts/microbench_replication_seed7.csv",
    "paper/artifacts/microbench_replication_seed123.csv",
)
NATIVE_ARTIFACTS = (
    "paper/artifacts/microbench_native.csv",
    "paper/artifacts/microbench_native_replication2.csv",
)
PROXY_ARTIFACTS = (
    "paper/artifacts/http402_proxy_sensitivity.csv",
    "paper/artifacts/http402_proxy_sensitivity_seed7.csv",
    "paper/artifacts/http402_proxy_sensitivity_seed123.csv",
)


def _load_csv(repo_root: Path, relative_path: str) -> list[dict[str, str]]:
    with repo_root.joinpath(*relative_path.split("/")).open(
        "r", encoding="utf-8", newline=""
    ) as handle:
        return list(csv.DictReader(handle))


def _run_summary(
    repo_root: Path, paths: Iterable[str], key_fields: tuple[str, ...]
) -> list[dict[str, Any]]:
    loaded = [(path, _load_csv(repo_root, path)) for path in paths]
    keys = set.intersection(
        *(
            {tuple(row[field] for field in key_fields) for row in rows}
            for _, rows in loaded
        )
    )
    summaries: list[dict[str, Any]] = []
    for key in sorted(keys):
        rows = [
            next(
                row
                for row in source_rows
                if tuple(row[field] for field in key_fields) == key
            )
            for _, source_rows in loaded
        ]
        means = [float(row["mean_us"]) for row in rows if "mean_us" in row]
        summaries.append(
            {
                **dict(zip(key_fields, key)),
                "n_values": [int(row["n"]) for row in rows],
                "status_values": [row["status"] for row in rows],
                "verify_ok_values": [
                    int(row["verify_ok"]) for row in rows if row.get("verify_ok")
                ],
                "mean_us_values": means,
                "mean_us_min": min(means) if means else None,
                "mean_us_max": max(means) if means else None,
                "mean_us_max_min_ratio": (
                    max(means) / min(means) if means and min(means) > 0 else None
                ),
            }
        )
    return summaries


def _proxy_summary(repo_root: Path) -> dict[str, Any]:
    loaded = [(path, _load_csv(repo_root, path)) for path in PROXY_ARTIFACTS]
    keys = set.intersection(
        *(
            {
                (row["header_limit_bytes"], row["scheme"], row["transport"])
                for row in rows
            }
            for _, rows in loaded
        )
    )
    summaries: list[dict[str, Any]] = []
    for limit, scheme, transport in sorted(
        keys, key=lambda item: (int(item[0]), item[1], item[2])
    ):
        matching = [
            next(
                row
                for row in source_rows
                if (
                    row["header_limit_bytes"],
                    row["scheme"],
                    row["transport"],
                )
                == (limit, scheme, transport)
            )
            for _, source_rows in loaded
        ]
        status_counts = [
            [
                int(row[field])
                for field in (
                    "t2_status_200",
                    "t2_status_402",
                    "t2_status_400",
                    "t2_status_431",
                )
            ]
            for row in matching
        ]
        reject_counts = [int(row["header_reject_count"]) for row in matching]
        summaries.append(
            {
                "header_limit_bytes": int(limit),
                "scheme": scheme,
                "transport": transport,
                "n_values": [int(row["n"]) for row in matching],
                "header_bytes_values": [int(row["header_bytes"]) for row in matching],
                "body_bytes_values": [int(row["body_bytes"]) for row in matching],
                "success_count_values": [
                    int(row["t2_success_count"]) for row in matching
                ],
                "status_counts_values": status_counts,
                "status_counts_stable": len({tuple(value) for value in status_counts})
                == 1,
                "header_reject_count_values": reject_counts,
                "header_reject_count_stable": len(set(reject_counts)) == 1,
            }
        )
    return {
        "run_count": len(loaded),
        "all_status_counts_stable": all(
            row["status_counts_stable"] for row in summaries
        ),
        "all_header_reject_counts_stable": all(
            row["header_reject_count_stable"] for row in summaries
        ),
        "rows": summaries,
    }


def build_report(repo_root: Path) -> dict[str, Any]:
    """Build a report without rerunning any measurement."""

    python_rows = _run_summary(repo_root, PYTHON_ARTIFACTS, ("scheme", "op"))
    native_rows = _run_summary(repo_root, NATIVE_ARTIFACTS, ("scheme", "op"))
    return {
        "generated_by": "paper/scripts/reviewer_risk_analysis.py",
        "purpose": [
            "independent-seed stability of Python timing summaries",
            "same native C measurement-layer repetition",
            "Nginx header-limit classification stability",
        ],
        "python_microbench": {
            "run_count": len(PYTHON_ARTIFACTS),
            "source_artifacts": list(PYTHON_ARTIFACTS),
            "common_rows": len(python_rows),
            "all_n_equal_1000": all(
                value == 1000 for row in python_rows for value in row["n_values"]
            ),
            "all_verification_counts_1000": all(
                value == 1000
                for row in python_rows
                if row["op"] == "verify"
                for value in row["verify_ok_values"]
            ),
            "rows": python_rows,
        },
        "native_microbench": {
            "run_count": len(NATIVE_ARTIFACTS),
            "source_artifacts": list(NATIVE_ARTIFACTS),
            "common_rows": len(native_rows),
            "all_n_equal_1000": all(
                value == 1000 for row in native_rows for value in row["n_values"]
            ),
            "all_verification_counts_1000": all(
                value == 1000
                for row in native_rows
                if row["op"] == "verify"
                for value in row["verify_ok_values"]
            ),
            "rows": native_rows,
        },
        "nginx_proxy": {
            "source_artifacts": list(PROXY_ARTIFACTS),
            **_proxy_summary(repo_root),
        },
    }


def main() -> int:
    """Write the committed reviewer-risk analysis artifact."""

    repo_root = Path(__file__).resolve().parents[2]
    commit, dirty_before = git_state(repo_root)
    started_at = utc_now()
    output = repo_root / "paper" / "artifacts" / "reviewer_risk_summary.json"
    output.write_text(
        json.dumps(build_report(repo_root), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    append_manifest(
        repo_root,
        {
            "run_id": f"{started_at}-reviewer-risk-analysis",
            "backend": "derived-analysis",
            "params": {
                "python_runs": list(PYTHON_ARTIFACTS),
                "native_runs": list(NATIVE_ARTIFACTS),
                "nginx_runs": list(PROXY_ARTIFACTS),
            },
            "artifacts": [str(output.relative_to(repo_root))],
            "started_at": started_at,
        },
        dirty_before,
        commit,
    )
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

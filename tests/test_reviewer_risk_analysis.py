"""Tests for the reviewer-risk repetition analysis."""

from __future__ import annotations

from pathlib import Path

from paper.scripts.reviewer_risk_analysis import build_report


def test_reviewer_risk_repetitions_are_complete() -> None:
    report = build_report(Path(__file__).resolve().parents[1])

    assert report["python_microbench"]["run_count"] == 3
    assert report["python_microbench"]["common_rows"] == 12
    assert report["python_microbench"]["all_n_equal_1000"] is True
    assert report["python_microbench"]["all_verification_counts_1000"] is True
    assert report["native_microbench"]["run_count"] == 2
    assert report["native_microbench"]["common_rows"] == 12
    assert report["native_microbench"]["all_n_equal_1000"] is True
    assert report["native_microbench"]["all_verification_counts_1000"] is True
    assert report["nginx_proxy"]["run_count"] == 3
    assert report["nginx_proxy"]["all_status_counts_stable"] is True
    assert report["nginx_proxy"]["all_header_reject_counts_stable"] is True

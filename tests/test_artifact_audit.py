"""Regression tests for the manuscript evidence audit."""

from __future__ import annotations

from pathlib import Path

from paper.scripts.audit_artifacts import audit_repository


def test_committed_evidence_audit_passes() -> None:
    repo_root = Path(__file__).resolve().parents[1]

    assert audit_repository(repo_root) == []

"""M0 smoke tests for the local, dependency-light testbed."""

from __future__ import annotations

import platform
import sys


def test_supported_python_runtime() -> None:
    """The project must run on the supported Windows Python runtime."""

    assert sys.version_info >= (3, 11)
    assert platform.system() == "Windows"

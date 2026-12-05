"""Unit tests for the Nginx proxy sensitivity configuration."""

from __future__ import annotations

import pytest

from benchmarks.http402_proxy import _nginx_config


def test_nginx_config_exposes_requested_header_limit() -> None:
    config = _nginx_config(8_192)

    assert "large_client_header_buffers 4 8k;" in config
    assert "proxy_pass http://x402-nginx-backend:8080;" in config


def test_nginx_config_rejects_non_kib_limits() -> None:
    with pytest.raises(ValueError):
        _nginx_config(8_193)

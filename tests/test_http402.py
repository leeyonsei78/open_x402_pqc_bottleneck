"""Unit tests for the local HTTP 402 transport paths."""

from __future__ import annotations

from benchmarks.common import derive_seed
from simulator.http402 import Facilitator, ResourceApplication, fixture_payment
from simulator.signing import make_signer


def _run_once(scheme: str, transport: str, fallback: bool = False) -> object:
    signer = make_signer(scheme, "auto")
    keypair = signer.keygen(derive_seed(42, 0, "http-test"))
    payment = fixture_payment(signer, keypair, "0.10", 1)
    app = ResourceApplication(Facilitator(signer, keypair.public_key), transport)
    app.start()
    try:
        return app.round_trip(payment, fallback=fallback)
    finally:
        app.close()


def test_header_and_body_transport_succeed_for_ecdsa() -> None:
    header = _run_once("ecdsa-secp256k1", "header")
    body = _run_once("ecdsa-secp256k1", "body")

    assert header.status == 200
    assert body.status == 200


def test_large_header_falls_back_to_body() -> None:
    result = _run_once("ml-dsa-65", "header", fallback=True)

    assert result.status == 200
    assert result.header_attempt_status == 431
    assert result.fallback_used

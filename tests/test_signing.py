"""Unit tests for the M1 signer interface and byte accounting."""

from __future__ import annotations

import pytest

from benchmarks.common import calldata_bytes, header_bytes
from simulator.signing import (
    BackendUnavailable,
    SCHEMES,
    canonical_scheme,
    make_signer,
)


@pytest.mark.parametrize(
    ("scheme", "backend"),
    (
        ("ecdsa-secp256k1", "python"),
        ("ml-dsa-44", "python"),
        ("ml-dsa-65", "python"),
        ("falcon-512", "native"),
        ("hybrid", "python"),
    ),
)
def test_signer_round_trip_and_sizes(scheme: str, backend: str) -> None:
    try:
        signer = make_signer(scheme, backend)
    except BackendUnavailable as exc:
        pytest.skip(str(exc))
    keypair = signer.keygen(bytes(range(32)))
    signature = signer.sign(b"m1-test-payload", keypair.secret_key)

    assert signer.verify(b"m1-test-payload", signature, keypair.public_key)
    assert not signer.verify(b"tampered", signature, keypair.public_key)
    assert len(keypair.public_key) == signer.sizes["pk"]
    assert len(signature) <= signer.sizes["sig"] or scheme == "falcon-512"
    assert header_bytes(signature, keypair.public_key, signer.scheme) > 0
    assert calldata_bytes(signature, keypair.public_key, signer.scheme) > 0


def test_scheme_aliases_cover_the_study_arms() -> None:
    assert canonical_scheme("ECDSA") == "ecdsa-secp256k1"
    assert canonical_scheme("ml-dsa-65") == "ml-dsa-65"
    assert set(SCHEMES) == {
        "ecdsa-secp256k1",
        "ml-dsa-44",
        "ml-dsa-65",
        "falcon-512",
        "hybrid",
    }

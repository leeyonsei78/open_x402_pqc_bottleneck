"""Generate the ML-DSA-65 boundary test vectors used by the Forge KAT suite.

The curated ACVP-style file ``contracts/test/vectors/ml_dsa_65_verify.json``
holds 15 vectors (3 valid / 12 adversarial).  This script adds two *valid*
vectors that are needed to exercise boundary behaviour that cannot be tested
with the curated file alone:

* index 0 -- a valid signature made with a 255-byte context, the maximum
  context length allowed by FIPS 204 (``ctx 255 accept``);
* index 1 -- a valid signature with an empty context, used as the fixture for
  the 3-argument ``MLDSA65.verify(pk, message, sig)`` API.

The signatures are produced by the external ML-DSA-65 reference implementation
shipped with ``cryptography`` (OpenSSL 3.5), not by any repository code.  The
key pair is derived deterministically from a fixed 32-byte seed so that the
public key is reproducible; OpenSSL may hedge the signature randomness, so a
regenerated signature can differ while still verifying against the same key.

Output schema matches the curated vector file: a JSON array of objects with
``pkey``, ``msg``, ``ctx``, ``sig`` (``0x``-prefixed hex), ``expected`` and
``reason``.

Usage (from the repository root):

    python benchmarks/pqc_boundary_vectors.py

Requires: ``cryptography`` with ML-DSA support (tested with 50.0.2 / OpenSSL
3.5.7).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

OUTPUT = Path("contracts/test/vectors/ml_dsa_65_boundary_vectors.json")

SEED_DOMAIN = b"open_x402_pqc_bottleneck/ml-dsa-65/boundary-vector/seed/v1/"
CTX255_DOMAIN = b"open_x402_pqc_bottleneck/ml-dsa-65/boundary-vector/ctx255/v1/"
EMPTY_CTX_DOMAIN = b"open_x402_pqc_bottleneck/ml-dsa-65/boundary-vector/empty-ctx/v1/"


def _seed(domain: bytes) -> bytes:
    return hashlib.sha256(domain).digest()


def _ctx255() -> bytes:
    # 255 bytes: 0..254, the longest context FIPS 204 permits.
    return bytes(range(255))


def _message(domain: bytes) -> bytes:
    return hashlib.shake_256(domain).digest(64)


def _hex(value: bytes) -> str:
    return "0x" + value.hex().upper()


def build_vectors() -> list[dict[str, object]]:
    from cryptography.hazmat.primitives.asymmetric import mldsa

    vectors: list[dict[str, object]] = []

    ctx255_domain = CTX255_DOMAIN
    private_key = mldsa.MLDSA65PrivateKey.from_seed_bytes(_seed(ctx255_domain))
    public_key = private_key.public_key()
    pk = public_key.public_bytes_raw()
    message = _message(ctx255_domain)
    ctx = _ctx255()
    sig = private_key.sign(message, ctx)
    public_key.verify(sig, message, ctx)
    vectors.append(
        {
            "msg": _hex(message),
            "pkey": _hex(pk),
            "ctx": _hex(ctx),
            "sig": _hex(sig),
            "expected": True,
            "reason": "valid signature with maximum-length 255-byte context",
        }
    )

    empty_domain = EMPTY_CTX_DOMAIN
    private_key = mldsa.MLDSA65PrivateKey.from_seed_bytes(_seed(empty_domain))
    public_key = private_key.public_key()
    pk = public_key.public_bytes_raw()
    message = _message(empty_domain)
    sig = private_key.sign(message)
    public_key.verify(sig, message)
    vectors.append(
        {
            "msg": _hex(message),
            "pkey": _hex(pk),
            "ctx": "0x",
            "sig": _hex(sig),
            "expected": True,
            "reason": "valid signature with empty context (3-argument API fixture)",
        }
    )

    return vectors


def main() -> int:
    import cryptography
    from cryptography.hazmat.backends.openssl.backend import backend

    vectors = build_vectors()
    output = OUTPUT
    output.write_text(
        json.dumps(vectors, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"wrote {output} ({len(vectors)} vectors) using cryptography "
        f"{cryptography.__version__}, OpenSSL {backend.openssl_version_text()}"
    )
    for index, vector in enumerate(vectors):
        print(
            index,
            vector["reason"],
            "pk",
            len(bytes.fromhex(str(vector["pkey"])[2:])),
            "msg",
            len(bytes.fromhex(str(vector["msg"])[2:])),
            "ctx",
            len(bytes.fromhex(str(vector["ctx"])[2:])),
            "sig",
            len(bytes.fromhex(str(vector["sig"])[2:])),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

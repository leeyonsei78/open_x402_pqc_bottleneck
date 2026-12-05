"""Replaceable signing interfaces and the M1 signer implementations.

The ML-DSA path is deliberately backed by ``dilithium-py``.  It is a
pure-Python FIPS 204 implementation and is the default for ML-DSA-44/65 on
Windows.  Falcon is attempted through the optional pre-built ``pqcrypto``
wheel because no verified pure-Python Falcon package was available for this
Python 3.13 environment; the benchmark records that backend distinction.
"""

from __future__ import annotations

import hashlib
import importlib
import secrets
from dataclasses import dataclass
from typing import Mapping, Protocol

SCHEMES: tuple[str, ...] = (
    "ecdsa-secp256k1",
    "ml-dsa-44",
    "ml-dsa-65",
    "falcon-512",
    "hybrid",
)

SCHEME_ALIASES: Mapping[str, str] = {
    "ecdsa": "ecdsa-secp256k1",
    "ecdsa-secp256k1": "ecdsa-secp256k1",
    "ml-dsa-44": "ml-dsa-44",
    "ml-dsa-65": "ml-dsa-65",
    "falcon-512": "falcon-512",
    "hybrid": "hybrid",
}

SPEC_SIZES: Mapping[str, Mapping[str, int]] = {
    "ecdsa-secp256k1": {"sig": 65, "pk": 33, "sk": 32},
    "ml-dsa-44": {"sig": 2_420, "pk": 1_312, "sk": 2_560},
    "ml-dsa-65": {"sig": 3_309, "pk": 1_952, "sk": 4_032},
    "falcon-512": {"sig": 666, "pk": 897, "sk": 1_281},
    "hybrid": {"sig": 3_374, "pk": 1_985, "sk": 4_064},
}


class BackendUnavailable(RuntimeError):
    """Raised when an optional cryptographic backend is not importable."""


@dataclass(frozen=True)
class KeyPair:
    """A serialized public/private key pair used by a signer."""

    public_key: bytes
    secret_key: bytes


class Signer(Protocol):
    """Common interface consumed by simulators and benchmark runners."""

    scheme: str
    backend: str

    @property
    def sizes(self) -> Mapping[str, int]:
        """Return specification sizes for the scheme."""

    def keygen(self, seed: bytes | None = None) -> KeyPair:
        """Generate or deterministically derive a key pair."""

    def sign(self, payload: bytes, secret_key: bytes) -> bytes:
        """Sign a payload with a serialized secret key."""

    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool:
        """Verify a signature against a serialized public key."""


def canonical_scheme(scheme: str) -> str:
    """Normalize a CLI scheme name and reject unknown schemes."""

    normalized = scheme.strip().lower()
    try:
        return SCHEME_ALIASES[normalized]
    except KeyError as exc:
        choices = ", ".join(SCHEMES)
        raise ValueError(f"unknown scheme {scheme!r}; choose from {choices}") from exc


def _seed_bytes(seed: bytes | None, label: bytes) -> bytes:
    if seed is None:
        return secrets.token_bytes(32)
    return hashlib.sha256(label + seed).digest()


class ECDSASigner:
    """ECDSA-secp256k1 signer using eth-account/eth-keys."""

    scheme = "ecdsa-secp256k1"

    def __init__(self, backend: str = "python") -> None:
        self.backend = backend

    @property
    def sizes(self) -> Mapping[str, int]:
        return SPEC_SIZES[self.scheme]

    def keygen(self, seed: bytes | None = None) -> KeyPair:
        from eth_keys import keys

        private_key = _seed_bytes(seed, b"x402-ecdsa")
        if int.from_bytes(private_key, "big") == 0:
            private_key = hashlib.sha256(private_key + b"nonzero").digest()
        key = keys.PrivateKey(private_key)
        return KeyPair(
            public_key=key.public_key.to_compressed_bytes(),
            secret_key=private_key,
        )

    def sign(self, payload: bytes, secret_key: bytes) -> bytes:
        from eth_account import Account
        from eth_account.messages import encode_defunct

        signed = Account.sign_message(
            encode_defunct(primitive=payload),
            private_key=secret_key,
        )
        return bytes(signed.signature)

    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool:
        from eth_account import Account
        from eth_account.messages import encode_defunct
        from eth_keys import keys

        if len(signature) != self.sizes["sig"]:
            return False
        try:
            expected = keys.PublicKey.from_compressed_bytes(
                public_key
            ).to_checksum_address()
            recovered = Account.recover_message(
                encode_defunct(primitive=payload),
                signature=signature,
            )
        except (ValueError, TypeError):
            return False
        return recovered.lower() == expected.lower()


class _DilithiumPythonSigner:
    """Pure-Python ML-DSA adapter around the FIPS 204 implementation."""

    _parameter_sets: Mapping[str, str] = {
        "ml-dsa-44": "ML_DSA_44",
        "ml-dsa-65": "ML_DSA_65",
    }

    def __init__(self, scheme: str) -> None:
        self.scheme = scheme
        self.backend = "python"
        try:
            module = importlib.import_module("dilithium_py.ml_dsa")
            self._algorithm = getattr(module, self._parameter_sets[scheme])
        except (ImportError, AttributeError) as exc:
            raise BackendUnavailable(
                "dilithium-py is required for the pure-Python ML-DSA backend"
            ) from exc

    @property
    def sizes(self) -> Mapping[str, int]:
        return SPEC_SIZES[self.scheme]

    def keygen(self, seed: bytes | None = None) -> KeyPair:
        if seed is None:
            public_key, secret_key = self._algorithm.keygen()
        else:
            public_key, secret_key = self._algorithm.key_derive(
                _seed_bytes(seed, self.scheme.encode("ascii"))
            )
        return KeyPair(public_key=public_key, secret_key=secret_key)

    def sign(self, payload: bytes, secret_key: bytes) -> bytes:
        return self._algorithm.sign(secret_key, payload, deterministic=True)

    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool:
        return bool(self._algorithm.verify(public_key, payload, signature))


class _PQCryptoSigner:
    """Optional pre-built pqcrypto adapter for Falcon or native comparisons."""

    _modules: Mapping[str, str] = {
        "ml-dsa-44": "pqcrypto.sign.ml_dsa_44",
        "ml-dsa-65": "pqcrypto.sign.ml_dsa_65",
        "falcon-512": "pqcrypto.sign.falcon_512",
    }

    def __init__(self, scheme: str) -> None:
        self.scheme = scheme
        self.backend = "native"
        try:
            self._algorithm = importlib.import_module(self._modules[scheme])
        except (ImportError, AttributeError) as exc:
            raise BackendUnavailable(
                "pqcrypto==0.3.4 pre-built wheel is required for this native backend"
            ) from exc

    @property
    def sizes(self) -> Mapping[str, int]:
        return SPEC_SIZES[self.scheme]

    def keygen(self, seed: bytes | None = None) -> KeyPair:
        del seed  # pqcrypto exposes system-random key generation only.
        public_key, secret_key = self._algorithm.generate_keypair()
        return KeyPair(public_key=public_key, secret_key=secret_key)

    def sign(self, payload: bytes, secret_key: bytes) -> bytes:
        return bytes(self._algorithm.sign(secret_key, payload))

    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool:
        return bool(self._algorithm.verify(public_key, payload, signature))


class HybridSigner:
    """Require both ECDSA and ML-DSA-65 signatures to verify."""

    scheme = "hybrid"

    def __init__(self, backend: str = "python") -> None:
        self.backend = backend
        self._ecdsa = ECDSASigner(backend=backend)
        self._pqc: Signer
        if backend == "python":
            self._pqc = _DilithiumPythonSigner("ml-dsa-65")
        elif backend == "native":
            self._pqc = _PQCryptoSigner("ml-dsa-65")
        else:
            raise ValueError(f"unsupported hybrid backend: {backend}")

    @property
    def sizes(self) -> Mapping[str, int]:
        return SPEC_SIZES[self.scheme]

    def keygen(self, seed: bytes | None = None) -> KeyPair:
        ecdsa = self._ecdsa.keygen(_seed_bytes(seed, b"hybrid-ecdsa") if seed else None)
        pqc = self._pqc.keygen(_seed_bytes(seed, b"hybrid-pqc") if seed else None)
        return KeyPair(
            public_key=ecdsa.public_key + pqc.public_key,
            secret_key=ecdsa.secret_key + pqc.secret_key,
        )

    def sign(self, payload: bytes, secret_key: bytes) -> bytes:
        ecdsa_secret = secret_key[: self._ecdsa.sizes["sk"]]
        pqc_secret = secret_key[self._ecdsa.sizes["sk"] :]
        return self._ecdsa.sign(payload, ecdsa_secret) + self._pqc.sign(
            payload, pqc_secret
        )

    def verify(self, payload: bytes, signature: bytes, public_key: bytes) -> bool:
        ecdsa_pk_len = self._ecdsa.sizes["pk"]
        ecdsa_sig_len = self._ecdsa.sizes["sig"]
        return self._ecdsa.verify(
            payload,
            signature[:ecdsa_sig_len],
            public_key[:ecdsa_pk_len],
        ) and self._pqc.verify(
            payload,
            signature[ecdsa_sig_len:],
            public_key[ecdsa_pk_len:],
        )


def make_signer(scheme: str, backend: str = "auto") -> Signer:
    """Construct a signer, preferring pure Python for the default path."""

    canonical = canonical_scheme(scheme)
    if canonical == "ecdsa-secp256k1":
        return ECDSASigner(backend="python" if backend == "auto" else backend)
    if canonical == "hybrid":
        selected = "python" if backend == "auto" else backend
        return HybridSigner(selected)
    if backend == "auto":
        if canonical in {"ml-dsa-44", "ml-dsa-65"}:
            return _DilithiumPythonSigner(canonical)
        return _PQCryptoSigner(canonical)
    if backend == "python":
        return _DilithiumPythonSigner(canonical)
    if backend == "native":
        return _PQCryptoSigner(canonical)
    raise ValueError("backend must be one of: auto, python, native")


def backend_probe() -> dict[str, str]:
    """Return import status for the backends used by ``env_check``."""

    status: dict[str, str] = {}
    try:
        importlib.import_module("dilithium_py.ml_dsa")
        status["dilithium-py"] = "available"
    except ImportError as exc:
        status["dilithium-py"] = f"unavailable: {exc}"
    try:
        importlib.import_module("pqcrypto.sign.falcon_512")
        status["pqcrypto-falcon"] = "available"
    except ImportError as exc:
        status["pqcrypto-falcon"] = f"unavailable: {exc}"
    status["falcon-pure-python"] = (
        "unavailable: no verified pure-Python Falcon package pinned for Python 3.13; "
        "native pre-built pqcrypto wheel is used when installed"
    )
    return status

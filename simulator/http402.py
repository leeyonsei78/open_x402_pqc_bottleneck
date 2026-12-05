"""Local HTTP 402 round-trip simulator for the T1/T2 transport comparison."""

from __future__ import annotations

import base64
import http.client
import json
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from simulator.signing import KeyPair, Signer


def encode_payment(
    scheme: str,
    message: bytes,
    signature: bytes,
    public_key: bytes,
    value_usd: str,
    n_batch: int,
) -> bytes:
    """Encode a deterministic synthetic payment body."""

    envelope = {
        "batch": n_batch,
        "message": base64.b64encode(message).decode("ascii"),
        "publicKey": base64.b64encode(public_key).decode("ascii"),
        "scheme": scheme,
        "signature": base64.b64encode(signature).decode("ascii"),
        "valueUsd": value_usd,
    }
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True).encode("utf-8")


def header_value(payment: bytes) -> bytes:
    """Return the base64 value carried by ``X-PAYMENT``."""

    return base64.b64encode(payment)


@dataclass
class Facilitator:
    """In-process facilitator that verifies a known synthetic signer."""

    signer: Signer
    public_key: bytes

    def verify(self, payment: dict[str, Any]) -> tuple[bool, float]:
        message = base64.b64decode(payment["message"])
        signature = base64.b64decode(payment["signature"])
        public_key = base64.b64decode(payment["publicKey"])
        started = time.perf_counter_ns()
        valid = (
            payment["scheme"] == self.signer.scheme
            and public_key == self.public_key
            and self.signer.verify(message, signature, public_key)
        )
        verify_us = (time.perf_counter_ns() - started) / 1_000
        return valid, verify_us


@dataclass
class RoundTripResult:
    """One paid request result and its timing breakdown."""

    status: int
    initial_status: int
    elapsed_us: float
    verify_us: float
    header_attempt_status: int
    fallback_used: bool


class _ResourceHandler(BaseHTTPRequestHandler):
    server_version = "x402-local/1.0"

    def _app(self) -> "ResourceApplication":
        return self.server.application  # type: ignore[attr-defined]

    def _send_json(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _payment_from_request(self) -> bytes | None:
        header = self.headers.get("X-PAYMENT")
        if header is not None:
            return base64.b64decode(header.encode("ascii"))
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            return self.rfile.read(length)
        return None

    def _handle_paid(self) -> None:
        app = self._app()
        payment_bytes = self._payment_from_request()
        if payment_bytes is None:
            self._send_json(402, {"error": "payment_required"})
            return
        if (
            self.headers.get("X-PAYMENT") is not None
            and len(self.headers["X-PAYMENT"].encode("latin-1")) > app.header_limit
        ):
            self._send_json(431, {"error": "header_limit_exceeded"})
            return
        try:
            payment = json.loads(payment_bytes.decode("utf-8"))
            valid, verify_us = app.facilitator.verify(payment)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            valid, verify_us = False, 0.0
        if not valid:
            self._send_json(402, {"error": "invalid_payment"})
            return
        app.last_verify_us = verify_us
        self._send_json(
            200,
            {
                "ok": True,
                "scheme": app.facilitator.signer.scheme,
                "transport": app.transport,
            },
        )

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/resource":
            self._send_json(404, {"error": "not_found"})
            return
        if self.headers.get("X-PAYMENT") is None:
            self.send_response(402)
            self.send_header("Payment-Required", "exact")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._handle_paid()

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/resource":
            self._send_json(404, {"error": "not_found"})
            return
        self._handle_paid()

    def log_message(self, *_args: object) -> None:
        return


class ResourceApplication:
    """Threaded loopback server with a single x402-protected resource."""

    def __init__(
        self,
        facilitator: Facilitator,
        transport: str,
        header_limit: int = 8_192,
    ) -> None:
        if transport not in {"header", "body"}:
            raise ValueError("transport must be 'header' or 'body'")
        self.facilitator = facilitator
        self.transport = transport
        self.header_limit = header_limit
        self.last_verify_us = 0.0
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _ResourceHandler)
        self._server.application = self  # type: ignore[attr-defined]
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="x402-resource-server",
            daemon=True,
        )

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def round_trip(self, payment: bytes, fallback: bool = False) -> RoundTripResult:
        encoded = header_value(payment)
        started = time.perf_counter_ns()
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        connection.request("GET", "/resource")
        initial = connection.getresponse()
        initial_status = initial.status
        initial.read()
        connection.close()
        if initial_status != 402:
            return RoundTripResult(initial_status, initial_status, 0.0, 0.0, 0, False)

        if self.transport == "header":
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            connection.request(
                "GET",
                "/resource",
                headers={"X-PAYMENT": encoded.decode("ascii")},
            )
        else:
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            connection.request("POST", "/resource", body=payment)
        response = connection.getresponse()
        header_status = response.status
        response.read()
        connection.close()
        fallback_used = False
        if fallback and self.transport == "header" and header_status == 431:
            fallback_used = True
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            connection.request("POST", "/resource", body=payment)
            response = connection.getresponse()
            final_status = response.status
            response.read()
            connection.close()
        else:
            final_status = header_status
        elapsed_us = (time.perf_counter_ns() - started) / 1_000
        return RoundTripResult(
            final_status,
            initial_status,
            elapsed_us,
            self.last_verify_us,
            header_status,
            fallback_used,
        )


def fixture_payment(
    signer: Signer,
    keypair: KeyPair,
    value_usd: str = "0.10",
    n_batch: int = 1,
    seed: int = 42,
) -> bytes:
    """Build one signed synthetic payment for the HTTP loopback."""

    message = f"x402|{signer.scheme}|{value_usd}|{n_batch}|{seed}".encode("ascii")
    signature = signer.sign(message, keypair.secret_key)
    return encode_payment(
        signer.scheme,
        message,
        signature,
        keypair.public_key,
        value_usd,
        n_batch,
    )

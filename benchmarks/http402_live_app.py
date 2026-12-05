"""FastAPI application used by the live HTTP 402 measurement."""

from __future__ import annotations

import base64
import binascii
import json
import os
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from simulator.signing import BackendUnavailable, Signer, make_signer


SCHEME = os.environ.get("X402_SCHEME", "ecdsa-secp256k1")
SEED = int(os.environ.get("X402_SEED", "42"))
HEADER_LIMIT = int(os.environ.get("X402_HEADER_LIMIT", "8192"))
VERIFY = os.environ.get("X402_VERIFY", "1") == "1"

try:
    SIGNER: Signer | None = make_signer(SCHEME, "auto")
except (BackendUnavailable, ImportError):
    SIGNER = None

app = FastAPI(title="x402 live measurement", docs_url=None, redoc_url=None)


def _json_response(status_code: int, payload: dict[str, object]) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=payload)


def _decode_payment(encoded: str | None, body: bytes) -> dict[str, Any] | None:
    try:
        raw = (
            base64.b64decode(encoded.encode("ascii"), validate=True)
            if encoded
            else body
        )
        parsed = json.loads(raw.decode("utf-8"))
    except (
        ValueError,
        TypeError,
        UnicodeDecodeError,
        binascii.Error,
        json.JSONDecodeError,
    ):
        return None
    return parsed if isinstance(parsed, dict) else None


@app.api_route("/resource", methods=["GET", "POST"])
async def resource(request: Request) -> Response:
    payment_header = request.headers.get("x-payment")
    if payment_header is None and request.method == "GET":
        return Response(
            status_code=402,
            headers={"Payment-Required": "exact", "Content-Length": "0"},
        )

    if (
        payment_header is not None
        and len(payment_header.encode("latin-1")) > HEADER_LIMIT
    ):
        return _json_response(431, {"error": "header_limit_exceeded"})

    body = await request.body()
    payment = _decode_payment(payment_header, body)
    if payment is None or SIGNER is None:
        return _json_response(402, {"error": "invalid_payment"})

    if VERIFY:
        try:
            message = base64.b64decode(payment["message"], validate=True)
            signature = base64.b64decode(payment["signature"], validate=True)
            public_key = base64.b64decode(payment["publicKey"], validate=True)
            started = time.perf_counter_ns()
            valid = payment.get("scheme") == SIGNER.scheme and SIGNER.verify(
                message, signature, public_key
            )
            verify_us = (time.perf_counter_ns() - started) / 1_000
        except (KeyError, TypeError, ValueError, binascii.Error):
            valid = False
            verify_us = 0.0
        if not valid:
            return _json_response(402, {"error": "invalid_payment"})
    else:
        verify_us = 0.0

    return JSONResponse(
        status_code=200,
        content={"ok": True, "scheme": SCHEME, "verify_us": verify_us},
    )

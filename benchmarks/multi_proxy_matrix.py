"""Measure real local HTTP runtime header rejection thresholds."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable

from benchmarks.common import write_csv
from benchmarks.p1_common import append_p1_manifest, p1_git_state

HOST = "127.0.0.1"
DEFAULT_MAX_PROBE_BYTES = 1_048_576
HEADER_NAME = "X-PAYLOAD"
FAILURE_CODES = {400, 413, 431}

FIELDNAMES = (
    "runtime",
    "kind",
    "status",
    "runtime_version",
    "configuration_limit_bytes",
    "configuration_limit_source",
    "configuration_status",
    "header_name",
    "probe_method",
    "max_probe_bytes",
    "last_success_header_line_bytes",
    "last_success_header_block_bytes",
    "actual_failure_start_bytes",
    "actual_failure_header_line_bytes",
    "actual_failure_status_code",
    "actual_failure_response_line",
    "actual_failure_response_sha256",
    "failure_capture_status",
    "server_command",
    "reason",
)

FASTAPI_SERVER = """
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

app = FastAPI(docs_url=None, redoc_url=None)

@app.get("/resource")
async def resource() -> PlainTextResponse:
    return PlainTextResponse("ok")
"""

PYTHON_SERVER = """
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/resource":
            self.send_response(404)
            self.end_headers()
            return
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        return

ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
"""

NODE_SERVER = r"""
const http = require("http");
const port = Number(process.argv[2]);
const server = http.createServer((req, res) => {
  if (req.url !== "/resource") {
    res.writeHead(404);
    res.end();
    return;
  }
  res.writeHead(200, {"Content-Length": "2"});
  res.end("ok");
});
server.on("clientError", (error, socket) => {
  if (error.code === "HPE_HEADER_OVERFLOW") {
    socket.end(
      "HTTP/1.1 431 Request Header Fields Too Large\r\n" +
      "Connection: close\r\nContent-Length: 0\r\n\r\n"
    );
  } else {
    socket.destroy();
  }
});
server.listen(port, "127.0.0.1");
"""


def _version(command: str) -> str:
    try:
        result = subprocess.run(
            [command, "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return f"unavailable: {exc}"
    text = (result.stdout or result.stderr).strip().splitlines()
    return text[0] if text else f"exit={result.returncode}"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind((HOST, 0))
        return int(server.getsockname()[1])


def _wait_ready(port: int, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() < deadline:
        try:
            result = _probe(port, 0)
            if result["status"] == 200:
                return
            last_error = str(result)
        except OSError as exc:
            last_error = str(exc)
        time.sleep(0.05)
    raise RuntimeError(f"server did not become ready: {last_error}")


def _probe(port: int, payload_bytes: int) -> dict[str, object]:
    value = b"A" * payload_bytes
    line = HEADER_NAME.encode("ascii") + b": " + value + b"\r\n"
    request = (
        b"GET /resource HTTP/1.1\r\n"
        b"Host: localhost\r\n" + line + b"Connection: close\r\n\r\n"
    )
    header_block = request.split(b"\r\n", 1)[1]
    response = b""
    try:
        with socket.create_connection((HOST, port), timeout=5) as client:
            client.sendall(request)
            while len(response) < 4096:
                chunk = client.recv(4096)
                if not chunk:
                    break
                response += chunk
    except OSError as exc:
        return {
            "status": 0,
            "header_line_bytes": len(line),
            "header_block_bytes": len(header_block),
            "response_line": "",
            "response_sha256": hashlib.sha256(response).hexdigest(),
            "error": str(exc),
        }
    first_line = response.split(b"\r\n", 1)[0]
    try:
        status = int(first_line.split(b" ", 2)[1])
    except (IndexError, ValueError):
        status = 0
    return {
        "status": status,
        "header_line_bytes": len(line),
        "header_block_bytes": len(header_block),
        "response_line": first_line.decode("latin-1", errors="replace"),
        "response_sha256": hashlib.sha256(response).hexdigest(),
        "error": "",
    }


def _is_failure(result: dict[str, object]) -> bool:
    status = int(result["status"])
    return status in FAILURE_CODES or status == 0


def find_failure(
    probe: Callable[[int], dict[str, object]], max_probe_bytes: int
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    """Return (last success, first failure) using exponential + binary search."""

    last_success: dict[str, object] | None = None
    last_success_payload = 0
    candidate = 0
    result = probe(candidate)
    if _is_failure(result):
        return None, result
    last_success = result
    candidate = 1
    while candidate <= max_probe_bytes:
        result = probe(candidate)
        if _is_failure(result):
            low_payload = last_success_payload
            high_payload = candidate
            first_failure = result
            while high_payload - low_payload > 1:
                middle_payload = (low_payload + high_payload) // 2
                middle = probe(middle_payload)
                if _is_failure(middle):
                    high_payload = middle_payload
                    first_failure = middle
                else:
                    last_success = middle
                    last_success_payload = middle_payload
                    low_payload = middle_payload
            return last_success, first_failure
        last_success = result
        last_success_payload = candidate
        candidate *= 2
    return last_success, None


def _config_limit(runtime: str) -> tuple[int | str, str]:
    if runtime == "FastAPI/Uvicorn":
        import h11
        import uvicorn
        from h11._connection import DEFAULT_MAX_INCOMPLETE_EVENT_SIZE

        configured = uvicorn.Config("unused:app").h11_max_incomplete_event_size
        if configured is None:
            configured = DEFAULT_MAX_INCOMPLETE_EVENT_SIZE
            source = (
                f"uvicorn {uvicorn.__version__} Config(None) -> "
                f"h11 {h11.__version__} default"
            )
        else:
            source = (
                f"uvicorn {uvicorn.__version__} Config.h11_max_incomplete_event_size"
            )
        return int(configured), source
    if runtime == "Node.js http":
        result = subprocess.run(
            ["node", "-e", "console.log(require('http').maxHeaderSize)"],
            capture_output=True,
            text=True,
            check=True,
        )
        return (
            int(result.stdout.strip()),
            "node http.maxHeaderSize runtime introspection",
        )
    if runtime == "Python http.server":
        import http.client

        return (
            int(http.client._MAXLINE),
            "Python http.client._MAXLINE runtime introspection",
        )
    return "", ""


def _runtime_version(runtime: str) -> str:
    if runtime == "FastAPI/Uvicorn":
        import fastapi
        import uvicorn

        return (
            f"uvicorn {uvicorn.__version__}; fastapi {fastapi.__version__}; "
            f"Python {sys.version.split()[0]}"
        )
    if runtime == "Node.js http":
        return _version("node")
    return f"Python {sys.version.split()[0]}"


def _runtime_specs() -> list[tuple[str, str, bool, str]]:
    return [
        (
            "FastAPI/Uvicorn",
            "runtime",
            importlib.util.find_spec("fastapi") is not None
            and importlib.util.find_spec("uvicorn") is not None,
            "python",
        ),
        ("Node.js http", "runtime", shutil.which("node") is not None, "node"),
        ("Python http.server", "runtime", True, "python"),
        ("Go net/http", "runtime", shutil.which("go") is not None, "go"),
        ("Nginx", "proxy", shutil.which("nginx") is not None, "nginx"),
        ("Apache httpd", "proxy", shutil.which("httpd") is not None, "httpd"),
        ("HAProxy", "proxy", shutil.which("haproxy") is not None, "haproxy"),
        ("Envoy", "proxy", shutil.which("envoy") is not None, "envoy"),
    ]


def _start_process(
    runtime: str, repo_root: Path, temp_dir: Path, port: int
) -> tuple[subprocess.Popen[str], str]:
    if runtime == "FastAPI/Uvicorn":
        app_path = temp_dir / "p1_fastapi_server.py"
        app_path.write_text(FASTAPI_SERVER, encoding="utf-8", newline="\n")
        env = os.environ.copy()
        env["PYTHONPATH"] = str(temp_dir) + os.pathsep + str(repo_root)
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "p1_fastapi_server:app",
                "--host",
                HOST,
                "--port",
                str(port),
                "--log-level",
                "error",
            ],
            cwd=repo_root,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return process, "python -m uvicorn p1_fastapi_server:app"
    if runtime == "Node.js http":
        script = temp_dir / "p1_node_server.js"
        script.write_text(NODE_SERVER, encoding="utf-8", newline="\n")
        process = subprocess.Popen(
            ["node", str(script), str(port)],
            cwd=repo_root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return process, "node p1_node_server.js (runtime default)"
    script = temp_dir / "p1_python_server.py"
    script.write_text(PYTHON_SERVER, encoding="utf-8", newline="\n")
    process = subprocess.Popen(
        [sys.executable, str(script), str(port)],
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    return process, "python p1_python_server.py"


def _stop_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def _not_run(runtime: str, kind: str, reason: str, max_probe: int) -> dict[str, object]:
    return {
        "runtime": runtime,
        "kind": kind,
        "status": "not_run",
        "runtime_version": "",
        "configuration_limit_bytes": "",
        "configuration_limit_source": "",
        "configuration_status": "not_run",
        "header_name": HEADER_NAME,
        "probe_method": "exponential+binary-search",
        "max_probe_bytes": max_probe,
        **{
            field: ""
            for field in FIELDNAMES
            if field
            not in {
                "runtime",
                "kind",
                "status",
                "runtime_version",
                "configuration_limit_bytes",
                "configuration_limit_source",
                "configuration_status",
                "header_name",
                "probe_method",
                "max_probe_bytes",
                "reason",
            }
        },
        "reason": reason,
    }


def _measure_runtime(
    runtime: str, kind: str, repo_root: Path, max_probe: int
) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="x402-p1-runtime-") as temp:
        temp_dir = Path(temp)
        port = _free_port()
        process, command = _start_process(runtime, repo_root, temp_dir, port)
        try:
            _wait_ready(port)
            last_success, first_failure = find_failure(
                lambda payload: _probe(port, payload), max_probe
            )
        finally:
            _stop_process(process)
    configured, config_source = _config_limit(runtime)
    if first_failure is None:
        return {
            "runtime": runtime,
            "kind": kind,
            "status": "measured_no_failure",
            "runtime_version": _runtime_version(runtime),
            "configuration_limit_bytes": configured,
            "configuration_limit_source": config_source,
            "configuration_status": "configuration",
            "header_name": HEADER_NAME,
            "probe_method": "exponential+binary-search",
            "max_probe_bytes": max_probe,
            "last_success_header_line_bytes": (
                last_success["header_line_bytes"] if last_success else ""
            ),
            "last_success_header_block_bytes": (
                last_success["header_block_bytes"] if last_success else ""
            ),
            "actual_failure_start_bytes": "",
            "actual_failure_header_line_bytes": "",
            "actual_failure_status_code": "",
            "actual_failure_response_line": "",
            "actual_failure_response_sha256": "",
            "failure_capture_status": "not_observed",
            "server_command": command,
            "reason": "no 400/413/431 or connection failure within max_probe_bytes",
        }
    status_code = int(first_failure["status"])
    return {
        "runtime": runtime,
        "kind": kind,
        "status": "measured",
        "runtime_version": _runtime_version(runtime),
        "configuration_limit_bytes": configured,
        "configuration_limit_source": config_source,
        "configuration_status": "configuration",
        "header_name": HEADER_NAME,
        "probe_method": "exponential+binary-search",
        "max_probe_bytes": max_probe,
        "last_success_header_line_bytes": (
            last_success["header_line_bytes"] if last_success else ""
        ),
        "last_success_header_block_bytes": (
            last_success["header_block_bytes"] if last_success else ""
        ),
        "actual_failure_start_bytes": first_failure["header_block_bytes"],
        "actual_failure_header_line_bytes": first_failure["header_line_bytes"],
        "actual_failure_status_code": status_code,
        "actual_failure_response_line": first_failure["response_line"],
        "actual_failure_response_sha256": first_failure["response_sha256"],
        "failure_capture_status": (
            "captured_http_error"
            if status_code in FAILURE_CODES
            else "connection_error"
        ),
        "server_command": command,
        "reason": first_failure["error"],
    }


def run(repo_root: Path, output: Path, max_probe: int) -> list[dict[str, object]]:
    if max_probe < 1:
        raise ValueError("--max-probe-bytes must be positive")
    commit, dirty_before = p1_git_state(repo_root)
    rows: list[dict[str, object]] = []
    for runtime, kind, available, command in _runtime_specs():
        if not available:
            rows.append(
                _not_run(
                    runtime,
                    kind,
                    f"runtime executable/module unavailable: {command}",
                    max_probe,
                )
            )
            continue
        try:
            rows.append(_measure_runtime(runtime, kind, repo_root, max_probe))
        except Exception as exc:  # preserve the failed runtime as not_run evidence
            rows.append(
                _not_run(runtime, kind, f"startup/probe failed: {exc}", max_probe)
            )
    write_csv(output, FIELDNAMES, rows)
    append_p1_manifest(
        repo_root,
        {
            "run_id": f"p1-proxy-matrix-max{max_probe}",
            "experiment": "multi_proxy_matrix",
            "backend": "local-runtime-processes",
            "params": {"max_probe_bytes": max_probe, "header_name": HEADER_NAME},
            "artifact": str(output.relative_to(repo_root)),
        },
        commit=commit,
        dirty_before=dirty_before,
    )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-probe-bytes", type=int, default=DEFAULT_MAX_PROBE_BYTES)
    parser.add_argument(
        "--out", type=Path, default=Path("paper/artifacts/multi_proxy_matrix.csv")
    )
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = args.out if args.out.is_absolute() else repo_root / args.out
    for row in run(repo_root, output.resolve(), args.max_probe_bytes):
        print(row["runtime"], row["status"], row["actual_failure_status_code"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

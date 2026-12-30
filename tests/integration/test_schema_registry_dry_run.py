from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _build_min_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/kafka/compatibility_policy.yml",
        """
topics:
  - topic: test.topic.v1
    subject: test.topic.v1-value
    compatibility_mode: BACKWARD
    sensitive: false
    owner_domain: core
""".strip(),
    )
    _write(
        repo / "contracts/kafka/schemas/test.topic.v1/v1/schema.json",
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object"}',
    )
    return repo


class _CompatibleHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"is_compatible": true}')

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


class _IncompatibleHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"is_compatible": false}')

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def _run_server(handler_cls: type[BaseHTTPRequestHandler]) -> tuple[HTTPServer, threading.Thread]:
    server = HTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


@pytest.mark.integration
def test_schema_registry_dry_run_passes_with_compatible_response(tmp_path: Path) -> None:
    repo = _build_min_repo(tmp_path)
    script = Path(__file__).resolve().parents[2] / "scripts/schema_register_dry_run.py"
    server, thread = _run_server(_CompatibleHandler)
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--repo-root", str(repo), "--registry-url", url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        payload = json.loads(proc.stdout)
        assert payload["failed"] is False
    finally:
        server.shutdown()
        thread.join(timeout=2)


@pytest.mark.integration
def test_schema_registry_dry_run_fails_on_incompatible_response(tmp_path: Path) -> None:
    repo = _build_min_repo(tmp_path)
    script = Path(__file__).resolve().parents[2] / "scripts/schema_register_dry_run.py"
    server, thread = _run_server(_IncompatibleHandler)
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--repo-root", str(repo), "--registry-url", url],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 1
        payload = json.loads(proc.stdout)
        assert payload["failed"] is True
    finally:
        server.shutdown()
        thread.join(timeout=2)


@pytest.mark.integration
def test_registry_refuses_redirect_without_sending_schema_to_other_endpoint(tmp_path: Path) -> None:
    requests_seen = []

    class RedirectHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            requests_seen.append(self.path)
            self.send_response(307)
            self.send_header("Location", "/must-not-follow")
            self.end_headers()

        def log_message(self, format: str, *args) -> None:  # noqa: A003
            return

    repo = _build_min_repo(tmp_path)
    script = Path(__file__).resolve().parents[2] / "scripts/schema_register_dry_run.py"
    server, thread = _run_server(RedirectHandler)
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--repo-root", str(repo),
             "--registry-url", f"http://127.0.0.1:{server.server_port}"],
            capture_output=True, text=True, check=False,
        )
        assert proc.returncode == 1
        assert "registry_redirect_refused" in proc.stdout
        assert len(requests_seen) == 1
        assert "must-not-follow" not in requests_seen[0]
    finally:
        server.shutdown()
        thread.join(timeout=2)


def test_registry_rejects_non_loopback_plaintext_and_credentials() -> None:
    from scripts.schema_register_dry_run import _registry_request_once

    for url in ("http://remote.example:8081", "https://user:pass@remote.example", "file:///etc"):
        ok, detail = _registry_request_once(url, "subject", "{}", 1)
        assert not ok
        assert detail.startswith("invalid_registry_url")

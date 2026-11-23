"""Local HTTP API for Tonight lineup + optional Plex webhook (no auth)."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import urlparse

from .app_version import APP_VERSION
from .lineup import TonightLineup


class LineupApiServer:
    """Tiny ThreadingHTTPServer wrapper bound to host/port."""

    def __init__(
        self,
        get_lineup: Callable[[], TonightLineup],
        set_lineup: Callable[[TonightLineup], None],
        host: str = "127.0.0.1",
        port: int = 8765,
        on_plex_webhook: Callable[[dict], None] | None = None,
    ):
        self.get_lineup = get_lineup
        self.set_lineup = set_lineup
        self.on_plex_webhook = on_plex_webhook
        self.host = host
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> None:
        if self._httpd is not None:
            return
        api = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):  # noqa: A003
                return

            def _send(self, code: int, payload: dict | list | None = None):
                body = b"" if payload is None else json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def _read_body(self) -> bytes:
                length = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(length) if length else b""

            def _read_json(self) -> dict:
                raw = self._read_body()
                try:
                    data = json.loads(raw.decode("utf-8") or "{}")
                except json.JSONDecodeError as err:
                    raise ValueError("invalid JSON") from err
                if not isinstance(data, dict):
                    raise ValueError("JSON object required")
                return data

            def do_GET(self):  # noqa: N802
                path = urlparse(self.path).path.rstrip("/") or "/"
                if path == "/v1/health":
                    self._send(200, {"ok": True, "version": APP_VERSION})
                    return
                if path == "/v1/lineup":
                    self._send(200, api.get_lineup().to_dict())
                    return
                self._send(404, {"error": "not found"})

            def do_PUT(self):  # noqa: N802
                path = urlparse(self.path).path.rstrip("/") or "/"
                if path != "/v1/lineup":
                    self._send(404, {"error": "not found"})
                    return
                try:
                    data = self._read_json()
                    night = TonightLineup.from_dict(data)
                    if not night.movies and data.get("movies") == []:
                        night = TonightLineup(movies=[])
                    api.set_lineup(night)
                    self._send(200, night.to_dict())
                except ValueError as err:
                    self._send(400, {"error": str(err)})

            def do_POST(self):  # noqa: N802
                path = urlparse(self.path).path.rstrip("/") or "/"
                if path != "/v1/plex/webhook":
                    self._send(404, {"error": "not found"})
                    return
                from . import plex

                raw = self._read_body()
                try:
                    payload = plex.parse_webhook_body(self.headers.get("Content-Type"), raw)
                except plex.PlexError as err:
                    self._send(400, {"error": str(err)})
                    return
                if api.on_plex_webhook is not None:
                    try:
                        api.on_plex_webhook(payload)
                    except Exception as err:  # noqa: BLE001 - surface to caller
                        self._send(500, {"error": str(err)})
                        return
                self._send(
                    200,
                    {
                        "ok": True,
                        "event": payload.get("event"),
                        "start": plex.webhook_requests_start(payload),
                    },
                )

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, name="ScreenCueLineupApi", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._httpd is None:
            return
        self._httpd.shutdown()
        self._httpd.server_close()
        self._httpd = None
        self._thread = None

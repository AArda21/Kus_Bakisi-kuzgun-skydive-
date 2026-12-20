"""Modern web arayüzü: yerel küçük sunucu + Edge/Chrome "uygulama penceresi".

Ek kurulum yok (yalnızca standart kütüphane). Sunucu yalnızca 127.0.0.1'e bağlanır ve her istek,
her çalıştırmada rastgele üretilen bir jetonu yol içinde taşımak zorundadır; başka sitelerin
(CSRF) ya da başka yerel programların komut göndermesi böylece engellenir.
"""
from __future__ import annotations

import json
import os
import queue
import secrets
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

HTML = Path(__file__).with_name("web") / "index.html"
STATES = {"idle", "listening", "working", "confirm", "error"}


def find_browser() -> str | None:
    """Windows'ta Edge (her zaman kurulu), yoksa Chrome; Linux/macOS'ta bulunanı döndürür."""
    cands = []
    for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands += [Path(base) / "Microsoft/Edge/Application/msedge.exe", Path(base) / "Google/Chrome/Application/chrome.exe"]
    for c in cands:
        if c.exists():
            return str(c)
    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    return None


class WebOverlay:
    def __init__(self, on_submit: Callable[[str], None] | None = None, on_stop: Callable[[], None] | None = None,
                 on_confirm: Callable[[bool], None] | None = None, *, launch: bool = True):
        self.on_submit, self.on_stop, self.on_confirm = on_submit, on_stop, on_confirm
        self.token = secrets.token_urlsafe(16)
        self.launch = launch
        self._subs: list[queue.Queue] = []
        self._lock = threading.Lock()
        self._last: dict = {"state": "idle", "text": ""}
        self._done = threading.Event()
        self._server: ThreadingHTTPServer | None = None
        self.port = 0
        self._proc: subprocess.Popen | None = None

    # --- dışarıdan çağrılan (iş parçacığı güvenli) ---
    def set(self, state: str, text: str = "") -> None:
        if state not in STATES:
            state = "idle"
        self.publish({"state": state, "text": text})

    def publish(self, msg: dict) -> None:
        if "state" in msg:
            self._last = msg
        with self._lock:
            for q in self._subs:
                q.put(msg)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/{self.token}/"

    # --- sunucu ---
    def start_server(self) -> None:
        ov = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # sessiz
                pass

            def _ok(self) -> str | None:
                host = self.headers.get("Host", "")
                if host.split(":")[0] not in ("127.0.0.1", "localhost"):
                    self.send_error(403)
                    return None
                parts = self.path.split("?")[0].split("/")
                if len(parts) < 2 or not secrets.compare_digest(parts[1], ov.token):
                    self.send_error(403)
                    return None
                return "/".join(parts[2:])

            def do_GET(self):
                rest = self._ok()
                if rest is None:
                    return
                if rest == "":
                    body = HTML.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(body)
                elif rest == "events":
                    q: queue.Queue = queue.Queue()
                    with ov._lock:
                        ov._subs.append(q)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    try:
                        self.wfile.write(f"data: {json.dumps(ov._last)}\n\n".encode())
                        self.wfile.flush()
                        while not ov._done.is_set():
                            try:
                                m = q.get(timeout=15)
                                self.wfile.write(f"data: {json.dumps(m)}\n\n".encode())
                            except queue.Empty:
                                self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                    except (BrokenPipeError, ConnectionError, OSError):
                        pass
                    finally:
                        with ov._lock:
                            if q in ov._subs:
                                ov._subs.remove(q)
                else:
                    self.send_error(404)

            def do_POST(self):
                rest = self._ok()
                if rest is None:
                    return
                n = min(int(self.headers.get("Content-Length") or 0), 8192)
                try:
                    data = json.loads(self.rfile.read(n) or b"{}")
                except ValueError:
                    data = {}
                if rest == "submit":
                    text = str(data.get("text", "")).strip()[:2000]
                    if text and ov.on_submit:
                        ov.publish({"you": text})
                        ov.on_submit(text)
                elif rest == "stop" and ov.on_stop:
                    ov.on_stop()
                elif rest == "confirm" and ov.on_confirm:
                    ov.on_confirm(bool(data.get("ok")))
                elif rest == "bye":
                    if ov.on_stop:
                        ov.on_stop()
                    ov.close()
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self._server.daemon_threads = True
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def open_window(self) -> bool:
        exe = find_browser()
        if not exe:
            return False
        profile = tempfile.mkdtemp(prefix="kus-ui-")
        args = [exe, f"--app={self.url}", "--window-size=470,700", f"--user-data-dir={profile}",
                "--no-first-run", "--disable-extensions", "--disable-sync", "--no-default-browser-check"]
        try:
            self._proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return False
        return True

    def run(self) -> None:
        self.start_server()
        if self.launch and not self.open_window():
            self.close()
            raise ImportError("Tarayıcı bulunamadı")
        self._done.wait()

    def close(self) -> None:
        self._done.set()
        if self._server:
            threading.Thread(target=self._server.shutdown, daemon=True).start()
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except OSError:
                pass

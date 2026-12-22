"""Kuzgun AI'nin çağıracağı tek yüzey."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Callable

from .config import Settings, load_settings
from .executors import Dispatcher
from .executors.chrome import ChromeExecutor
from .executors.windows import WindowsExecutor
from .duzelt import Learned
from .profiles import Profiles
from .trace import Trace
from .pipeline import Confirm, Pipeline, RunReport
from .planner import PlanCache, Planner
from .providers import build_chain, build_vision_chain
from .vision import VisionFallback, default_screenshot
from .router import route
from .executors.native import NativeExecutor, WindowsBackend
from .workflows import Workflows
from .notes import Notes
from .bridge import ChromeOps, ProjectMemory, make_rewriter, run_relay
from .spotify import SpotifyAuth, SpotifyClient, SpotifyExecutor, TokenStore
from .state import StateWatcher
from .research import Researcher


class KusBakisi:
    """Tek asyncio döngüsü için Kuzgun istemcisi. Ayrıntılar docs/KUZGUN.md içinde."""

    def __init__(self, settings: Settings | None = None, on_event: Callable[[str, str], None] | None = None):
        self._started = False
        self._closed = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self.settings = settings or load_settings()
        self.chrome = ChromeExecutor(self.settings)
        self.windows = WindowsExecutor()
        self.watcher = StateWatcher(self.chrome.tabs, self.windows.windows)
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "KusBakisi"
        self._chain = build_chain(self.settings)
        planner = Planner(self._chain, PlanCache(base / "plans-v9.json"))
        vision = VisionFallback(build_vision_chain(self.settings), enabled=self.settings.vision_enabled)
        self.native = self._make_native()
        cid, port = self.settings.spotify_client_id, self.settings.spotify_port
        self.spotify = SpotifyExecutor(
            (lambda: SpotifyClient(SpotifyAuth(cid, f"http://127.0.0.1:{port}/callback", TokenStore(), port=port)))
            if cid else None)
        self.pipeline = Pipeline(route, planner, Dispatcher(self.chrome, self.windows, self.spotify, self.native), self.watcher, on_event,
                                 vision=vision, screenshot_fn=default_screenshot, workflows=Workflows(base / "isler.json"), notes=Notes(base / "notlar.json"),
                                 projects=ProjectMemory(base / "projeler.json"), relay_fn=self._relay, researcher=Researcher(self._chain),
                                 trace=None if os.environ.get("KUS_IZ") == "0" else Trace(base / "iz.jsonl"),
                                 profiles=Profiles(base / "profiller"), learned=Learned(base / "ogrenilen.json"))

    async def _relay(self, topic, context, rounds, stopped, emit):
        rewrite = make_rewriter(self._chain) or self._no_rewrite
        return await run_relay(ChromeOps(self.chrome), rewrite, topic, context, rounds, stopped, emit)

    @staticmethod
    async def _no_rewrite(*_a):
        return ""

    @staticmethod
    def _make_native():
        try:
            return NativeExecutor(WindowsBackend())
        except Exception:  # noqa: BLE001 - Windows dışı ya da pyautogui yok
            return None

    async def default_confirm(self, reason: str) -> bool:
        return False  # onay verecek bir arayüz yoksa riskli adım çalışmaz

    async def __aenter__(self) -> KusBakisi:
        await self.start()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    async def start(self) -> None:
        if self._started:
            return
        self._loop = asyncio.get_running_loop()
        self._closed = False
        try:
            await self.chrome.connect()
        except Exception:
            pass  # ilk komutta yeniden denenir
        await self.watcher.start()
        self._started = True

    async def handle_text(self, text: str, confirm: Confirm | None = None, *, read_only: bool = False) -> RunReport:
        """Son STT metnini işle. Onay geri çağrısı verilmezse riskli adım reddedilir."""
        self._loop = asyncio.get_running_loop()
        if self._closed:
            return RunReport(message="Önce start çağrılmalı.", status="failed")
        return await self.pipeline.handle_text(text, confirm or self.default_confirm, read_only=read_only)

    def stop(self) -> None:
        """Ses iş parçacığından da çağrılabilir."""
        if self._loop is None or not self._loop.is_running():
            return
        try:
            current = asyncio.get_running_loop()
        except RuntimeError:
            current = None
        if current is self._loop:
            self.pipeline.stop()
        else:
            self._loop.call_soon_threadsafe(self.pipeline.stop)

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._started = False
        await self.pipeline.cancel_and_wait()
        try:
            await self.watcher.stop()
        finally:
            await self.chrome.disconnect()

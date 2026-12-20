"""Kuzgun AI'nin çağıracağı tek yüzey."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from .config import Settings, load_settings
from .executors import Dispatcher
from .executors.chrome import ChromeExecutor
from .executors.windows import WindowsExecutor
from .pipeline import Confirm, Pipeline, RunReport
from .planner import PlanCache, Planner
from .providers import build_chain, build_vision_chain
from .vision import VisionFallback, default_screenshot
from .router import route
from .executors.native import NativeExecutor, WindowsBackend
from .spotify import SpotifyAuth, SpotifyClient, SpotifyExecutor, TokenStore
from .state import StateWatcher


class KusBakisi:
    def __init__(self, settings: Settings | None = None, on_event: Callable[[str, str], None] | None = None):
        self.settings = settings or load_settings()
        self.chrome = ChromeExecutor(self.settings)
        self.windows = WindowsExecutor()
        self.watcher = StateWatcher(self.chrome.tabs, self.windows.windows)
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "KusBakisi"
        planner = Planner(build_chain(self.settings), PlanCache(base / "plans.json"))
        vision = VisionFallback(build_vision_chain(self.settings), enabled=self.settings.vision_enabled)
        self.native = self._make_native()
        cid, port = self.settings.spotify_client_id, self.settings.spotify_port
        self.spotify = SpotifyExecutor(
            (lambda: SpotifyClient(SpotifyAuth(cid, f"http://127.0.0.1:{port}/callback", TokenStore(), port=port)))
            if cid else None)
        self.pipeline = Pipeline(route, planner, Dispatcher(self.chrome, self.windows, self.spotify, self.native), self.watcher, on_event,
                                 vision=vision, screenshot_fn=default_screenshot)

    @staticmethod
    def _make_native():
        try:
            return NativeExecutor(WindowsBackend())
        except Exception:  # noqa: BLE001 - Windows dışı ya da pyautogui yok
            return None

    async def default_confirm(self, reason: str) -> bool:
        return False  # onay verecek bir arayüz yoksa riskli adım çalışmaz

    async def start(self) -> None:
        try:
            await self.chrome.connect()
        except Exception:
            pass  # ilk komutta yeniden denenir
        await self.watcher.start()

    async def handle_text(self, text: str, confirm: Confirm | None = None) -> RunReport:
        return await self.pipeline.handle_text(text, confirm or self.default_confirm)

    def stop(self) -> None:
        self.pipeline.stop()

    async def close(self) -> None:
        await self.watcher.stop()

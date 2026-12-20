"""Ekran durumu: açık sekmeler ve pencereler."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

MAX_TABS_IN_SUMMARY = 15


@dataclass(frozen=True)
class TabInfo:
    title: str
    url: str
    active: bool = False


@dataclass(frozen=True)
class ScreenState:
    tabs: list[TabInfo] = field(default_factory=list)
    windows: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = []
        for t in self.tabs[:MAX_TABS_IN_SUMMARY]:
            lines.append(f"{'*' if t.active else '-'} sekme: {t.title} | {t.url}")
        if self.windows:
            lines.append("pencereler: " + "; ".join(self.windows[:10]))
        return "\n".join(lines) or "(ekran durumu bilinmiyor)"


class StateWatcher:
    """Sekme ve pencere durumunu arka planda günceller; snapshot() anında döner."""

    def __init__(self, tabs_source, windows_source, interval: float = 1.0, source_timeout: float = 2.0):
        self._tabs, self._wins = tabs_source, windows_source
        self._interval, self._timeout = interval, source_timeout
        self._state = ScreenState([], [])
        self._task: asyncio.Task | None = None

    def snapshot(self) -> ScreenState:
        return self._state

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self) -> None:
        while True:
            tabs, wins = self._state.tabs, self._state.windows
            try:
                tabs = await asyncio.wait_for(self._tabs(), self._timeout)
            except Exception:
                pass
            try:
                wins = await asyncio.wait_for(self._wins(), self._timeout)
            except Exception:
                pass
            self._state = ScreenState(tabs, wins)
            await asyncio.sleep(self._interval)

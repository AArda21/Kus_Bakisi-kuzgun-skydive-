"""Yürütücüler: komutları gerçekten çalıştırır."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..commands import Command


@dataclass(frozen=True)
class StepResult:
    ok: bool
    detail: str = ""
    observation: str = ""   # planlayıcıya geri verilen gözlem (read, list_controls)
    abort: bool = False      # acil durdurma (fare köşesi vb.)


class Executor(Protocol):
    async def run(self, cmd: Command) -> StepResult: ...


CHROME_VERBS = frozenset({"read", "open", "search", "click", "click_nth", "type", "switch_tab", "close_tab", "scroll"})
WINDOWS_VERBS = frozenset({"launch", "key", "wait"})


class Dispatcher:
    def __init__(self, chrome: Executor, windows: Executor, spotify: Executor | None = None):
        self.chrome, self.windows, self.spotify = chrome, windows, spotify

    async def run(self, cmd: Command) -> StepResult:
        if cmd.verb in CHROME_VERBS:
            return await self.chrome.run(cmd)
        if cmd.verb in WINDOWS_VERBS:
            return await self.windows.run(cmd)
        if cmd.verb == "spotify":
            if self.spotify is None:
                return StepResult(False, "Spotify ayarlı değil")
            return await self.spotify.run(cmd)
        if cmd.verb == "done":
            return StepResult(True)
        return StepResult(False, f"bilinmeyen komut: {cmd.verb}")

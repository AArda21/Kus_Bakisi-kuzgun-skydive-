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
    retryable: bool = True   # Hedef değişimi / sonucu belirsiz yan etkide False.


class Executor(Protocol):
    async def run(self, cmd: Command) -> StepResult: ...


CHROME_VERBS = frozenset({"yt_shorts", "swipe", "yt", "ask", "tab", "zoom", "social", "selection", "media", "nav", "read", "open", "search", "click", "click_nth", "type", "switch_tab", "close_tab", "scroll"})
WINDOWS_VERBS = frozenset({"launch", "key", "wait", "volume"})
NATIVE_VERBS = frozenset({"mouse_move", "click_at", "double_click_at", "right_click_at", "type_native",
                          "uia", "notepad_write", "window_move", "window_resize", "window_close",
                          "clipboard_set", "clipboard_paste", "hold", "click_name", "focus_window",
                          "list_controls", "submit_search", "drag", "wheel"})


class Dispatcher:
    def __init__(self, chrome: Executor, windows: Executor, spotify: Executor | None = None,
                 native: Executor | None = None):
        self.chrome, self.windows, self.spotify, self.native = chrome, windows, spotify, native

    async def run(self, cmd: Command) -> StepResult:
        if cmd.verb in CHROME_VERBS:
            return await self.chrome.run(cmd)
        if cmd.verb in WINDOWS_VERBS:
            return await self.windows.run(cmd)
        if cmd.verb in NATIVE_VERBS:
            if self.native is None:
                return StepResult(False, "fare/klavye kontrolü bu sistemde yok")
            return await self.native.run(cmd)
        if cmd.verb == "spotify":
            if self.spotify is None:
                return StepResult(False, "Spotify ayarlı değil")
            return await self.spotify.run(cmd)
        if cmd.verb == "done":
            return StepResult(True)
        return StepResult(False, f"bilinmeyen komut: {cmd.verb}")

    async def preflight(self, cmd: Command):
        """Onaydan önce ve sonra aynı hedefin seçili olduğunu kontrol et."""
        from ..safety import Decision
        executor = self.chrome if cmd.verb in CHROME_VERBS else self.native
        pre = getattr(executor, "preflight", None)
        if cmd.verb in NATIVE_VERBS | CHROME_VERBS | {"key"} and pre is not None:
            return await pre(cmd)
        return Decision("allow")

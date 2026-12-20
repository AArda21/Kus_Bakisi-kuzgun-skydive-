"""Windows yürütücüsü: uygulama açma, kısayol tuşları, bekleme, pencere listesi."""
from __future__ import annotations

import asyncio
import subprocess
import sys
from typing import Awaitable, Callable

from ..commands import Command
from ..safety import check
from . import StepResult

APP_TABLE = {"calc": "calc.exe", "notepad": "notepad.exe", "explorer": "explorer.exe", "chrome": "chrome",
             "settings": "ms-settings:", "paint": "mspaint.exe"}


def _default_launcher(exe: str) -> None:
    subprocess.Popen(f'start "" {exe}', shell=True)


def _default_keys(*keys: str) -> None:
    import pyautogui
    pyautogui.hotkey(*keys)


class WindowsExecutor:
    def __init__(self, launcher: Callable[[str], None] = _default_launcher,
                 keys: Callable[..., None] = _default_keys,
                 sleep: Callable[[float], Awaitable[None]] = asyncio.sleep):
        self._launcher, self._keys, self._sleep = launcher, keys, sleep

    async def run(self, cmd: Command) -> StepResult:
        try:
            if cmd.verb == "launch":
                exe = APP_TABLE.get(cmd.arg.lower().strip())
                if exe is None:
                    return StepResult(False, f"'{cmd.arg}' izinli uygulamalarda yok")
                await asyncio.to_thread(self._launcher, exe)
                return StepResult(True)
            if cmd.verb == "key":
                decision = check(cmd)
                if decision.action == "deny":
                    return StepResult(False, decision.reason, retryable=False)
                parts = tuple(p.strip().lower() for p in cmd.arg.split("+") if p.strip())
                if not parts:
                    return StepResult(False, "boş kısayol")
                await asyncio.to_thread(self._keys, *parts)
                return StepResult(True)
            if cmd.verb == "volume":
                decision = check(cmd)
                if decision.action != "allow":
                    return StepResult(False, decision.reason, retryable=False)
                kind, _, num = cmd.arg.partition(" ")
                if kind == "mute":
                    seq = ["volumemute"]
                elif kind == "set":  # önce en dibe, sonra yukarı (her tuş ~%2)
                    seq = ["volumedown"] * 50 + ["volumeup"] * (int(num) // 2)
                else:
                    seq = [f"volume{kind}"] * int(num)
                for k in seq:
                    await asyncio.to_thread(self._keys, k)
                return StepResult(True)
            if cmd.verb == "wait":
                await self._sleep(float(cmd.arg))
                return StepResult(True)
        except Exception as e:
            return StepResult(False, str(e)[:200])
        return StepResult(False, f"Windows bu komutu yapamaz: {cmd.verb}")

    async def windows(self) -> list[str]:
        if sys.platform != "win32":
            return []
        return await asyncio.to_thread(_enum_windows)


def _enum_windows() -> list[str]:
    import ctypes
    user32 = ctypes.windll.user32
    titles: list[str] = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                titles.append(buf.value)
        return True

    user32.EnumWindows(proc(cb), 0)
    return titles

"""Fare ve klavye: Windows'ta gerçek fare/klavye; UI Automation ile isimle bulma.

Backend soyutlaması test edilebilirlik içindir; WindowsBackend yalnızca Windows'ta çalışır ve sahte nesnelerle
test edilemeyen kısımdır (bkz. README'deki elle doğrulama adımları).
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Protocol

from ..commands import Command
from ..safety import Decision, check, is_risky_name
from . import NATIVE_VERBS, StepResult

COORD_VERBS = frozenset({"mouse_move", "click_at", "double_click_at", "right_click_at"})


class FailSafeAbort(Exception):
    """Fare ekran köşesine götürüldü: her şeyi durdur."""


@dataclass(frozen=True)
class ElementInfo:
    name: str = ""
    is_password: bool = False
    control_type: str = ""


class Backend(Protocol):
    def key_down(self, key: str) -> None: ...
    def key_up(self, key: str) -> None: ...
    def screen_size(self) -> tuple[int, int]: ...
    def position(self) -> tuple[int, int]: ...
    def move(self, x: int, y: int, duration: float) -> None: ...
    def click(self, button: str, clicks: int) -> None: ...
    def write(self, text: str) -> None: ...
    def element_at(self, x: int, y: int) -> ElementInfo | None: ...
    def focused_element(self) -> ElementInfo | None: ...
    def find_control(self, name: str) -> tuple[int, int] | None: ...
    def focus_window(self, part: str) -> bool: ...
    def drag(self, x1: int, y1: int, x2: int, y2: int, duration: float) -> None: ...
    def wheel(self, clicks: int) -> None: ...
    def list_controls(self) -> list[str]: ...


TEXT_CONTROL_TYPES = frozenset({"edit", "combobox", "50004", "50003"})  # UIA: Edit=50004, ComboBox=50003


def move_duration(distance: float) -> float:
    return min(0.4, 0.05 + max(0.0, distance) / 4000)


class NativeExecutor:
    def __init__(self, backend: Backend):
        self.b = backend

    def monitors(self):
        if hasattr(self.b, "monitors"):
            return self.b.monitors()
        return [(0, 0, *self.b.screen_size())]

    def at_corner(self) -> bool:
        x, y = self.b.position()
        return any(x in (l, r - 1) and y in (t, b - 1) for l, t, r, b in self.monitors())

    def _point(self, arg: str) -> tuple[int, int] | None:
        """'here' ya da 'x y'; ekran dışı/bozuk ise None."""
        if arg.strip() == "here":
            return self.b.position()
        parts = arg.split()
        if len(parts) != 2:
            return None
        try:
            x, y = int(parts[0]), int(parts[1])
        except ValueError:
            return None
        w, h = self.b.screen_size()
        return (x, y) if 0 <= x < w and 0 <= y < h else None

    def _go(self, x: int, y: int) -> None:
        px, py = self.b.position()
        self.b.move(x, y, move_duration(((x - px) ** 2 + (y - py) ** 2) ** 0.5))

    def _run_sync(self, cmd: Command) -> StepResult:
        v, arg = cmd.verb, cmd.arg
        if v in COORD_VERBS:
            pt = self._point(arg)
            if pt is None:
                return StepResult(False, f"geçersiz ya da ekran dışı koordinat: {arg}")
            if arg.strip() != "here":
                self._go(*pt)
            if v == "click_at":
                self.b.click("left", 1)
            elif v == "double_click_at":
                self.b.click("left", 2)
            elif v == "right_click_at":
                self.b.click("right", 1)
            return StepResult(True)
        if v == "drag":
            parts = arg.split()
            if len(parts) != 4 or not all(p.lstrip("-").isdigit() for p in parts):
                return StepResult(False, f"geçersiz sürükleme: {arg}")
            p1, p2 = self._point(" ".join(parts[:2])), self._point(" ".join(parts[2:]))
            if p1 is None or p2 is None:
                return StepResult(False, f"ekran dışı koordinat: {arg}")
            self._go(*p1)
            self.b.drag(*p1, *p2, move_duration(((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5) + 0.1)
            return StepResult(True)
        if v == "wheel":
            parts = arg.split()
            if not parts or parts[0] not in ("up", "down") or len(parts) > 2:
                return StepResult(False, f"geçersiz kaydırma: {arg}")
            n = int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 3
            self.b.wheel(n if parts[0] == "up" else -n)
            return StepResult(True)
        if v == "type_native":
            self.b.write(arg)
            return StepResult(True)
        if v == "click_name":
            pt = self.b.find_control(arg)
            if pt is None:
                return StepResult(False, f"'{arg}' bulunamadı")
            self._go(*pt)
            self.b.click("left", 1)
            return StepResult(True)
        if v == "focus_window":
            ok = self.b.focus_window(arg)
            return StepResult(ok, "" if ok else f"'{arg}' penceresi bulunamadı")
        if v == "list_controls":
            lines = self.b.list_controls()[:40]
            text = "Ekrandaki öğeler:\n" + "\n".join(f"- {l}" for l in lines)
            return StepResult(True, f"{len(lines)} öğe", observation=text)
        return StepResult(False, f"bilinmeyen komut: {v}")

    async def run(self, cmd: Command) -> StepResult:
        try:
            if self.at_corner():
                raise FailSafeAbort()
            decision = check(cmd)
            if decision.action == "deny":
                return StepResult(False, decision.reason)
            if cmd.verb == "hold":
                key, seconds = cmd.arg.split()
                try:
                    self.b.key_down(key)
                    async with asyncio.timeout(float(seconds)):
                        while True:
                            await asyncio.sleep(.04)
                            if self.at_corner():
                                raise FailSafeAbort()
                except TimeoutError:
                    return StepResult(True)
                finally:
                    self.b.key_up(key)
            return await asyncio.to_thread(self._run_sync, cmd)
        except FailSafeAbort:
            return StepResult(False, "acil durdurma (fare köşeye gitti)", abort=True)
        except Exception as e:  # noqa: BLE001 - pyautogui.FailSafeException vb.
            if type(e).__name__ == "FailSafeException":
                return StepResult(False, "acil durdurma (fare köşeye gitti)", abort=True)
            return StepResult(False, f"{type(e).__name__}: {e}")

    async def preflight(self, cmd: Command) -> Decision:
        """Çalıştırmadan önce gerçek ekran durumuna bakan ek güvenlik kontrolü."""
        v = cmd.verb
        try:
            if v == "type_native":
                el = await asyncio.to_thread(self.b.focused_element)
                if el is None:
                    return Decision("confirm", "yazılacak alan okunamadı (parola alanı olabilir)")
                if el.is_password:
                    return Decision("deny", "parola alanına yazılmaz")
                if el.control_type.strip().lower() not in TEXT_CONTROL_TYPES:
                    return Decision("confirm", "yazılacak alan türü belirsiz (parola kutusu olabilir)")
            elif v == "drag":
                parts = cmd.arg.split()
                if len(parts) == 4:
                    for pt in (self._point(" ".join(parts[:2])), self._point(" ".join(parts[2:]))):
                        el = await asyncio.to_thread(self.b.element_at, *pt) if pt else None
                        if el is not None and is_risky_name(el.name):
                            return Decision("confirm", f"'{el.name}' üzerine/üzerinden sürükleme geri alınamayabilir")
            elif v in ("click_at", "double_click_at", "right_click_at", "click_name"):
                if v == "click_name":
                    pt = await asyncio.to_thread(self.b.find_control, cmd.arg)
                else:
                    pt = self._point(cmd.arg)
                if pt is not None:
                    el = await asyncio.to_thread(self.b.element_at, *pt)
                    if el is not None and is_risky_name(el.name):
                        return Decision("confirm", f"'{el.name}' geri alınamayan bir işlem olabilir")
        except FailSafeAbort:
            return Decision("deny", "acil durdurma")
        except Exception:  # noqa: BLE001 - okunamadıysa körlemesine devam etme
            if v == "type_native":
                return Decision("confirm", "yazılacak alan okunamadı")
        return Decision("allow")


class WindowsBackend:
    """pyautogui + pywinauto(UIA) + ctypes SendInput. Yalnızca Windows; sahte nesneyle test edilemez."""

    def __init__(self):
        import ctypes
        import pyautogui
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # ekran görüntüsü ve fare aynı piksel uzayında olsun
        except Exception:  # noqa: BLE001
            pass
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.02
        self.pg = pyautogui

    def key_down(self, key):
        import keyboard
        keyboard.press(key)

    def key_up(self, key):
        import keyboard
        keyboard.release(key)

    def screen_size(self):
        s = self.pg.size()
        return (int(s.width), int(s.height))

    def position(self):
        p = self.pg.position()
        return (int(p.x), int(p.y))

    def move(self, x, y, duration):
        self.pg.moveTo(x, y, duration=duration)

    def click(self, button, clicks):
        self.pg.click(button=button, clicks=clicks)

    def drag(self, x1, y1, x2, y2, duration):
        self.pg.moveTo(x1, y1)
        self.pg.dragTo(x2, y2, duration=duration, button="left")

    def wheel(self, clicks):
        self.pg.scroll(clicks * 120)

    def write(self, text):
        import ctypes
        from ctypes import wintypes

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]
            _anonymous_ = ("u",)
            _fields_ = [("type", wintypes.DWORD), ("u", _U)]

        UNICODE, KEYUP = 0x0004, 0x0002
        for ch in text:
            for unit in (ch.encode("utf-16-le")[i:i + 2] for i in range(0, len(ch.encode("utf-16-le")), 2)):
                code = int.from_bytes(unit, "little")
                for flags in (UNICODE, UNICODE | KEYUP):
                    inp = INPUT(type=1, ki=KEYBDINPUT(0, code, flags, 0, None))
                    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def _el(self, e) -> ElementInfo:
        return ElementInfo(str(e.CurrentName or ""), bool(e.CurrentIsPassword), str(e.CurrentControlType))

    def element_at(self, x, y):
        from ctypes import wintypes
        from pywinauto.uia_defines import IUIA
        e = IUIA().iuia.ElementFromPoint(wintypes.POINT(x, y))
        return self._el(e) if e else None

    def focused_element(self):
        from pywinauto.uia_defines import IUIA
        e = IUIA().iuia.GetFocusedElement()
        return self._el(e) if e else None

    def _foreground(self):
        import ctypes
        from pywinauto import Desktop
        return Desktop(backend="uia").window(handle=ctypes.windll.user32.GetForegroundWindow())

    def find_control(self, name):
        from .. import textnorm
        want = textnorm.tr_lower(name).strip()
        for c in self._foreground().descendants():
            try:
                label = textnorm.tr_lower(c.window_text() or "")
                r = c.rectangle()
                if label and want in label and r.width() > 0 and r.height() > 0 and c.is_visible():
                    return ((r.left + r.right) // 2, (r.top + r.bottom) // 2)
            except Exception:  # noqa: BLE001
                continue
        return None

    def focus_window(self, part):
        from pywinauto import Desktop
        from .. import textnorm
        want = textnorm.tr_lower(part).strip()
        for w in Desktop(backend="uia").windows():
            try:
                if want in textnorm.tr_lower(w.window_text() or ""):
                    w.set_focus()
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False

    def list_controls(self):
        out = []
        for c in self._foreground().descendants():
            try:
                label = (c.window_text() or "").strip()
                if label and c.is_visible():
                    out.append(f"{c.element_info.control_type} | {label[:60]}")
            except Exception:  # noqa: BLE001
                continue
            if len(out) >= 40:
                break
        return out

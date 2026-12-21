"""Fare ve klavye: Windows'ta gerçek fare/klavye; UI Automation ile isimle bulma.

Backend soyutlaması test edilebilirlik içindir; WindowsBackend yalnızca Windows'ta çalışır ve sahte nesnelerle
test edilemeyen kısımdır (bkz. README'deki elle doğrulama adımları).
"""
from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass
from typing import Protocol

from ..commands import Command
from ..shortcuts import matches, same_app
from ..safety import Decision, check, is_risky_name, secret_reason
from . import StepResult
from .desktop import (FailSafeAbort, cancel_flag, change_window, checkpoint, in_corner,
                      init_dpi, monitors, physical_pixels)

COORD_VERBS = frozenset({"mouse_move", "click_at", "double_click_at", "right_click_at"})


@dataclass(frozen=True)
class ElementInfo:
    name: str = ""
    is_password: bool = False
    control_type: str = ""
    identity: tuple = ()


class Backend(Protocol):
    def shortcut(self, hwnd: int, action: str) -> bool: ...
    def window(self, handle: int, op: str, *args: int) -> None: ...
    def window_info(self) -> tuple[int, str, str]: ...
    def clipboard_info(self) -> tuple[int, str]: ...
    def clipboard_read(self) -> str: ...
    def clipboard_set(self, text: str) -> None: ...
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


_MANAGERS = ("keepass", "bitwarden", "1password", "lastpass", "dashlane", "proton pass", "nordpass",
             "password manager", "parola yöneticisi", "şifre yöneticisi", "parolalar", "passwords")


def is_manager(name: str) -> bool:
    return any(m in name.casefold() for m in _MANAGERS)


_BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe"}
_SEARCH_NAMES = {"ara", "arama", "arama yap", "arama kutusu", "arama çubuğu", "search", "search box", "google'da ara", "google'da arayın",
                 "youtube'da ara", "search youtube", "search google", "vikipedi içinde ara", "search wikipedia"}


def search_box(el: ElementInfo | None, window: tuple, text: str) -> bool:
    """Enter'ın yalnızca arama başlattığı kutu mu? Tarayıcıda, adı birebir listede. Şüphede False: Enter onay ister."""
    from ..textnorm import tr_lower
    if not editable(el) or str(window[2]).lower() not in _BROWSERS or text.lstrip()[:1] in {"/", ">"}:
        return False
    return " ".join(tr_lower(el.name).split()).replace("’", "'") in _SEARCH_NAMES


def editable(el: ElementInfo | None) -> bool:
    return bool(el and not el.is_password and not secret_reason(el.name)
                and el.control_type.strip().lower() in TEXT_CONTROL_TYPES)


class NativeExecutor:
    def __init__(self, backend: Backend):
        self.b = backend
        self._approved_clipboard = None
        self._window = None
        self._shortcut = None
        self._submit = None
        self._typed = None       # son yazılan kutunun kimliği (submit_search için)
        self._pointer = None

    def choice_state(self, name: str):
        """"Hangisi?" sorusu anındaki pencere ve adaylar; cevap geldiğinde aynı mı diye karşılaştırılır."""
        try:
            return self.b.window_info()[0], self.b.resolve(name).options
        except Exception:  # noqa: BLE001
            return None

    def foreground_app(self) -> str:
        """Ön plandaki uygulamanın exe adı (küçük harf); bilinmiyorsa ''."""
        try:
            return (self.b.window_info()[2] or "").lower()
        except Exception:  # noqa: BLE001
            return ""

    async def _wait_app(self, action):
        deadline = time.monotonic() + 3
        while True:
            window = await asyncio.to_thread(self.b.window_info)
            if same_app(action, window):
                return window
            if time.monotonic() >= deadline:
                return None
            await asyncio.sleep(.08)

    def _run_shortcut(self, cmd):
        action = "notepad.editor" if cmd.verb == "notepad_write" else cmd.arg
        win = self.b.window_info()
        pending, self._shortcut = self._shortcut, None
        if not same_app(action, win) or (pending and pending != (action, win)):
            return StepResult(False, "beklenen pencere önde değil")
        if not self.b.shortcut(win[0], action):
            return StepResult(False, "uygulamada hedef bulunamadı")
        if cmd.verb == "notepad_write":
            field = self.b.focused_element()
            if (not field or field.is_password or secret_reason(field.name)
                    or field.control_type.lower() not in {"document", "edit", "50030", "50004"}
                    or self.b.window_info() != win):
                return StepResult(False, "Not Defteri odağı doğrulanamadı")
            checkpoint()
            self.b.write(cmd.arg)
        return StepResult(True)

    def _clipboard(self, cmd: Command) -> tuple[Decision, str]:
        window = self.b.window_info()
        el = self.b.focused_element()
        if not window[0] or is_manager(" ".join(window[1:])) or (el and (el.is_password or secret_reason(el.name))):
            return Decision("deny", "korumalı pencerede pano kullanılamaz"), ""
        if cmd.verb == "clipboard_set":
            if secret_reason(cmd.arg):
                return check(cmd), ""
            return Decision("confirm", "pano değişecek", window), cmd.arg
        if not editable(el):
            return Decision("deny", "yazma hedefi güvenli değil"), ""
        seq, owner = self.b.clipboard_info()
        if not seq or not owner or is_manager(owner):
            return Decision("deny", "pano kaynağı güvenli değil"), ""
        text = self.b.clipboard_read()
        if not text or len(text) > 4096 or secret_reason(text) or self.b.clipboard_info() != (seq, owner):
            return Decision("deny", "pano boş, değişti veya hassas bilgi içeriyor"), ""
        return Decision("confirm", "pano yapıştırılacak", (window, el, seq, owner)), text

    def monitors(self):
        if hasattr(self.b, "monitors"):
            return self.b.monitors()
        return [(0, 0, *self.b.screen_size())]

    def at_corner(self) -> bool:
        return in_corner(self.b.position(), self.monitors())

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
        return (x, y) if any(l <= x < r and t <= y < b for l, t, r, b in self.monitors()) else None

    def _target(self, cmd):
        if cmd.verb == "click_name":
            points = [self.b.find_control(cmd.arg)]
        elif cmd.verb == "drag":
            args = cmd.arg.split()
            points = [self._point(" ".join(args[:2])), self._point(" ".join(args[2:]))]
        else:
            points = [self._point(cmd.arg)]
        window = self.b.window_info() if hasattr(self.b, "window_info") else None
        return window, tuple((pt, self.b.element_at(*pt) if pt else None) for pt in points)

    def _changed(self, cmd: Command, expected: tuple[int, int]) -> bool:
        approved, self._pointer = self._pointer, None
        changed = approved is not None and (approved[0] != cmd or approved[1] != self._target(cmd))
        # UIA sorgusu sırasında imleç de taşınabilir. Son konum amaçlanan pikselle aynı olmalı.
        actual = self.b.position()
        if in_corner(actual, self.monitors()):
            raise FailSafeAbort()
        return changed or actual != expected

    def _go(self, x: int, y: int) -> None:
        px, py = self.b.position()
        checkpoint()
        self.b.move(x, y, move_duration(((x - px) ** 2 + (y - py) ** 2) ** 0.5))

    def _run_sync(self, cmd: Command) -> StepResult:
        checkpoint()
        v, arg = cmd.verb, cmd.arg
        if v != "submit_search":
            self._typed = None           # yazma ile Enter arasında başka adım olursa onaysız yol kapanır
        if v in {"uia", "notepad_write"}:
            return self._run_shortcut(cmd)
        if v in {"window_move", "window_resize", "window_close"}:
            win = self.b.window_info()
            target, self._window = self._window, None
            if not win[0] or (target and target[0] == cmd and target[1] != win):
                return StepResult(False, "pencere değişti")
            if v == "window_move" and self._point(arg) is None:
                return StepResult(False, "konum ekran dışında")
            checkpoint()
            self.b.window(win[0], v, *map(int, arg.split()))
            return StepResult(True)
        if v in COORD_VERBS:
            pt = self._point(arg)
            if pt is None:
                return StepResult(False, f"geçersiz ya da ekran dışı koordinat: {arg}")
            if arg.strip() != "here":
                self._go(*pt)
            if v != "mouse_move" and self._changed(cmd, pt):
                return StepResult(False, "hedef değişti", retryable=False)
            checkpoint()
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
            if self._changed(cmd, p1):
                return StepResult(False, "hedef değişti", retryable=False)
            checkpoint()
            self.b.drag(*p1, *p2, move_duration(((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5) + 0.1)
            return StepResult(True)
        if v == "wheel":
            parts = arg.split()
            if not parts or parts[0] not in ("up", "down") or len(parts) > 2:
                return StepResult(False, f"geçersiz kaydırma: {arg}")
            n = int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 3
            self.b.wheel(n if parts[0] == "up" else -n)
            return StepResult(True)
        if v in {"clipboard_set", "clipboard_paste"}:
            current, text = self._clipboard(cmd)
            approved, self._approved_clipboard = self._approved_clipboard, None
            if current.action == "deny" or (approved and approved[0] == cmd and approved[1] != current):
                return StepResult(False, "pano veya hedef güvenli değil")
            checkpoint()
            if v == "clipboard_set":
                self.b.clipboard_set(text)
            else:
                self.b.write(text)
            return StepResult(True)
        if v == "type_native":
            field = self.b.focused_element()
            if not editable(field):
                return StepResult(False, "parola veya doğrulanamayan alan")
            self.b.write(arg)
            self._typed = (self.b.window_info()[0], field.identity, arg) if hasattr(self.b, "window_info") else None
            return StepResult(True)
        if v == "submit_search":
            seen, self._submit = self._submit, None
            self._typed = None
            if seen is None or seen != (self.b.window_info()[0], self.b.focused_element()):
                return StepResult(False, "yazılan kutu değişti", retryable=False)
            checkpoint()
            self.b.key_down("enter")
            self.b.key_up("enter")
            return StepResult(True)
        if v == "click_name":
            res = getattr(self.b, "resolve", None)
            pt = None
            if res is not None:
                p = res(arg)
                if p.kind == "ambiguous":
                    from .controls import options_text
                    txt = options_text(p.options)
                    return StepResult(False, f"'{arg}' için birden fazla eşleşme var: {txt}. Daha belirgin söyle.",
                                      observation=f"Belirsiz eşleşmeler: {txt}", retryable=False)
                pt = (p.chosen.x, p.chosen.y) if p.kind == "one" and p.chosen else None
            else:
                pt = self.b.find_control(arg)
            if pt is None:
                return StepResult(False, f"'{arg}' bulunamadı")
            self._go(*pt)
            if self._changed(cmd, pt):
                return StepResult(False, "hedef değişti", retryable=False)
            checkpoint()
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
            # İptal edilmiş bir to_thread çağrısı arka planda sürebilir.
            flag = threading.Event()
            task = asyncio.current_task()
            # cancel() sırasında istek kaydedilir. finally çalışana kadar da tıklama yapma.
            token = cancel_flag.set(lambda: flag.is_set() or bool(task and task.cancelling()))
            try:
                return await asyncio.to_thread(self._run_sync, cmd)
            finally:
                flag.set()
                cancel_flag.reset(token)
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
            if v in {"uia", "notepad_write"}:
                action = "notepad.editor" if v == "notepad_write" else cmd.arg
                win = await self._wait_app(action)
                if not win:
                    return Decision("deny", "beklenen uygulama önde değil")
                self._shortcut = action, win
                return Decision("allow", target=win)
            if v in {"window_move", "window_resize", "window_close"}:
                win = await asyncio.to_thread(self.b.window_info)
                self._window = cmd, win
                return Decision("allow", target=win)
            if v in {"clipboard_set", "clipboard_paste"}:
                decision, _ = await asyncio.to_thread(self._clipboard, cmd)
                self._approved_clipboard = cmd, decision
                return decision
            if v == "type_native":
                el = await asyncio.to_thread(self.b.focused_element)
                if el is None:
                    return Decision("confirm", "yazılacak alan okunamadı (parola alanı olabilir)")
                if el.is_password or secret_reason(el.name):
                    return Decision("deny", "parola alanına yazılmaz")
                if el.control_type.strip().lower() not in TEXT_CONTROL_TYPES:
                    return Decision("confirm", "yazılacak alan türü belirsiz (parola kutusu olabilir)")
            elif v == "submit_search":
                win = await asyncio.to_thread(self.b.window_info)
                el = await asyncio.to_thread(self.b.focused_element)
                self._submit = None
                if not editable(el) or is_manager(" ".join(map(str, win[1:]))):
                    return Decision("deny", "arama kutusu odakta değil")
                self._submit = (win[0], el)
                t = self._typed
                if t is not None and t[:2] == (win[0], el.identity) and search_box(el, win, t[2]):
                    return Decision("allow", target=(win[0], el))
                return Decision("confirm", "Enter'a basılacak", (win[0], el))
            elif v == "key":
                self._typed = None
                win = await asyncio.to_thread(self.b.window_info)
                el = await asyncio.to_thread(self.b.focused_element)
                if el and el.is_password:
                    return Decision("deny", "parola alanında tuş gönderilmez")
                return Decision("allow", target=(win, el))
            elif v in ("drag", "click_at", "double_click_at", "right_click_at", "click_name"):
                target = await asyncio.to_thread(self._target, cmd)
                self._pointer = cmd, target
                for pt, el in target[1]:
                    if el and is_risky_name(el.name):
                        return Decision("confirm", f"'{el.name[:45]}' geri alınamayabilir", target)
                    if pt and not el and target[0] is not None:
                        return Decision("confirm", "hedef öğe okunamadı", target)
                return Decision("allow", target=target)
        except FailSafeAbort:
            return Decision("deny", "acil durdurma")
        except Exception:  # noqa: BLE001 - okunamadıysa körlemesine devam etme
            return Decision("deny", "hedef denetlenemedi")
        return Decision("allow")


class WindowsBackend:
    """pyautogui + pywinauto(UIA) + ctypes SendInput. Yalnızca Windows; sahte nesneyle test edilemez."""

    def __init__(self):
        init_dpi()
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.02
        self.pg = pyautogui
        self._local = threading.local()

    monitors = staticmethod(monitors)
    window = staticmethod(change_window)

    @staticmethod
    def _window_info(hwnd):
        import psutil
        import win32gui
        import win32process
        if not hwnd:
            raise RuntimeError("pencere bulunamadı")
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return hwnd, win32gui.GetWindowText(hwnd), psutil.Process(pid).name()

    def window_info(self):
        import win32gui
        return self._window_info(win32gui.GetForegroundWindow())

    def clipboard_info(self):
        import ctypes
        import win32clipboard
        seq = ctypes.windll.user32.GetClipboardSequenceNumber()
        _, title, app = self._window_info(win32clipboard.GetClipboardOwner())
        return seq, f"{title} {app}"

    def clipboard_read(self):
        import pyperclip
        return pyperclip.paste()

    def clipboard_set(self, text):
        import pyperclip
        pyperclip.copy(text)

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
        import win32api
        physical_pixels()
        return win32api.GetCursorPos()

    def guard(self):
        checkpoint()
        if in_corner(self.position(), self.monitors()):
            raise FailSafeAbort()

    def move(self, x, y, duration):
        import ctypes
        px, py = self.position()
        count = max(1, round(duration * 60))
        for i in range(1, count + 1):
            self.guard()
            if not ctypes.windll.user32.SetCursorPos(round(px+(x-px)*i/count), round(py+(y-py)*i/count)):
                raise OSError("imleç taşınamadı")
            time.sleep(duration / count)

    def click(self, button, clicks):
        self.guard()
        self.pg.click(button=button, clicks=clicks)

    def drag(self, x1, y1, x2, y2, duration):
        import win32api
        import win32con
        self.guard()
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        try:
            self.move(x2, y2, duration)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

    def wheel(self, clicks):
        self.guard()
        self.pg.scroll(clicks)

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
        original = self.focused_element()
        if not original or original.is_password:
            raise RuntimeError("yazma alanı doğrulanamadı")
        for ch in text:
            self.guard()
            current = self.focused_element()
            if not current or current.is_password or current.identity != original.identity:
                raise RuntimeError("odak değişti")
            for unit in (ch.encode("utf-16-le")[i:i + 2] for i in range(0, len(ch.encode("utf-16-le")), 2)):
                code = int.from_bytes(unit, "little")
                for flags in (UNICODE, UNICODE | KEYUP):
                    inp = INPUT(type=1, ki=KEYBDINPUT(0, code, flags, 0, None))
                    if ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
                        raise OSError("tuş gönderilemedi")

    def shortcut(self, hwnd, action):
        deadline = time.monotonic() + 3
        while True:
            checkpoint()
            if self.window_info()[0] != hwnd:
                return False
            for control in self._foreground().descendants():
                kind = control.element_info.control_type
                if not matches(action, kind, control.window_text() or ""):
                    continue
                if not control.is_visible() or not control.is_enabled() or control.element_info.element.CurrentIsPassword:
                    continue
                self.guard()
                if self.window_info()[0] != hwnd:
                    return False
                if action == "notepad.editor":
                    control.set_focus()
                elif kind in {"TreeItem", "ListItem", "TabItem"}:
                    control.select()
                else:
                    control.invoke()
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(.08)

    def _uia_thread(self):
        # UIA her iş parçacığında COM başlatılmasını gerektirir.
        if not getattr(self._local, "ready", False):
            import pythoncom
            physical_pixels()
            pythoncom.CoInitializeEx(pythoncom.COINIT_MULTITHREADED)
            self._local.ready = True

    def _el(self, e) -> ElementInfo:
        return ElementInfo(str(e.CurrentName or ""), bool(e.CurrentIsPassword), str(e.CurrentControlType),
                           (e.CurrentProcessId, e.CurrentAutomationId, tuple(e.GetRuntimeId() or ())))

    def element_at(self, x, y):
        from ctypes import wintypes
        self._uia_thread()
        from pywinauto.uia_defines import IUIA
        e = IUIA().iuia.ElementFromPoint(wintypes.POINT(x, y))
        return self._el(e) if e else None

    def focused_element(self):
        self._uia_thread()
        from pywinauto.uia_defines import IUIA
        e = IUIA().iuia.GetFocusedElement()
        return self._el(e) if e else None

    def _foreground(self):
        import win32gui
        self._uia_thread()
        from pywinauto import Desktop
        return Desktop(backend="uia").window(handle=win32gui.GetForegroundWindow())

    def resolve(self, name):
        """Ön plandaki penceredeki adayları puanlar (bkz. controls.pick)."""
        from .. import textnorm
        from .controls import Candidate, pick, score, split_nth
        want = textnorm.tr_lower(name).strip()
        cands = []
        for c in self._foreground().descendants():
            try:
                label = textnorm.tr_lower(c.window_text() or "")
                ctype = str(c.element_info.control_type or "")
                if not score(split_nth(want)[0], Candidate(label, ctype)):
                    continue
                r = c.rectangle()
                if r.width() <= 0 or r.height() <= 0 or not c.is_visible():
                    continue
                info = c.element_info
                cands.append(Candidate(label, str(info.control_type or ""), (r.left + r.right) // 2, (r.top + r.bottom) // 2,
                                       enabled=bool(c.is_enabled()), password=bool(info.element.CurrentIsPassword)))
            except Exception:  # noqa: BLE001
                continue
        return pick(want, cands)

    def find_control(self, name):
        p = self.resolve(name)
        return (p.chosen.x, p.chosen.y) if p.kind == "one" and p.chosen else None

    def focus_window(self, part):
        self._uia_thread()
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
        from .controls import UNNAMED_BOX
        boxes, out = [], []
        for c in self._foreground().descendants():
            try:
                if c.element_info.element.CurrentIsPassword:
                    continue
                kind = str(c.element_info.control_type or "")
                label = (c.window_text() or "").strip()
                box = kind in {"Edit", "ComboBox"}
                if not (label or box) or not c.is_visible():
                    continue
                (boxes if box else out).append(f"{kind} | {label[:60] or UNNAMED_BOX}")
            except Exception:  # noqa: BLE001
                continue
            if len(boxes) >= 10 or len(out) >= 200:
                break
        # Yazı kutuları önce: uzun sayfada 40 sınırının dışında kalmasın.
        return (boxes + out)[:40]

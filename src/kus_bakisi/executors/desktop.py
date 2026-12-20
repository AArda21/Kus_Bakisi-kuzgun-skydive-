"""Fiziksel masaüstü koordinatları. Windows bağımlılıklarını yalnızca kullanımda yükle."""
from __future__ import annotations

import ctypes
import sys
from collections.abc import Callable
from contextvars import ContextVar


class FailSafeAbort(Exception):
    """Fare köşeye gitti veya kullanıcı işlemi durdurdu."""


cancel_flag: ContextVar[Callable[[], bool] | None] = ContextVar("cancel_flag", default=None)


def checkpoint():
    flag = cancel_flag.get()
    if flag is not None and flag():
        raise FailSafeAbort()


def init_dpi():
    """Tk ve pyautogui pencere oluşturmadan önce süreç bağlamını ayarla."""
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)


def physical_pixels():
    user = ctypes.windll.user32
    if hasattr(user, "SetThreadDpiAwarenessContext"):
        if not user.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4)):
            raise OSError("DPI bağlamı ayarlanamadı")


def monitors():
    import win32api
    physical_pixels()
    return [tuple(rect) for _, _, rect in win32api.EnumDisplayMonitors(None, None)]


def in_corner(point, screens):
    x, y = point
    return any(x in (l, r - 1) and y in (t, b - 1) for l, t, r, b in screens)


def change_window(hwnd, op, *args):
    import win32con
    import win32gui
    physical_pixels()
    x, y, right, bottom = win32gui.GetWindowRect(hwnd)
    w, h = right - x, bottom - y
    checkpoint()
    if win32gui.GetForegroundWindow() != hwnd:
        raise RuntimeError("pencere değişti")
    if op == "window_close":
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return
    if op == "window_move":
        x, y = args
    elif op == "window_resize":
        w, h = args
    else:
        raise ValueError("pencere komutu tanınmadı")
    win32gui.MoveWindow(hwnd, x, y, w, h, True)

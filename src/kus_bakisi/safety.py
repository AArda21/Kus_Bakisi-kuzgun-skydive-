"""Güvenlik kapısı: komutu çalıştırmadan önce izin/onay/ret kararı."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from .commands import Command
from .shortcuts import TARGETS
from .textnorm import normalize


@dataclass(frozen=True)
class Decision:
    action: Literal["allow", "confirm", "deny"]
    reason: str = ""
    target: object = field(default=None, repr=False)  # yalnızca yerel eşitlik denetimi için


_RISKY_STEMS = ("satın", "öde", "gönder", "sil", "ayar", "indir", "sipariş", "kaldır", "çöp", "dönüşüm", "recycle", "send", "delete", "buy", "pay", "download", "purchase", "remove", "settings")
_DOWNLOAD_EXT = (".exe", ".msi", ".zip", ".rar", ".7z", ".dmg", ".bat", ".apk")
_DANGEROUS_KEYS = {"ctrl+shift+delete", "ctrl+shift+del", "alt+f4", "win+r", "win+x", "ctrl+alt+delete", "enter", "return", "ctrl+enter", "delete", "del", "shift+delete", "win+i"}
_DENIED_APPS = {"cmd", "powershell", "pwsh", "regedit", "wt", "terminal", "conhost"}
_SECRET_WORDS = ("parola", "şifre", "sifre", "password")
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_COORD_VERBS = ("mouse_move", "click_at", "double_click_at", "right_click_at")
_COORD = re.compile(r"^(here|-?\d{1,5} -?\d{1,5})$")
_DRAG = re.compile(r"^(?:-?\d{1,5} ){3}-?\d{1,5}$")
_WHEEL = re.compile(r"^(up|down)( \d{1,2})?$")
_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*):", re.I)


def is_risky_name(name: str) -> bool:
    return any(tok.startswith(_RISKY_STEMS) for tok in normalize(name).split())


def secret_reason(text: str) -> str:
    digits = re.sub(r"(?<=\d)[\s./()_–-]+(?=\d)", "", text)
    if _CARD.search(digits) or _TCKN.search(digits) or re.search(r"\d{13,}", digits):
        return "kart/kimlik numarası yazılmaz"
    if any(t.startswith(_SECRET_WORDS) or t in {"pin", "pın"} for t in normalize(text).split()):
        return "parola yazılmaz"
    return ""


def check(cmd: Command) -> Decision:
    arg = cmd.arg
    if cmd.verb in ("click", "click_name"):
        for tok in normalize(arg).split():
            if tok.startswith(_RISKY_STEMS):
                return Decision("confirm", f"'{arg}' geri alınamayan bir işlem olabilir")
    elif cmd.verb == "open":
        low = arg.lower().split("?")[0].split("#")[0]
        if low.startswith(("chrome://settings", "edge://settings")):
            return Decision("confirm", "tarayıcı ayarları")
        m = _SCHEME.match(arg.strip())
        if (m and m.group(1).lower() not in ("http", "https")) or " " in arg.strip():
            return Decision("deny", "yalnızca http/https adresleri açılır")
        if low.endswith(_DOWNLOAD_EXT):
            return Decision("confirm", "dosya indirme")
    elif cmd.verb == "uia":
        if arg not in TARGETS:
            return Decision("deny", "tanımsız uygulama kısayolu")
        if arg.startswith("settings."):
            return Decision("confirm", "sistem ayarları açılacak")
    elif cmd.verb == "window_close":
        return Decision("confirm", "ön plandaki pencere kapatılacak")
    elif cmd.verb == "window_move":
        if arg == "here" or not _COORD.fullmatch(arg):
            return Decision("deny", "geçersiz konum")
    elif cmd.verb == "window_resize":
        if not re.fullmatch(r"[1-9]\d{0,4} [1-9]\d{0,4}", arg) or max(map(int, arg.split())) > 32767:
            return Decision("deny", "geçersiz pencere boyutu")
    elif cmd.verb == "hold":
        if not re.fullmatch(r"(shift|ctrl|alt|up|down|left|right) (?:[1-5]|[0-4]\.\d{1,2})", arg) or float(arg.split()[1]) <= 0:
            return Decision("deny", "desteklenmeyen tuş veya süre (en çok 5 sn)")
    elif cmd.verb == "key":
        keys = "".join(arg.lower().split()).split("+")
        if (set(keys) & {"v", "insert", "ins"} and len(keys) > 1 or
                set(keys) & {"c", "x"} and any(k.startswith(("ctrl", "control")) for k in keys)):
            return Decision("deny", "pano için denetimli komut kullanın")
        if (set(keys) & {"enter", "return", "space", "del", "delete", "backspace"}
                or "+".join(keys) in _DANGEROUS_KEYS | {"ctrl+s", "ctrl+shift+s", "ctrl+d"}):
            return Decision("confirm", f"tehlikeli kısayol: {arg}")
    elif cmd.verb in _COORD_VERBS:
        if not _COORD.match(arg.strip()):
            return Decision("deny", "koordinat 'x y' biçiminde olmalı")
    elif cmd.verb == "drag":
        if not _DRAG.match(arg.strip()):
            return Decision("deny", "drag x1 y1 x2 y2 biçiminde olmalı")
    elif cmd.verb == "wheel":
        if not _WHEEL.match(arg.strip()):
            return Decision("deny", "wheel up|down [adet] biçiminde olmalı")
    elif cmd.verb in ("type", "type_native", "notepad_write", "search", "clipboard_set"):
        reason = secret_reason(arg)
        if reason:
            return Decision("deny", reason)
        if cmd.verb == "clipboard_set":
            return Decision("confirm", "panodaki metin değiştirilecek")
    elif cmd.verb == "clipboard_paste":
        return Decision("confirm", "pano içeriği odaktaki alana yazılacak")
    elif cmd.verb == "spotify":
        sub = arg.split(" ", 1)[0]
        if sub == "merge":
            return Decision("confirm", "tüm playlistlerden yeni özel playlist oluşturulacak")
        if sub != "list":
            return Decision("deny", "bu Spotify işlemi desteklenmiyor")
    elif cmd.verb == "launch":
        if arg.strip().lower() == "settings":
            return Decision("confirm", "Ayarlar açılacak")
        if arg.lower().strip().removesuffix(".exe") in _DENIED_APPS:
            return Decision("deny", f"{arg} açılmaz")
    return Decision("allow")

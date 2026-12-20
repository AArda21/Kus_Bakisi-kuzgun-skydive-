"""Güvenlik kapısı: komutu çalıştırmadan önce izin/onay/ret kararı."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .commands import Command
from .textnorm import normalize


@dataclass(frozen=True)
class Decision:
    action: Literal["allow", "confirm", "deny"]
    reason: str = ""


_RISKY_STEMS = ("satın", "öde", "gönder", "sil", "ayar", "indir", "sipariş", "kaldır")
_DOWNLOAD_EXT = (".exe", ".msi", ".zip", ".rar", ".7z", ".dmg", ".bat", ".apk")
_DANGEROUS_KEYS = {"ctrl+shift+delete", "ctrl+shift+del", "alt+f4", "win+r", "win+x", "ctrl+alt+delete"}
_DENIED_APPS = {"cmd", "powershell", "pwsh", "regedit", "wt", "terminal", "conhost"}
_SECRET_WORDS = ("parola", "şifre", "sifre", "password", "pin")
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*):", re.I)


def check(cmd: Command) -> Decision:
    arg = cmd.arg
    if cmd.verb == "click":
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
    elif cmd.verb == "key":
        if arg.lower().replace(" ", "") in _DANGEROUS_KEYS:
            return Decision("confirm", f"tehlikeli kısayol: {arg}")
    elif cmd.verb == "type":
        if _CARD.search(arg) or _TCKN.search(arg):
            return Decision("deny", "kart/kimlik numarası yazılmaz")
        first = normalize(arg).split()[:1]
        if first and first[0] in _SECRET_WORDS:
            return Decision("deny", "parola yazılmaz")
    elif cmd.verb == "spotify":
        sub = arg.split(" ", 1)[0]
        if sub == "merge":
            return Decision("confirm", "tüm playlistlerden yeni özel playlist oluşturulacak")
        if sub != "list":
            return Decision("deny", "bu Spotify işlemi desteklenmiyor")
    elif cmd.verb == "launch":
        if arg.lower().strip().removesuffix(".exe") in _DENIED_APPS:
            return Decision("deny", f"{arg} açılmaz")
    return Decision("allow")

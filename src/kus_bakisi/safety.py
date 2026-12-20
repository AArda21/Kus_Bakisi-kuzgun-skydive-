"""Güvenlik kapısı: komutu çalıştırmadan önce izin/onay/ret kararı."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import unquote_plus, urlsplit
from dataclasses import dataclass, field
from typing import Literal

from .commands import Command
from .shortcuts import TARGETS
from .textnorm import safety_text


@dataclass(frozen=True)
class Decision:
    action: Literal["allow", "confirm", "deny"]
    reason: str = ""
    target: object = field(default=None, repr=False)  # yalnızca yerel eşitlik denetimi için


_RISKY_STEMS = ("satin", "ode", "gonder", "sil", "ayar", "indir", "siparis", "kaldir", "cop", "donusum", "recycle", "send", "delete", "buy", "pay", "download", "purchase", "remove", "settings")
_DOWNLOAD_EXT = (".exe", ".msi", ".zip", ".rar", ".7z", ".dmg", ".bat", ".apk")
_DANGEROUS_KEYS = {"ctrl+shift+delete", "ctrl+shift+del", "alt+f4", "win+r", "win+x", "ctrl+alt+delete", "enter", "return", "ctrl+enter", "delete", "del", "shift+delete", "win+i"}
_DENIED_APPS = {"cmd", "powershell", "pwsh", "regedit", "wt", "terminal", "conhost"}
_MODIFIERS = {"ctrl", "shift", "alt", "win"}
_NAMED_KEYS = {"home", "end", "tab", "esc", "escape", "left", "right", "up", "down", "pageup",
               "pagedown", "pgup", "pgdn", "printscreen", "enter", "return", "space", "del", "delete", "backspace"}
_SECRET_WORDS = ("parola", "sifre", "password")
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_COORD_VERBS = ("mouse_move", "click_at", "double_click_at", "right_click_at")
_COORD = re.compile(r"^(here|-?\d{1,5} -?\d{1,5})$")
_DRAG = re.compile(r"^(?:-?\d{1,5} ){3}-?\d{1,5}$")
_WHEEL = re.compile(r"^(up|down)( \d{1,2})?$")
_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*):", re.I)


def _security_text(text: str) -> str:
    # Dikte metnine veya URL'ye dokunmadan yalnızca denetim kopyasını sadeleştir.
    text = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def _words(text: str) -> list[str]:
    return safety_text(_security_text(text)).split()


def is_risky_name(name: str) -> bool:
    return any(tok.startswith(_RISKY_STEMS) for tok in _words(name))


def secret_reason(text: str) -> str:
    digits = re.sub(r"(?<=\d)[\s.,:;/()_–—-]+(?=\d)", "", _security_text(text))
    if _CARD.search(digits) or _TCKN.search(digits) or re.search(r"\d{13,}", digits):
        return "kart/kimlik numarası yazılmaz"
    if any(t.startswith(_SECRET_WORDS) or t == "pin" for t in _words(text)):
        return "parola yazılmaz"
    return ""


def check(cmd: Command) -> Decision:
    arg = cmd.arg
    if cmd.verb in ("click", "click_name"):
        if is_risky_name(arg):
            return Decision("confirm", f"'{arg}' geri alınamayan bir işlem olabilir")
    elif cmd.verb == "open":
        low = arg.lower().split("?")[0].split("#")[0]
        decoded = unquote_plus(unquote_plus(arg))
        try:
            address = urlsplit(decoded if "://" in decoded else "//" + decoded)
        except ValueError:
            return Decision("deny", "geçersiz adres")
        settings = low.startswith(("chrome://settings", "edge://settings"))
        data = address.query + " " + address.fragment if settings else decoded
        if address.username is not None or secret_reason(data):
            return Decision("deny", "adreste hassas bilgi kullanılamaz")
        if settings:
            return Decision("confirm", "tarayıcı ayarları")
        m = _SCHEME.match(arg.strip())
        if (m and m.group(1).lower() not in ("http", "https")) or " " in arg.strip():
            return Decision("deny", "yalnızca http/https adresleri açılır")
        if address.path.lower().endswith(_DOWNLOAD_EXT):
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
    elif cmd.verb == "media":
        a = arg.strip()
        ok = a in {"next", "prev", "play", "pause", "toggle", "mute", "unmute", "fullscreen"}
        if re.fullmatch(r"seek -?\d{1,3}", a):
            ok = abs(int(a.split()[1])) <= 600
        elif re.fullmatch(r"speed \d(?:\.\d{1,2})?", a):
            ok = 0.25 <= float(a.split()[1]) <= 4
        if not ok:
            return Decision("deny", "geçersiz medya komutu")
    elif cmd.verb == "social":
        if arg.strip() not in {"like", "follow", "save"}:
            return Decision("deny", "geçersiz hesap işlemi")
        return Decision("confirm", f"hesabında işlem yapılacak: {arg.strip()}")
    elif cmd.verb == "later":
        m = re.fullmatch(r"(\d{1,5}) (media|nav|open|notify) ?(.*)", arg.strip(), re.S)
        if not m or not 1 <= int(m.group(1)) <= 43200:
            return Decision("deny", "geçersiz zamanlama (en çok 12 saat; yalnızca video, gezinme, adres açma ve uyarı)")
        inner = check(Command(m.group(2), m.group(3).strip()))
        if inner.action != "allow":
            return Decision("deny", "zamanlanan işlem onay gerektiriyor ya da izin verilmiyor")
        if m.group(2) == "notify" and (not m.group(3).strip() or len(m.group(3)) > 120):
            return Decision("deny", "geçersiz hatırlatma metni")
    elif cmd.verb == "notify":
        if not arg.strip() or len(arg) > 120 or secret_reason(arg):
            return Decision("deny", "geçersiz hatırlatma metni")
    elif cmd.verb == "yt":
        if arg.strip() not in {"skip_ad", "captions", "theater", "mini", "comments", "channel"}:
            return Decision("deny", "geçersiz YouTube komutu")
    elif cmd.verb == "ask":
        who, _, text = arg.partition(" ")
        text = text.strip()
        if who not in {"claude", "chatgpt"} or not text or len(text) > 1000:
            return Decision("deny", "ask claude|chatgpt <metin> (en çok 1000 karakter)")
        if text not in {"@secili", "@sayfa"}:
            reason = secret_reason(text)
            if reason:
                return Decision("deny", reason)
        what = {"@secili": "seçili metin", "@sayfa": "bu sayfanın içeriği"}.get(text, "yazdığın metin")
        return Decision("confirm", f"{what} {'Claude' if who == 'claude' else 'ChatGPT'} sohbetine gönderilecek")
    elif cmd.verb == "relay":
        m = re.fullmatch(r"([1-6])\|([^|]{0,40})\|(.*)", arg, re.S)
        if not m or len(m.group(3)) > 500 or secret_reason(m.group(3)) or secret_reason(m.group(2)):
            return Decision("deny", "relay <tur 1-6>|<proje>|<konu (en çok 500 karakter)>")
        return Decision("confirm", f"Claude ve ChatGPT arasında {m.group(1)} tur otomatik yazışma başlatılacak; konu ve proje "
                                   "notların bu iki servise gönderilecek")
    elif cmd.verb == "project_note":
        name, sep, text = arg.partition("|")
        if not sep or not 0 < len(name.strip()) <= 40 or not text.strip() or len(text) > 300 or secret_reason(text):
            return Decision("deny", "proje notu geçersiz ya da hassas içerik taşıyor")
    elif cmd.verb in {"project_set", "project_show"}:
        if len(arg.strip()) > 40 or (cmd.verb == "project_set" and not arg.strip()):
            return Decision("deny", "proje adı geçersiz")
    elif cmd.verb == "yt_shorts":
        if not arg.strip() or len(arg) > 100 or secret_reason(arg):
            return Decision("deny", "arama metni geçersiz")
    elif cmd.verb == "swipe":
        m = re.fullmatch(r"(\d{1,2}) (\d{1,2})", arg.strip())
        if not m or not 1 <= int(m.group(1)) <= 50 or not 2 <= int(m.group(2)) <= 60:
            return Decision("deny", "swipe <1-50 video> <2-60 sn>")
    elif cmd.verb == "say":
        if len(arg) > 500:
            return Decision("deny", "yanıt çok uzun")
    elif cmd.verb == "note_add":
        if not arg.strip() or len(arg) > 300 or secret_reason(arg):
            return Decision("deny", "not boş, çok uzun ya da hassas içerik taşıyor")
    elif cmd.verb == "volume":
        if not re.fullmatch(r"mute|(?:up|down) (?:[1-9]|1\d|2[0-5])|set (?:\d|[1-9]\d|100)", arg.strip()):
            return Decision("deny", "ses: up|down 1-25, set 0-100 ya da mute")
    elif cmd.verb == "tab":
        if not re.fullmatch(r"new|next|prev|[1-9]", arg.strip()):
            return Decision("deny", "sekme: new|next|prev|1-9")
    elif cmd.verb == "zoom":
        a = arg.strip()
        if a not in {"in", "out", "reset"} and not (a.isdigit() and 50 <= int(a) <= 300):
            return Decision("deny", "yakınlaştırma: in|out|reset|50-300")
    elif cmd.verb == "nav":
        if arg.strip() not in {"back", "forward", "reload", "top", "bottom"}:
            return Decision("deny", "geçersiz gezinme komutu")
    elif cmd.verb == "hold":
        if not re.fullmatch(r"(shift|ctrl|alt|up|down|left|right) (?:[1-5]|[0-4]\.\d{1,2})", arg) or float(arg.split()[1]) <= 0:
            return Decision("deny", "desteklenmeyen tuş veya süre (en çok 5 sn)")
    elif cmd.verb == "key":
        keys = [k.strip().lower() for k in arg.split("+")]
        modifiers, key = set(keys[:-1]), keys[-1]
        shortcut = bool(modifiers & {"ctrl", "alt", "win"} and re.fullmatch("[a-z0-9]", key))
        if (not modifiers <= _MODIFIERS or len(modifiers) != len(keys) - 1 or
                not (shortcut or key in _NAMED_KEYS or re.fullmatch(r"f(?:[1-9]|1[0-2])", key))):
            return Decision("deny", "metin için yazma komutu gerekli")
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
        rest = arg.partition(" ")[2].strip()
        if sub == "play" and rest:
            if len(rest) > 80 or secret_reason(rest):
                return Decision("deny", "arama metni geçersiz")
        elif sub not in {"list", "pause", "next", "prev", "play", "now"} or (sub != "play" and rest):
            return Decision("deny", "bu Spotify işlemi desteklenmiyor")
    elif cmd.verb == "launch":
        if arg.strip().lower() == "settings":
            return Decision("confirm", "Ayarlar açılacak")
        if arg.lower().strip().removesuffix(".exe") in _DENIED_APPS:
            return Decision("deny", f"{arg} açılmaz")
    return Decision("allow")

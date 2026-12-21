"""Uygulama profilleri: ön plandaki uygulamaya göre sesli komut → kısayol / ad ile tıklama.

Profil dosyası (profiller/*.json):  {"exe": "notepad.exe", "commands": {"kaydet": "key:ctrl+s", "yeni belge": "key:ctrl+n",
"bul": "click:Bul"}}.  Yalnızca `key:` ve `click:` eylemleri vardır; kabuk/program çalıştırma YOKTUR. Profilden gelen her komut
normal güvenlik hattından geçer (ctrl+s, Del, Ctrl+W gibi yıkıcı kısayollar yine onay ister; riskli adlı düğmeler de).
Bozuk dosya ya da bozuk girdi sessizce yok sayılır.
"""
from __future__ import annotations

import json
from pathlib import Path

from .commands import Command
from .textnorm import normalize

MAX_FILE = 20_000
MAX_COMMANDS = 50

BUILTIN = {
    "notepad.exe": {"kaydet": "key:ctrl+s", "yeni belge": "key:ctrl+n", "bul": "key:ctrl+f", "yazı tipini büyüt": "key:ctrl+plus"},
    "chrome.exe": {"yeni pencere": "key:ctrl+n", "geçmişi aç": "key:ctrl+h", "indirilenleri aç": "key:ctrl+j", "yer imi ekle": "key:ctrl+d"},
    "explorer.exe": {"yeni klasör": "key:ctrl+shift+n", "üst klasöre git": "key:alt+up", "yenile": "key:f5"},
}


def _action(spec: str) -> Command | None:
    kind, _, val = (spec or "").partition(":")
    val = val.strip()
    if not val or len(val) > 60:
        return None
    if kind == "key":
        return Command("key", val.lower())
    if kind == "click":
        return Command("click_name", val)
    return None


def _clean(commands: dict) -> dict[str, Command]:
    out: dict[str, Command] = {}
    for phrase, spec in list(commands.items())[:MAX_COMMANDS]:
        if not isinstance(phrase, str) or not isinstance(spec, str):
            continue
        cmd = _action(spec)
        key = normalize(phrase)
        if cmd and key:
            out[key] = cmd
    return out


class Profiles:
    def __init__(self, directory: str | Path | None = None, builtin: bool = True):
        self._by_exe: dict[str, dict[str, Command]] = {}
        if builtin:
            for exe, cmds in BUILTIN.items():
                self._by_exe[exe] = _clean(cmds)
        if directory:
            self._load_dir(Path(directory))

    def _load_dir(self, d: Path) -> None:
        try:
            files = sorted(d.glob("*.json"))
        except OSError:
            return
        for f in files:
            try:
                if f.stat().st_size > MAX_FILE:
                    continue
                data = json.loads(f.read_text(encoding="utf-8"))
                exe = str(data["exe"]).strip().lower()
                cmds = _clean(data["commands"])
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
            if exe and cmds:
                self._by_exe.setdefault(exe, {}).update(cmds)

    def lookup(self, exe: str, text: str) -> list[Command] | None:
        cmd = self._by_exe.get((exe or "").strip().lower(), {}).get(normalize(text))
        return [cmd] if cmd else None

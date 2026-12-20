"""Adım beklentisi: bir adımdan sonra ekranda ne görünmeli? (saf mantık; ekran durumu ScreenState'ten)

Yalnızca güvenilir olarak gözlenebilen, zararsız adımlar (uygulama açma, pencereye geçme) için beklenti üretilir.
Ekran durumu bilinmiyorsa (sekme/pencere listesi boş) doğrulama atlanır: bilmediğimiz şeyi "başarısız" saymayız.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

from .commands import Command
from .state import ScreenState
from .textnorm import tr_lower

# exe adı -> pencere başlığında görünebilecek sözcükler (Türkçe ve İngilizce Windows)
APP_TITLES = {
    "notepad": ("not defteri", "notepad"), "calc": ("hesap makinesi", "calculator"), "explorer": ("dosya gezgini", "file explorer"),
    "chrome": ("chrome",), "settings": ("ayarlar", "settings"), "paint": ("paint",),
}


@dataclass(frozen=True)
class Expectation:
    kind: str                 # "window" | "tab_host"
    needles: tuple[str, ...]
    desc: str


def _host_key(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def expectation(cmd: Command) -> Expectation | None:
    if cmd.verb == "launch" and cmd.arg in APP_TITLES:
        return Expectation("window", APP_TITLES[cmd.arg], f"{cmd.arg} penceresi")
    if cmd.verb == "focus_window" and cmd.arg.strip():
        return Expectation("window", (tr_lower(cmd.arg.strip()),), "istenen pencere")
    # Sayfa açma (open) için BİLİNÇLİ olarak beklenti yok: yönlendirmeler (youtu.be → youtube.com), çok parçalı alan adları
    # (bbc.co.uk) ve bayat sekme listesi çalışan bir işi yanlışlıkla "başarısız" gösterirdi. Sayfa sonucunu iş sonu kontrolü değerlendirir.
    return None


def met(exp: Expectation, state: ScreenState) -> bool | None:
    """True/False; durum bilinmiyorsa None (doğrulanamaz)."""
    if exp.kind == "window":
        if not state.windows:
            return None
        titles = [tr_lower(w) for w in state.windows]
        return any(n in t for n in exp.needles for t in titles)
    if exp.kind == "tab_host":
        if not state.tabs:
            return None
        return any(_host_key(t.url) == exp.needles[0] for t in state.tabs)
    return None

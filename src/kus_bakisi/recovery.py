"""Hata sınıflandırma, yerel kurtarma ve güvenlik penceresi (UAC) tespiti.

Kurtarma yalnızca bekle/kaydır gibi zararsız adımlardır; kurtarmada ASLA tıklama yapılmaz.
Windows güvenlik/UAC penceresi açıksa ajan dokunmaz, kullanıcıya bırakır.
"""
from __future__ import annotations

from .commands import Command
from .state import ScreenState
from .textnorm import tr_lower

WAIT_SECONDS = "1"
BLOCKING = ("dialog", "permission")

_RULES = (                       # (sınıf, anahtar sözcükler) — sıra önemli
    ("dialog", ("diyalog", "güvenlik penceresi", "uac", "hesap denetimi")),
    ("permission", ("izin", "erişim reddedildi", "access denied", "yetki")),
    ("timeout", ("zaman aşımı", "timeout", "yanıt vermedi")),
    ("offscreen", ("ekran dışı", "görünmüyor", "kaydırılmalı")),
    ("not_found", ("bulunamadı", "bulunamad")),
    ("focus", ("odak", "hedef değişti", "pencere")),
)
MESSAGES = {
    "dialog": "Bir güvenlik/onay penceresi açık. Ben dokunamam; sen onayla, sonra yeniden iste.",
    "permission": "Bu işlem için izin gerekiyor. Ben dokunamam; izni sen ver, sonra yeniden iste.",
}
_UAC_TITLES = ("kullanıcı hesabı denetimi", "user account control", "windows güvenliği", "windows security",
               "güvenlik uyarısı", "security alert")
RETRYABLE_VERBS = {"click_name", "focus_window", "list_controls"}


def classify(detail: str) -> str:
    d = tr_lower(detail or "")
    for cls, keys in _RULES:
        if any(k in d for k in keys):
            return cls
    return "other"


def recovery_for(cmd: Command, cls: str) -> list[Command]:
    """Aynı adım yeniden denenmeden önce yapılacak zararsız adımlar ([] = kurtarma yok)."""
    if cmd.verb not in RETRYABLE_VERBS:
        return []
    if cls in ("not_found", "timeout", "focus"):
        return [Command("wait", WAIT_SECONDS)]
    if cls == "offscreen":
        return [Command("scroll", "down")]
    return []


def security_dialog_open(state: ScreenState) -> bool:
    titles = [tr_lower(w) for w in state.windows]
    return any(u in t for u in _UAC_TITLES for t in titles)

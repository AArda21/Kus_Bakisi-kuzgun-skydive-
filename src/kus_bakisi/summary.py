"""İş sonu tek cümle özet: ekranda ve seste "Yaptım: …" / "Yapamadım: …" diye söylenir.

Saf fonksiyon (kolay test). Özet yalnızca genel eylem adlarından kurulur; yazılan metin, adres, pano ve
parola gibi içerik asla girmez. Dışarıdan gelen metin (not) parola/kart içeriyorsa genel cümleye döner.
"""
from __future__ import annotations

from typing import Callable

from .safety import secret_reason

MAX_LEN = 140
GENERIC = {"Tamam", "Başarısız", ""}


def _clip(s: str) -> str:
    s = " ".join(s.split())
    return s if len(s) <= MAX_LEN else s[: MAX_LEN - 1].rstrip() + "…"


def describe_steps(steps: list, namer: Callable) -> str:
    """'tarayıcıyı açtım, aradım' gibi: art arda aynı eylemler tek sayılır, en çok 3 eylem."""
    names: list[str] = []
    for cmd, res in steps:
        if getattr(res, "ok", True) and cmd.verb not in {"done", "look", "read", "wait"}:
            n = namer(cmd)
            if not names or names[-1] != n:
                names.append(n)
    if not names:
        return ""
    shown = names[:3] + (["…"] if len(names) > 3 else [])
    return ", ".join(shown)


def summarize(status: str, message: str, steps: list, namer: Callable) -> str:
    """status: RunReport.status. message: pipeline'ın ürettiği ham metin (not/cevap)."""
    safe_msg = "" if secret_reason(message) else message
    if status == "stopped":
        return "Durdurdum."
    if status == "declined":
        return "Onay vermedin, yapmadım."
    if status == "denied":
        return _clip(f"Bunu yapmadım: {safe_msg}") if safe_msg else "Bunu yapmadım."
    if status == "failed":
        return _clip(f"Yapamadım: {safe_msg}") if safe_msg and safe_msg not in GENERIC else "Yapamadım."
    if status == "ok":
        if safe_msg not in GENERIC:
            return _clip(safe_msg)                    # cevap/not metni olduğu gibi (ör. okunan yanıt)
        d = describe_steps(steps, namer)
        return _clip(f"Yaptım: {d}.") if d else "Yaptım."
    return _clip(safe_msg)

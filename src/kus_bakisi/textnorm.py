"""Türkçe metin normalizasyonu."""
from __future__ import annotations

import re

_APOS = re.compile(r"(\w)['’`´]\w*")
_PUNCT = re.compile(r"[^\w\s]")


def tr_lower(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def normalize(s: str) -> str:
    s = tr_lower(s)
    s = _APOS.sub(r"\1", s)
    s = _PUNCT.sub(" ", s)
    return " ".join(s.split())


_FOLD = str.maketrans("ıöüğşç", "iougsc")


def safety_text(text: str) -> str:
    """Yalnızca yetki ve güvenlik eşleştirmesi için. Dikte gövdesine uygulanmaz."""
    return normalize(text).translate(_FOLD)

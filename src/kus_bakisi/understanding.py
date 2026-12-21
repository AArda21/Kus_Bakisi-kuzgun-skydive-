"""Kural eşleştirmesi cümlenin tamamını mı anladı, yoksa bir parçasını kapıp gerisini metin/arama mı sandı?

True dönerse cümle planlayıcıya (modele) gider. Yanlış alarmın bedeli birkaç yüz milisaniye; kaçırmanın bedeli
komutun kendisinin kutuya yazılmasıdır. Kullanıcı "aynen yaz" / "harfi harfine" derse ya da tırnak kullanırsa metin aynen yazılır.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

from .commands import Command
from .textnorm import normalize

ACTIONS = {"tıkla", "tıklat", "bas", "aç", "kapat", "git", "gir", "ara", "arat", "bul", "indir", "kaydet", "sil", "gönder", "seç",
           "kaydır", "in", "oynat", "durdur", "başlat", "kopyala", "yapıştır", "küçült", "büyüt", "izle", "bak", "oku", "yaz", "sırala",
           "filtrele", "ekle", "dinlet", "çal", "yenile", "geç", "dön"}
JOIN = r"(?:ve sonra|daha sonra|ondan sonra|sonrasında|sonra da|sonra|ardından|en son|ve|,|;|\.)"
LITERAL = re.compile(r"\b(aynen|harfi harfine|kelimesi kelimesine)\b|[\"“”«»]")
TEXT_VERBS = {"type", "type_native", "notepad_write", "search", "click", "click_name"}


def _payload(c: Command) -> str:
    if c.verb in TEXT_VERBS:
        return c.arg
    if c.verb == "open":
        q = parse_qs(urlparse(c.arg).query)
        for k in ("search_query", "q", "query"):
            if q.get(k):
                return unquote(q[k][0])
    return ""


def _clauses(text: str) -> list[list[str]]:
    return [p.split() for p in re.split(rf"(?:^|\s+|(?<=\w)){JOIN}(?:\s+|$)", text) if p and p.split()]


def swallowed(payload: str) -> bool:
    """Metin parametresinin içinde başka bir komut var mı ("… kutusuna tıkla ve kedi", "hava durumu sonra ilk sonuca tıkla")?"""
    parts = _clauses(re.sub(r"\s+", " ", payload.lower().replace("I", "ı")).strip())
    if len(parts) < 2:
        return False
    return any(len(p) >= 2 and p[-1] in ACTIONS for p in parts)


def misread(text: str, cmds: list[Command] | None) -> bool:
    if not cmds or LITERAL.search(text.lower()):
        return False
    if any(swallowed(_payload(c)) for c in cmds):
        return True
    # "wikipedia'ya git atatürk ara": arama açılan sitede istenmiş, Google'da değil
    site = False
    for c in cmds:
        if c.verb == "open" and not re.search(r"//(www\.)?google\.", c.arg):
            site = True
        elif c.verb == "search" and site and "google" not in normalize(text):
            return True
    return False

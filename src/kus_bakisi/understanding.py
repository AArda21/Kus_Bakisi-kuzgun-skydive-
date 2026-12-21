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


TARGETS = {"kutusuna", "kutuya", "kutucuğa", "alanına", "kısmına", "çubuğuna", "satıra", "defterine", "sekmesine", "penceresine", "yerine", "yere", "oraya", "buraya"}
_CONVERB = re.compile(r"^(tıklayıp|basıp|yazıp|açıp|gidip|girip|seçip|geçip|bulup|kapatıp|bakıp)$")


def _dictation_tail(text: str) -> bool:
    """Cümle "… yaz" ile bitiyor: baştaki sözcükler dikte de olabilir, başka komut da."""
    w = normalize(text).split()
    return len(w) > 1 and "yaz" in w[1:]


def _deed_inside(payload: str) -> bool:
    w = normalize(payload).split()
    if any(_CONVERB.match(t) for t in w[:-1]):
        return True
    for i, t in enumerate(w):
        if i and t == "in":
            if w[i - 1][-1] in "ae":
                return True
        elif i and t in (ACTIONS - {"in", "ara", "dön"}) | {"yap"} and i < len(w) - 1:
            return True
    return bool(set(w[:-1]) & TARGETS) or (len(w) > 2 and w[-1] in TARGETS)


def swallowed(payload: str) -> bool:
    """Metin parametresinin içinde başka bir komut var mı ("… kutusuna tıkla ve kedi", "hava durumu sonra ilk sonuca tıkla")?"""
    parts = _clauses(re.sub(r"\s+", " ", payload.lower().replace("I", "ı")).strip())
    if len(parts) < 2:
        return False
    return any(len(p) >= 2 and p[-1] in ACTIONS for p in parts)


def misread(text: str, cmds: list[Command] | None) -> bool:
    if not cmds or LITERAL.search(text.lower()):
        return False
    if normalize(text).startswith("yaz ") and len(cmds) == 1:
        return False             # "yaz …" ile başlayan cümle açık diktedir: yerelde, anahtarsız da çalışır
    if any(swallowed(_payload(c)) for c in cmds):
        return True
    if _dictation_tail(text) and any(c.verb in {"type", "type_native", "notepad_write"} and _deed_inside(c.arg) for c in cmds):
        return True
    if any(c.verb in {"search", "open"} and set(normalize(_payload(c)).split()[:-1]) & (TARGETS | {"tıkla", "yaz"}) for c in cmds):
        return True              # "arama yerine kedi yaz da ara": aranan metin bir komut içeriyor
    # "wikipedia'ya git atatürk ara": arama açılan sitede istenmiş, Google'da değil
    site = False
    for c in cmds:
        if c.verb == "open" and not re.search(r"//(www\.)?google\.", c.arg):
            site = True
        elif c.verb == "search" and site and "google" not in normalize(text):
            return True
    return False

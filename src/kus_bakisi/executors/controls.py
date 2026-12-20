"""Ad ile denetim seçimi: aday puanlama ve belirsizlik tespiti (saf mantık; UIA'dan bağımsız, kolay test).

Eski davranış ilk alt dize eşleşmesini tıklıyordu; "Kaydet" için üç aday varsa yanlış olanı seçebilirdi.
Burada adaylar puanlanır: tam eşleşme > başlangıç > içerir; Düğme/Menü/Liste öğeleri öne geçer;
devre dışı, ekran dışı ve parola alanları dışlanır. İki güçlü aday yakınsa "belirsiz" döner ve tıklanmaz.
"""
from __future__ import annotations

from dataclasses import dataclass

CLICKABLE = {"button", "menuitem", "listitem", "hyperlink", "checkbox", "radiobutton", "tabitem", "splitbutton"}
AMBIGUITY_GAP = 12      # ilk iki puan arasındaki fark bundan küçükse belirsiz
MIN_SCORE = 50


@dataclass(frozen=True)
class Candidate:
    name: str
    ctype: str = ""
    x: int = 0
    y: int = 0
    enabled: bool = True
    offscreen: bool = False
    password: bool = False


@dataclass(frozen=True)
class Pick:
    kind: str                       # "none" | "one" | "ambiguous"
    chosen: Candidate | None = None
    options: tuple[Candidate, ...] = ()


def score(want: str, c: Candidate) -> int:
    w, n = want.strip(), c.name.strip()
    if not w or not n or c.password or c.offscreen or not c.enabled:
        return 0
    if n == w:
        base = 100
    elif n.startswith(w):
        base = 80
    elif w in n:
        base = 60
    else:
        return 0
    return base + (10 if c.ctype.strip().lower() in CLICKABLE else 0)


def pick(want: str, cands: list[Candidate]) -> Pick:
    """`want` ve aday adları önceden küçük harfe çevrilmiş (Türkçe kurallı) olmalı."""
    scored = sorted(((score(want, c), c) for c in cands), key=lambda t: -t[0])
    scored = [(s, c) for s, c in scored if s >= MIN_SCORE]
    if not scored:
        return Pick("none")
    top = scored[0][0]
    near = tuple(c for s, c in scored if top - s < AMBIGUITY_GAP)
    # aynı noktadaki yinelenen UIA kayıtları belirsizlik sayılmaz
    distinct = {(c.x // 4, c.y // 4) for c in near}
    if len(distinct) > 1:
        return Pick("ambiguous", None, near[:5])
    return Pick("one", near[0])


def options_text(opts: tuple[Candidate, ...]) -> str:
    return "; ".join(f"{i}) {c.name[:40]} ({c.ctype or 'öğe'})" for i, c in enumerate(opts, 1))

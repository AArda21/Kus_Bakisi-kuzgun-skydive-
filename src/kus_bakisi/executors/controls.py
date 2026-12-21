"""Ad ile denetim seçimi: aday puanlama ve belirsizlik tespiti (saf mantık; UIA'dan bağımsız, kolay test).

Eski davranış ilk alt dize eşleşmesini tıklıyordu; "Kaydet" için üç aday varsa yanlış olanı seçebilirdi.
Burada adaylar puanlanır: tam eşleşme > başlangıç > içerir; Düğme/Menü/Liste öğeleri öne geçer;
devre dışı, ekran dışı ve parola alanları dışlanır. İki güçlü aday yakınsa "belirsiz" döner ve tıklanmaz.
"""
from __future__ import annotations

import re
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


_HINTS = {"edit": "edit", "kutu": "edit", "metin kutusu": "edit", "combobox": "combobox", "button": "button", "düğme": "button",
          "buton": "button", "hyperlink": "hyperlink", "bağlantı": "hyperlink", "listitem": "listitem", "menuitem": "menuitem",
          "tabitem": "tabitem", "text": "text", "checkbox": "checkbox"}
_BOX = {"edit", "combobox"}
_SEARCH_BOX = {"arama kutusu", "arama kutucuğu", "arama çubuğu", "arama alanı", "arama yeri", "search box", "search"}
_SEARCH_WORDS = {"ara", "arama", "arayın", "search"}
UNNAMED_BOX = "adsız kutu"


def split_nth(name: str) -> tuple[str, int]:
    """"kaydet (Button) #2" -> ("kaydet (Button)", 2): aynı ad ve türde olanlardan ikincisi. 0: belirtilmemiş."""
    m = re.fullmatch(r"(.+?)\s+#([1-9])", name.strip())
    return (m.group(1), int(m.group(2))) if m else (name, 0)


def choices(observation: str) -> list[str]:
    """Belirsizlik gözlemindeki seçenekleri tek öğeyi gösteren click_name adlarına çevirir."""
    out, seen = [], {}
    for name, kind in re.findall(r"\d\) (.+?) \(([^()]*)\)(?=; |$|\.| \[)", observation):
        key = f"{name} ({kind})" if kind.lower() in _HINTS else name
        seen[key] = seen.get(key, 0) + 1
        out.append((key, seen[key]))
    return [f"{k} #{i}" if seen[k] > 1 else k for k, i in out]


def split_hint(name: str) -> tuple[str, str]:
    """"ara (Edit)" -> ("ara", "edit"): aynı adlı kutu ile düğmeyi ayırmak için tür ipucu."""
    m = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", name.strip())
    kind = _HINTS.get(m.group(2).strip().lower()) if m else None
    return (m.group(1), kind) if kind else (name.strip(), "")


def is_search_name(name: str) -> bool:
    return bool(set(re.findall(r"\w+", name.lower())) & _SEARCH_WORDS)


def score(want: str, c: Candidate) -> int:
    want, kind = split_hint(want)
    ctype = c.ctype.strip().lower()
    if kind and ctype != kind:
        return 0
    if ctype in _BOX and c.enabled and not c.offscreen and not c.password:
        if want in _SEARCH_BOX and is_search_name(c.name):
            return 110           # "arama kutusu" denince adı "Ara" olan KUTU; düğme değil
        if want == UNNAMED_BOX and not c.name.strip():
            return 110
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
    want, nth = split_nth(want)
    scored = sorted(((score(want, c), c) for c in cands), key=lambda t: -t[0])
    scored = [(s, c) for s, c in scored if s >= MIN_SCORE]
    if not scored:
        return Pick("none")
    top = scored[0][0]
    near = tuple(c for s, c in scored if top - s < AMBIGUITY_GAP)
    # aynı noktadaki yinelenen UIA kayıtları belirsizlik sayılmaz
    distinct = {(c.x // 4, c.y // 4) for c in near}
    if nth:
        order = list(dict.fromkeys((c.x // 4, c.y // 4) for c in near))
        if nth > len(order):
            return Pick("none")
        return Pick("one", next(c for c in near if (c.x // 4, c.y // 4) == order[nth - 1]))
    if len(distinct) > 1:
        return Pick("ambiguous", None, near[:5])
    return Pick("one", near[0])


def options_text(opts: tuple[Candidate, ...]) -> str:
    names = [(c.name, c.ctype) for c in opts]
    return "; ".join(f"{i}) {c.name[:40]} ({c.ctype or 'öğe'})" + (f" [{_where(c, opts)}]" if names.count((c.name, c.ctype)) > 1 else "")
                     for i, c in enumerate(opts, 1))


def _where(c: Candidate, opts: tuple[Candidate, ...]) -> str:
    """Aynı adlıları ayırt ettiren göreli konum: "üstteki", "sağdaki" ya da "sol alttaki"."""
    same = [o for o in opts if (o.name, o.ctype) == (c.name, c.ctype)]
    ys, xs = [o.y for o in same], [o.x for o in same]
    v = "" if max(ys) - min(ys) < 20 else "üst" if c.y == min(ys) else "alt" if c.y == max(ys) else "orta"
    h = "" if max(xs) - min(xs) < 20 else "sol" if c.x == min(xs) else "sağ" if c.x == max(xs) else "orta"
    return " ".join(p for p in (h, v) if p) or "aynı yerde"

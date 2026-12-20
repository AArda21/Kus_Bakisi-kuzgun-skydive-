"""Modelsiz yönlendirici: Türkçe cümleyi komut listesine çevirir."""
from __future__ import annotations

import re
from urllib.parse import quote

from .commands import Command
from .textnorm import normalize, tr_lower

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "instagram": "https://www.instagram.com",
    "whatsapp web": "https://web.whatsapp.com",
    "whatsapp": "https://web.whatsapp.com",
    "vikipedi": "https://tr.wikipedia.org",
    "wikipedia": "https://www.wikipedia.org",
    "eba": "https://giris.eba.gov.tr",
    "spotify": "https://open.spotify.com",
}
SITE_SEARCH = {"youtube": "https://www.youtube.com/results?search_query={q}"}
OPEN_VERBS = {"git", "gir", "aç", "ac", "gidelim", "girelim", "gitsene", "girsene", "açsana"}
SEARCH_VERBS = {"ara", "arat", "bul", "araştır"}
APPS = {
    "hesap makinesi": "calc",
    "not defteri": "notepad",
    "dosya gezgini": "explorer",
    "chrome": "chrome",
}
ORDINALS = {"ilk": 1, "birinci": 1, "ikinci": 2, "üçüncü": 3, "dördüncü": 4, "beşinci": 5}
_SPLIT = re.compile(r"[,;]| daha sonra | ve sonra | sonra | ardından ", re.I)
_LEAD = ("sonra ", "ve ", "ardından ", "daha sonra ")
_STOP = {"dur", "iptal", "bırak", "stop", "vazgeç"}


def is_stop_word(text: str) -> bool:
    toks = normalize(text).split()
    return bool(toks) and all(t in _STOP for t in toks)


def _clause(norm: str, last_site: str | None) -> tuple[Command, str | None] | None:
    toks = norm.split()
    if not toks:
        return None
    # n. sonucu aç
    if toks[0] in ORDINALS and len(toks) >= 2 and toks[1][:5] in ("sonuç", "sonuc") and (
            len(toks) == 2 or toks[-1] in OPEN_VERBS | {"tıkla"}):
        return Command("click_nth", str(ORDINALS[toks[0]])), last_site
    if any(t.startswith("playlist") for t in toks):
        if any(t.startswith(("karma", "birleş", "oluştur")) for t in toks):
            return Command("spotify", "merge"), last_site
        if any(t.startswith(("incele", "listele", "göster")) for t in toks):
            return Command("spotify", "list"), last_site
        return None
    if norm in {"sekmeyi kapat", "sekme kapat", "sekmeyi kapa", "bu sekmeyi kapat"}:
        return Command("close_tab"), last_site
    if norm in {"şu düğmeye bas", "şu düğmeye tıkla", "şu butona bas"}:
        return Command("look"), last_site
    if norm in {"tıkla", "buraya tıkla", "tıklasana"}:
        return Command("click_at", "here"), last_site
    if norm in {"çift tıkla", "çift tıklasana", "iki kere tıkla"}:
        return Command("double_click_at", "here"), last_site
    if norm in {"sağ tıkla", "sağ tık"}:
        return Command("right_click_at", "here"), last_site
    if len(toks) >= 3 and toks[-1] in {"tıkla", "bas"} and toks[-2].startswith("düğme"):
        return Command("click_name", " ".join(toks[:-2])), last_site
    if len(toks) >= 3 and toks[-1] in {"geç", "geçsene"} and toks[-2].startswith("pencere"):
        return Command("focus_window", " ".join(toks[:-2])), last_site
    if "kaydır" in toks:
        return Command("scroll", "up" if "yukarı" in toks else "down"), last_site
    if toks[-1] in OPEN_VERBS and len(toks) >= 2:
        rest = " ".join(toks[:-1])
        if rest in SITES:
            site = rest.split()[0]
            return Command("open", SITES[rest]), site if site in SITE_SEARCH else "google"
        for key, exe in APPS.items():
            if rest.startswith(key):
                return Command("launch", exe), last_site
        return None
    if toks[-1] in SEARCH_VERBS and len(toks) >= 2:
        q = toks[:-1]
        site = last_site
        if q[0] in SITES and len(q) > 1:
            site, q = q[0], q[1:]
        query = " ".join(q)
        if site in SITE_SEARCH:
            return Command("open", SITE_SEARCH[site].format(q=quote(query))), last_site
        return Command("search", query), last_site
    return None


def route(text: str) -> list[Command] | None:
    clauses = [c for c in _SPLIT.split(text) if c and c.strip()]
    cmds: list[Command] = []
    last_site: str | None = None
    for raw in clauses:
        norm = normalize(tr_lower(raw))
        if norm.startswith("yaz ") and len(norm) > 4:   # yazılacak metin büyük/küçük harfiyle aynen kalır
            body = raw.strip()[3:].strip()
            if body:
                cmds.append(Command("type_native", body))
                continue
        for lead in _LEAD:
            if norm.startswith(lead):
                norm = norm[len(lead):]
        res = _clause(norm, last_site)
        if res is None:
            return None
        cmd, last_site = res
        cmds.append(cmd)
    return cmds or None


_FILLERS = {"hmm", "hım", "hımm", "ııı", "ıı", "ee", "eee", "eeee", "şey", "yani", "ah", "oh", "evet", "tamam"}


def is_noise(text: str) -> bool:
    """Boş, çok kısa ya da dolgu sesi mi? (hiçbir adım çalışmamalı)"""
    toks = normalize(text).split()
    if not toks:
        return True
    joined = "".join(toks)
    if len(joined) < 3 and not is_stop_word(text):
        return True
    return all(t in _FILLERS or len(set(t)) == 1 for t in toks) and not is_stop_word(text)

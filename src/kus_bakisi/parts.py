"""Uzun isteği yerelde parçalara böler (model çağrısı yok) ve "ama gönderme" gibi yasakları çıkarır.

Bölme yalnızca modele yol göstermek ve ilerlemeyi göstermek içindir; özgün cümle her zaman geçerli olandır.
Emin değilsek tek parça kalır. Yasaklar yalnızca kısıtlar: hiçbir onayı kaldırmaz.
"""
from __future__ import annotations

import re

from .commands import Command
from .textnorm import normalize, safety_text
from .understanding import LITERAL

_ENDS = {"tıkla", "bas", "aç", "kapat", "git", "gir", "ara", "arat", "yaz", "izle", "bak", "oku", "bul", "oynat", "başlat", "durdur",
         "duraklat", "kaydır", "seç", "kopyala", "geç", "sırala", "in", "yenile", "küçült", "büyüt", "özetle", "söyle"}
_CONVERBS = re.compile(r"^(?:tıklayıp|basıp|açıp|kapatıp|gidip|girip|arayıp|yazıp|bakıp|bulup|seçip|geçip)$")
_JOIN = {"ve", "sonra", "ardından", "daha", "ondan", "de", "da", "en"}
MAX_PARTS = 7


def split_parts(text: str) -> list[str]:
    n = normalize(text)
    if LITERAL.search(text.lower()) or n.startswith("yaz "):
        return [text.strip()]
    parts: list[str] = []
    for chunk in re.split(r"[,;]\s+", text.strip()):
        cur: list[str] = []
        words = chunk.split()
        for i, w in enumerate(words):
            t = normalize(w)
            nxt = normalize(words[i + 1]) if i + 1 < len(words) else ""
            if not cur and t in _JOIN and i < len(words) - 1 and parts:
                continue
            cur.append(w)
            if t == "yaz" and nxt and nxt not in _ENDS | _JOIN | {"ama", "fakat", "sakın"}:
                return [text.strip()]        # "yaz tatili", "kutuya yaz barış manço": metin mi eylem mi belli değil
            if nxt.startswith(("düğme", "buton", "tuş", "simge")):
                continue                     # "kapat düğmesine bas": kapat burada ad
            if len(cur) >= 2 and (t in _ENDS or _CONVERBS.match(t)):
                parts.append(" ".join(cur))
                cur = []
        if cur:
            if parts and ((len(cur) < 2 and normalize(cur[0]) not in _ENDS | {"kaydet", "sil", "gönder"}) or normalize(cur[0]) in {"ama", "fakat", "sakın"}):
                parts[-1] += " " + " ".join(cur)       # "…yaz ama gönderme": önceki parçaya ait
            else:
                parts.append(" ".join(cur))
    return parts if 2 <= len(parts) <= MAX_PARTS else [text.strip()]


_BANS = {"gönderme": "gönder", "kapatma": "kapat", "kaydetme": "kaydet", "silme": "sil", "paylaşma": "paylaş", "indirme": "indir",
         "yollama": "gönder", "yayınlama": "paylaş", "alma": "satın al"}
_AFTER = {"sonra", "önce", "bana", "ama", "sadece", "yalnızca", "sakın", "lütfen", "tamam", "mı"}


def bans(text: str) -> frozenset[str]:
    """"mesajı yaz ama gönderme" -> {"gönder"}. Aynı eylem başka yerde isteniyorsa yasak konmaz (model karar verir)."""
    if LITERAL.search(text.lower()) or normalize(text).startswith("yaz "):
        return frozenset()
    words = [(normalize(w), w[-1:] in ",;.") for w in text.split()]
    toks = [t for t, _ in words]
    out = set()
    for i, (t, stop) in enumerate(words):
        if t in _BANS and (stop or i == len(words) - 1 or toks[i + 1] in _AFTER):
            deed = _BANS[t]
            if t == "alma" and (not i or toks[i - 1] != "satın"):
                continue
            stem = "al" if deed == "satın al" else t[:-2]
            wanted = [x for x in toks if x.startswith(stem) and not re.match(rf"{stem}m[ae]", x)]
            if not wanted or deed == "satın al":
                out.add("sesi kapat" if deed == "kapat" and i and toks[i - 1].startswith("ses") else deed)
    return frozenset(out)


_NAMES = {"gönder": r"\b(?:gonder|send|yolla|ilet\b|yanitla|cevapla|reply|yayinla|paylas|post)(?!m[ae]\b)", "kapat": r"\b(?:kapat|close)(?!m[ae]\b)", "kaydet": r"\b(?:kaydet|save)(?!m[ae]\b)",
          "sil": r"\b(?:sil|delete|remove|kaldir)(?!m[ae]\b)", "paylaş": r"\b(?:paylas|share|yayinla)", "indir": r"\b(?:indir|download)(?!m[ae]\b)",
          "satın al": r"\b(?:satin|sepeti onayla|siparis|buy|purchase|checkout|ode)"}
_KEYS = {"gönder": {"enter", "return", "ctrl+enter"}, "kapat": {"alt+f4", "ctrl+w", "ctrl+f4"}, "kaydet": {"ctrl+s", "ctrl+shift+s"},
         "sil": {"del", "delete", "shift+delete", "ctrl+shift+delete"}}


def banned(cmd: Command, rules: frozenset[str]) -> str:
    """Yasaklanan eylemin adı ya da ''."""
    for r in rules:
        if r == "sesi kapat":
            if (cmd.verb, cmd.arg) in {("media", "mute")} or (cmd.verb == "volume" and cmd.arg in {"set 0", "mute"}) or (
                    cmd.verb in {"click", "click_name"} and re.search(r"\bses\w* (?:kapat|kis)|\bmute|\bsessize", safety_text(cmd.arg))):
                return r
            continue
        if cmd.verb in {"click", "click_name"} and re.search(_NAMES[r], safety_text(cmd.arg)):
            return r
        if cmd.verb == "key" and cmd.arg.replace(" ", "").lower() in _KEYS.get(r, ()):
            return r
        if r == "kapat" and cmd.verb in {"close_tab", "window_close"} or r == "gönder" and cmd.verb == "ask":
            return r
    return ""


class Progress:
    """Modelin aynı cevapta yazdığı "# 2" işaretlerinden ilerleme. İşaret gelmezse sayı uydurulmaz."""

    def __init__(self, parts: list[str]):
        self.parts, self.now = parts, 0
        self._ok: dict[int, bool] = {}

    def mark(self, n: int) -> None:
        if 1 <= n <= len(self.parts):
            self.now = n

    def step(self, ok: bool) -> None:
        if self.now:
            self._ok[self.now] = ok

    def look(self) -> None:
        """Yalnızca bakma adımı: parça zaten "bak/izle/oku" ise biter, değilse bir şey kanıtlamaz."""
        if self.now and normalize(self.parts[self.now - 1]).split()[-1] in {"bak", "izle", "oku", "bul"}:
            self._ok.setdefault(self.now, True)

    @property
    def label(self) -> str:
        return f"{self.now}/{len(self.parts)}: " if self.now else ""

    def summary(self) -> str:
        """"3/4 yapıldı, kalan: …" ya da işaret yoksa / hepsi bittiyse ''."""
        if not self.now:
            return ""
        left = [p for i, p in enumerate(self.parts, 1) if not self._ok.get(i)]
        if not left:
            return ""
        return f"{len(self.parts) - len(left)}/{len(self.parts)} yapıldı, kalan: {'; '.join(p[:40] for p in left[:3])}."

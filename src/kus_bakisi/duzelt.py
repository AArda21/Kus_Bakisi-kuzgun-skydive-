"""Yanlış duyulan komut sözcüklerini düzeltir ve kullanıcının öğrettiği karşılıkları uygular (tamamen yerel).

Kurallar: yazılacak metne, tırnak içine ve riskli eylemlere (sil/gönder/öde…) dokunulmaz; düzeltme hiçbir onayı kaldırmaz,
çünkü çıkan cümle sanki kullanıcı öyle söylemiş gibi normal güvenlik hattından geçer.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .confirm import _YES
from .router import is_stop_word
from .safety import secret_reason
from .textnorm import normalize, safety_text, tr_lower
from .understanding import ACTIONS, LITERAL

# Yalnızca Türkçede başka anlamı olmayan biçimler. Riskli eylemler bilerek yok.
_WORDS = {
    "yutup": "youtube", "yutub": "youtube", "yutüp": "youtube", "yutyup": "youtube", "yutube": "youtube", "youtup": "youtube",
    "yutupu": "youtube'u", "yutubu": "youtube'u", "youtubu": "youtube'u", "yutuba": "youtube'a", "yutupa": "youtube'a",
    "yutupta": "youtube'da", "yutupda": "youtube'da", "yutubda": "youtube'da", "yutubta": "youtube'da", "yutuptan": "youtube'dan",
    "krom": "chrome", "kromu": "chrome'u", "kroma": "chrome'a", "kromda": "chrome'da", "gugıl": "google", "gugıla": "google'a",
    "gugılda": "google'da", "gugle": "google", "gogle": "google", "googıl": "google", "instegram": "instagram", "instegrama": "instagram'a",
    "vatsap": "whatsapp", "vatsapı": "whatsapp'ı", "vatsapa": "whatsapp'a", "vikipedya": "wikipedia", "spotifay": "spotify", "sipotify": "spotify",
    "tikla": "tıkla", "tıkle": "tıkla", "tıklaa": "tıkla", "tiklat": "tıklat", "kaydir": "kaydır", "kayır": "kaydır", "asagi": "aşağı", "aşşağı": "aşağı",
    "yukari": "yukarı", "ac": "aç", "pencerey": "pencereyi", "sekmey": "sekmeyi", "ekranimi": "ekranımı", "ekrani": "ekranı",
    "dügmesine": "düğmesine", "dugmesine": "düğmesine", "videoya'yı": "videoyu",
}
_VERB_ONLY = {"ac", "kayır"}          # yalnızca cümle/parça sonunda fiil olabilecek kısa biçimler
_CLAUSE_END = {"aç", "ac", "tıkla", "tikla", "tıkle", "bas", "git", "gir", "ara", "kapat", "sonra", "ve", "ardından", "oynat", "durdur", "izle", "bak"}
_JOINERS = {"sonra", "ve", "ardından"}


def fix_heard(text: str) -> str:
    """"yutup aç kedi videosu ara" -> "youtube aç kedi videosu ara"; yazılacak metin aynen kalır."""
    if LITERAL.search(text.lower()) or normalize(text).startswith("yaz ") or safety_text(text).startswith("yaz "):
        return text
    words = text.split()
    low = [tr_lower(w).strip(".,;:!?") for w in words]
    out = []
    for i, w in enumerate(words):
        new = _WORDS.get(low[i])
        if new and low[i] in _VERB_ONLY and not (i == len(words) - 1 or low[i + 1] in _JOINERS or words[i][-1] in ",;"):
            new = None
        if low[i] == "krom" and not (i == len(words) - 1 or low[i + 1] in {"aç", "ac", "kapat", "başlat"} or low[i + 1].startswith(("pencere", "sekme"))):
            new = None                            # "krom jant ara": krom bir metal
        if new and new not in _CLAUSE_END:       # fiilin kendisi dikte sayılmaz
            for nxt in low[i + 1:]:              # bu parçada "yaz"a kadar başka fiil yoksa sözcük dikte metnidir
                if nxt in _CLAUSE_END:
                    break
                if nxt == "yaz":
                    new = None
                    break
        out.append(w if not new else new + w[len(w.rstrip(".,;:!?")):])
    return " ".join(out) if out != words else text


_TEACH = re.compile(r"^(?:ben\s+)?(.{2,60}?)\s+(?:deyince|dediğimde|dersem)\s+(.{2,300}?)(?:\s+(?:demek istiyorum|anla))?$", re.I | re.S)
_FORGET = re.compile(r"^(.{2,60}?)\s+(?:sözünü|kelimesini|cümlesini)\s+unut$", re.I)
_LIST = {"öğrendiklerini göster", "öğrendiklerini say", "ne öğrendin", "neler öğrendin"}
_CORRECT = re.compile(r"^(?:(?:yok[\s,]+)?(?:hayır|öyle değil|yanlış anladın|onu demedim|ben onu demedim)|yok,)[\s,.]+(.+)$", re.I | re.S)
_MEANT = re.compile(r"\s+(?:demek istedim|demek istemiştim|demiştim|diyorum|dedim)$", re.I)
_LABEL = ("düğme", "buton", "yazan", "seçene", "tuş", "yazısı", "simge")
LEARN_THIS = {"bunu öğren", "bunu hatırla", "böyle öğren", "bunu aklında tut"}


def parse_teach(text: str) -> tuple[str, str, str] | None:
    """("teach", söz, karşılık) | ("forget", söz, "") | ("list", "", "") | ("learn", "", "")"""
    n = normalize(text)
    if n in _LIST:
        return "list", "", ""
    if n in LEARN_THIS:
        return "learn", "", ""
    if n.startswith("yaz ") or LITERAL.search(text.lower()):
        return None
    m = _FORGET.match(text.strip())
    if m:
        return "forget", m.group(1), ""
    m = _TEACH.match(text.strip())
    if not m:
        return None
    said, means = m.group(1).strip(" ,"), m.group(2).strip(" ,")
    w = normalize(said).split()
    if len(w) > 4 or set(w) & (ACTIONS - {"ara", "in", "yaz"} | {"sonra", "ve", "dur", "gel", "ben", "o"}) or normalize(means).split()[-1:] == ["yaz"]:
        return None              # olağan bir cümle, öğretme değil
    return "teach", said, means


def parse_correction(text: str) -> str | None:
    """"hayır öyle değil, ikinci videoyu aç" -> "ikinci videoyu aç"."""
    t, found = text.strip(), None
    meant = bool(_MEANT.search(t))
    t = _MEANT.sub("", t)
    while True:
        m = _CORRECT.match(t)
        if not m:
            break
        t = found = m.group(1).strip(" ,.")
    if not found or len(found.split()) < 2:
        return None
    w = normalize(found).split()
    if w[0].startswith(_LABEL) or (w[-1] == "yaz" and not meant):
        return None              # "hayır düğmesine bas", "hayır gelemem yaz": hayır burada ad ya da metin
    return found


class Learned:
    """Kullanıcının öğrettiği karşılıklar. Yalnızca bu bilgisayarda, düz JSON; gizli bilgi kaydedilmez."""

    MAX = 100

    def __init__(self, path: Path | None):
        self.path = Path(path) if path else None
        self._d: dict[str, str] = {}
        if self.path:
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                self._d = {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}
            except (OSError, ValueError):
                pass

    def _save(self) -> bool:
        if not self.path:
            return True
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self._d, ensure_ascii=False, indent=1), encoding="utf-8")
            return True
        except OSError:
            return False

    def teach(self, said: str, means: str) -> str:
        key = normalize(said)
        if secret_reason(said) or secret_reason(means):
            return "Parola ya da gizli bilgi içeren sözü öğrenmem."
        if len(key) < 3 or is_stop_word(said) or is_stop_word(means) or set(key.split()) <= _YES | {"hayır"}:
            return "Bu sözü değiştiremem, başka bir söz seç."
        if normalize(means) == key:
            return "İkisi aynı, öğrenecek bir şey yok."
        if key not in self._d and len(self._d) >= self.MAX:
            return "Öğrenme listem dolu. Önce birini unuttur."
        self._d[key] = means
        return f'Öğrendim: "{said}" deyince "{means}".' if self._save() else "Öğrendim ama dosyaya kaydedemedim."

    def forget(self, said: str) -> str:
        if self._d.pop(normalize(said), None) is None:
            return "Böyle bir söz öğrenmemişim."
        self._save()
        return "Unuttum."

    def listing(self) -> str:
        return "Öğrendiklerim: " + "; ".join(f"{k} → {v}" for k, v in self._d.items()) if self._d else "Henüz bir şey öğrenmedim."

    def apply(self, text: str) -> str:
        """Bütün cümle eşleşirse karşılığı; değilse metin aynen. (Cümle içinde değiştirmek dikteyi bozardı.)"""
        return self._d.get(normalize(text), text)

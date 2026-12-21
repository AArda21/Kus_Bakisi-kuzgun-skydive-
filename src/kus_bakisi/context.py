"""Kısa süreli bağlam (yalnızca RAM): "onu kapat", "tekrar aç", "aynısını yap" gibi göndermeleri çözer.

Saklananlar: son açılan uygulama ve adresler (en çok 5) ile son işin güvenli adımları. Yazılan metin, pano, parola
ve gizli bilgi içeren adresler HİÇ saklanmaz. Çözülen komutlar normal güvenlik/onay hattından geçer
(pencere kapatma gibi geri alınamaz işler yine onay ister).
"""
from __future__ import annotations

from collections import deque

from .commands import Command
from .safety import secret_reason
from .textnorm import normalize
from .verify import APP_TITLES

MAX_ENTITIES = 5
# Tekrarlanabilir adımlar: içerik taşıyan fiiller (type, pano, not…) bilerek yok.
REPEATABLE = {"open", "launch", "scroll", "tab", "nav", "media", "volume", "key", "click_nth", "switch_tab", "close_tab",
              "focus_window", "wheel", "zoom"}
_TOKENS = ("token=", "password=", "parola=", "sifre=", "secret=", "apikey=", "api_key=", "access_token")

CLOSE = {"onu kapat", "bunu kapat", "şunu kapat", "az önce açtığımı kapat", "açtığımı kapat"}
REOPEN = {"onu tekrar aç", "bunu tekrar aç", "tekrar aç", "az önce açtığımı tekrar aç", "onu aç", "az önce açtığımı aç"}
REPEAT = {"aynısını yap", "aynısını tekrar yap", "tekrar et", "bir daha yap", "aynısını tekrarla"}
ASK = "Neyi kastettiğini anlamadım: henüz bahsedebileceğim bir şey yok. Önce bir şey aç ya da adını söyle."


def _safe_url(arg: str) -> bool:
    low = arg.lower()
    return arg.startswith(("http://", "https://")) and not secret_reason(arg) and not any(t in low for t in _TOKENS)


def _repeatable(c: Command) -> bool:
    if c.verb not in REPEATABLE:
        return False
    if c.verb == "open":
        return _safe_url(c.arg)
    if c.verb == "key":                              # pano yapıştıran kısayollar içerik taşır
        k = c.arg.lower().replace(" ", "")
        return k not in {"ctrl+v", "shift+insert", "ctrl+shift+v", "win+v"}
    return True


class ContextMemory:
    def __init__(self) -> None:
        self._ents: deque[tuple[str, str]] = deque(maxlen=MAX_ENTITIES)
        self.last_turn: list[Command] = []

    def note(self, cmd: Command) -> None:
        """Başarılı bir adımdan sonra çağrılır."""
        if cmd.verb == "launch" and cmd.arg in APP_TITLES:
            self._ents.append(("app", cmd.arg))
        elif cmd.verb == "open" and cmd.arg.startswith(("http://", "https://")):
            if _safe_url(cmd.arg):
                self._ents.append(("url", cmd.arg))

    def set_last_turn(self, cmds: list[Command]) -> None:
        keep = [c for c in cmds if _repeatable(c)]
        if keep and len(keep) == len(cmds):          # içinde içerik taşıyan adım varsa tekrarlama
            self.last_turn = keep

    def last(self) -> tuple[str, str] | None:
        return self._ents[-1] if self._ents else None

    def entities(self) -> list[tuple[str, str]]:
        return list(self._ents)


def resolve(text: str, mem: ContextMemory) -> list[Command] | str | None:
    """None: gönderme yok. str: kullanıcıya sorulacak soru. list: çalıştırılacak komutlar."""
    n = normalize(text)
    if n in REPEAT:
        return list(mem.last_turn) if mem.last_turn else ASK
    if n not in CLOSE and n not in REOPEN:
        return None
    ent = mem.last()
    if ent is None:
        return ASK
    kind, val = ent
    if n in CLOSE:
        if kind == "app":
            return [Command("focus_window", APP_TITLES[val][0]), Command("window_close")]
        return [Command("close_tab")]
    return [Command("launch", val)] if kind == "app" else [Command("open", val)]

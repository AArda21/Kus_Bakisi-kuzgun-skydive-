"""Olay izi: her adımın ne olduğunu yerelde JSONL olarak tutar (hata ayıklama ve yeniden oynatma için).

Gizlilik: yazılan metin, pano ve benzeri içerik ASLA kaydedilmez; yalnızca eylem türü, uzunluk ve sonuç.
Dosya yalnızca bu bilgisayarda kalır, hiçbir sağlayıcıya gönderilmez.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

# İzin listesi: yalnızca içerik taşımayan fiillerin argümanı yazılır; geri kalan her şeyde yalnızca uzunluk.
SAFE_ARG_VERBS = {"open", "launch", "tab", "nav", "scroll", "wheel", "media", "volume", "key", "click_nth", "switch_tab",
                  "close_tab", "window_close", "look", "read", "wait", "done", "zoom", "hold"}
MAX_ARG = 80


def redact(verb: str, arg: str) -> str:
    """İzin listesinde olmayan her fiilde içeriği gizle (yalnızca uzunluk); olanlarda kısalt."""
    if verb not in SAFE_ARG_VERBS:
        return f"<{len(arg)} karakter>"
    return arg if len(arg) <= MAX_ARG else arg[:MAX_ARG] + "…"


class Trace:
    def __init__(self, path: str | Path | None = None, max_bytes: int = 512_000):
        self.path = Path(path) if path else None
        self.max_bytes = max_bytes

    def add(self, kind: str, verb: str = "", arg: str = "", outcome: str = "") -> dict:
        ev = {"t": round(time.time(), 2), "kind": kind, "verb": verb, "arg": redact(verb, arg), "outcome": outcome}
        if self.path:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if self.path.exists() and self.path.stat().st_size > self.max_bytes:
                    self.path.replace(self.path.with_suffix(".old"))
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(ev, ensure_ascii=False) + "\n")
            except OSError:
                pass
        return ev


REPEATABLE = {"scroll", "wheel", "volume", "key", "media", "hold", "tab", "nav", "look", "wait", "read"}


def is_loop(history: list[tuple[str, str]], window: int = 3) -> bool:
    """Son `window` adım aynı (fiil, argüman) ise döngü: ajan aynı şeyi tekrarlıyor.
    Doğası gereği tekrarlanan adımlar (kaydırma, ses, tuş…) döngü sayılmaz."""
    last = history[-window:]
    return len(history) >= window and len(set(last)) == 1 and last[0][0] not in REPEATABLE

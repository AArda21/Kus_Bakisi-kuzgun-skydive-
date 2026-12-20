"""Basit yerel notlar. Hassas içerik (kart/kimlik/parola) kaydedilmez."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .safety import secret_reason

MAX_LEN = 300
MAX_ITEMS = 200


def default_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "KusBakisi" / "notlar.json"


class Notes:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else default_path()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._items = [str(x) for x in data] if isinstance(data, list) else []
        except (OSError, ValueError):
            self._items = []

    def add(self, text: str) -> bool:
        text = text.strip()
        if not text or len(text) > MAX_LEN or secret_reason(text) or len(self._items) >= MAX_ITEMS:
            return False
        self._items.append(text)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._items, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
        return True

    def all(self) -> list[str]:
        return list(self._items)

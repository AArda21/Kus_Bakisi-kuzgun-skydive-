"""Kayıtlı işler ("ders modu"): bir cümleyi adla kaydet, sonra adıyla çalıştır.

Kayıtlı metin çalışırken normal hat (router/planlayıcı + güvenlik kapısı) üzerinden geçer; yani kayıt hiçbir
güvenlik kuralını atlamaz. Hassas içerik kaydedilmez, iç içe kayıtlı iş yoktur.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .safety import secret_reason
from .textnorm import tr_lower

MAX_NAME = 30
MAX_BODY = 300
MAX_ITEMS = 30
_KIND = r"(?:modunu|işini|rutinini|düzenini)"
_SAVE = re.compile(rf"^(.{{1,{MAX_NAME}}}?)\s+{_KIND}\s+kaydet\s*[:,]?\s*(.+)$", re.I | re.S)
_RUN = re.compile(rf"^(.{{1,{MAX_NAME}}}?)\s+{_KIND}\s+(?:çalıştır|başlat|uygula)$", re.I)
_DELETE = re.compile(rf"^(.{{1,{MAX_NAME}}}?)\s+{_KIND}\s+sil$", re.I)
_LIST = {"kayıtlı işleri listele", "kayıtlı işleri say", "kayıtlı modları listele", "kayıtlı modları say", "modlarım neler"}


def _name(raw: str) -> str:
    return " ".join(tr_lower(raw).split())


def parse_workflow_command(text: str) -> tuple[str, str, str] | None:
    t = text.strip()
    if " ".join(tr_lower(t).split()) in _LIST:
        return ("list", "", "")
    m = _SAVE.match(t)
    if m:
        return ("save", _name(m.group(1)), m.group(2).strip())
    m = _RUN.match(t)
    if m:
        return ("run", _name(m.group(1)), "")
    m = _DELETE.match(t)
    if m:
        return ("delete", _name(m.group(1)), "")
    return None


def default_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "KusBakisi" / "isler.json"


class Workflows:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else default_path()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._data: dict[str, str] = {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except (OSError, ValueError):
            self._data = {}

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def save(self, name: str, body: str) -> bool:
        name, body = _name(name), body.strip()
        if not name or len(name) > MAX_NAME or not body or len(body) > MAX_BODY:
            return False
        if secret_reason(body) or parse_workflow_command(body) is not None:
            return False
        if name not in self._data and len(self._data) >= MAX_ITEMS:
            return False
        self._data[name] = body
        self._flush()
        return True

    def get(self, name: str) -> str | None:
        return self._data.get(_name(name))

    def delete(self, name: str) -> bool:
        if self._data.pop(_name(name), None) is None:
            return False
        self._flush()
        return True

    def names(self) -> list[str]:
        return sorted(self._data)

"""Ekran durumu: açık sekmeler ve pencereler."""
from __future__ import annotations

from dataclasses import dataclass, field

MAX_TABS_IN_SUMMARY = 15


@dataclass(frozen=True)
class TabInfo:
    title: str
    url: str
    active: bool = False


@dataclass(frozen=True)
class ScreenState:
    tabs: list[TabInfo] = field(default_factory=list)
    windows: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = []
        for t in self.tabs[:MAX_TABS_IN_SUMMARY]:
            lines.append(f"{'*' if t.active else '-'} sekme: {t.title} | {t.url}")
        if self.windows:
            lines.append("pencereler: " + "; ".join(self.windows[:10]))
        return "\n".join(lines) or "(ekran durumu bilinmiyor)"

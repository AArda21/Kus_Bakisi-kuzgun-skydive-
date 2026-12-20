"""Komut dili: satır başına `<fiil> <argüman>`."""
from __future__ import annotations

from dataclasses import dataclass

VERBS = frozenset({
    "answer", "open", "search", "click", "click_nth", "type", "key", "launch",
    "switch_tab", "close_tab", "scroll", "wait", "done", "read", "spotify",
    "mouse_move", "click_at", "double_click_at", "right_click_at", "type_native", "click_name",
    "uia", "notepad_write", "window_move", "window_resize", "window_close",
    "clipboard_set", "clipboard_paste", "hold", "focus_window", "list_controls", "drag", "wheel", "look", "media", "nav", "social", "selection", "volume", "tab", "zoom", "yt", "ask", "note_add", "note_list", "say", "relay", "project_note", "project_set", "project_show", "yt_shorts", "swipe", "later", "notify", "timers_cancel",
})
_NO_ARG = {"window_close", "clipboard_paste", "close_tab", "done", "read", "list_controls", "look", "selection", "timers_cancel", "note_list", "project_show"}
MAX_WAIT = 5


@dataclass(frozen=True)
class Command:
    verb: str
    arg: str = ""


def parse_line(line: str) -> Command | None:
    text = line.strip().lstrip("-*•").strip().strip("`").strip()
    if not text:
        return None
    verb, _, arg = text.partition(" ")
    verb, arg = verb.strip().lower(), arg.strip().strip("`").strip()
    if verb not in VERBS:
        return None
    if verb in _NO_ARG:
        return Command(verb, "")
    if verb == "wait":
        try:
            secs = float(arg)
        except ValueError:
            return None
        secs = max(0.0, min(float(MAX_WAIT), secs))
        return Command("wait", str(int(secs)) if secs == int(secs) else str(secs))
    if not arg:
        return None
    return Command(verb, arg)


def format_command(c: Command) -> str:
    return f"{c.verb} {c.arg}".strip()

"""Komut dili: satır başına `<fiil> <argüman>`."""
from __future__ import annotations

import re
from dataclasses import dataclass

VERBS = frozenset({
    "answer", "open", "search", "click", "click_nth", "type", "key", "launch",
    "switch_tab", "close_tab", "scroll", "wait", "done", "read", "spotify",
    "mouse_move", "click_at", "double_click_at", "right_click_at", "type_native", "click_name",
    "uia", "notepad_write", "window_move", "window_resize", "window_close",
    "clipboard_set", "clipboard_paste", "hold", "focus_window", "list_controls", "drag", "wheel", "look", "submit_search", "media", "nav", "social", "selection", "volume", "tab", "zoom", "yt", "ask", "note_add", "note_list", "say", "relay", "project_note", "project_set", "project_show", "yt_shorts", "swipe", "later", "notify", "timers_cancel",
})
_NO_ARG = {"window_close", "clipboard_paste", "close_tab", "done", "read", "list_controls", "look", "submit_search", "selection", "timers_cancel", "note_list", "project_show"}
MAX_WAIT = 5


@dataclass(frozen=True)
class Command:
    verb: str
    arg: str = ""


_QUOTED_NAMES = {"click", "click_name", "focus_window", "switch_tab", "search", "launch", "open"}


def _tidy(line: str) -> str:
    """Modelin süslemelerini at: madde işareti, "2)", "click_name: Ara", "click_name("Ara")", "done."."""
    text = line.strip().lstrip("-*•").strip().strip("`").strip()
    text = re.sub(r"^\d{1,2}[.)]\s+", "", text)
    m = re.match(r"^([A-Za-z_]+)\s*(?::\s+|\((?=.*\)$))(.*)$", text)
    if m and m.group(1).lower() in VERBS:
        arg = m.group(2)
        if text[m.end(1):].lstrip().startswith("("):
            arg = arg[:-1]
        text = f"{m.group(1)} {arg.strip()}".strip()
    if text[-1:] in ".;" and text[:-1].lower() in _NO_ARG:
        text = text[:-1]
    verb, _, arg = text.partition(" ")
    arg = arg.strip()
    if verb.lower() in _QUOTED_NAMES and len(arg) > 2 and arg[0] + arg[-1] in {'""', "''", "“”"}:
        text = f"{verb} {arg[1:-1].strip()}"
    return text


def looks_like_command(line: str) -> bool:
    """Komut olması niyetlenmiş ama çözülemeyen satır mı ("click_id 7", argümansız "click_name")? Düz açıklama değil."""
    word = _tidy(line).partition(" ")[0]
    if word != word.lower() or line.rstrip().endswith(":"):
        return False          # "Open the first button:" gibi açıklama satırı
    return bool(re.fullmatch(r"[a-z]+(?:_[a-z]+)+", word)) or word.lower() in VERBS


def parse_line(line: str) -> Command | None:
    text = _tidy(line)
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
    if verb == "volume" and arg.lower() in {"up", "down"}:
        arg += " 5"            # model sayı yazmadıysa makul bir adım
    if not arg or (verb == "open" and " " in arg):
        return None
    return Command(verb, arg)


def format_command(c: Command) -> str:
    return f"{c.verb} {c.arg}".strip()

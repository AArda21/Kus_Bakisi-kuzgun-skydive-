import pytest
from kus_bakisi.commands import Command, VERBS, parse_line, format_command


def test_parse_open():
    assert parse_line("open https://google.com") == Command("open", "https://google.com")


def test_parse_no_arg():
    assert parse_line("close_tab") == Command("close_tab", "")


@pytest.mark.parametrize("line", ["Tabii! İşte adımlar:", "fly_away now", "", "```"])
def test_parse_garbage_returns_none(line):
    assert parse_line(line) is None


def test_parse_strips_bullets_and_backticks():
    assert parse_line("- `search kedi videoları`") == Command("search", "kedi videoları")


def test_wait_capped():
    assert parse_line("wait 99") == Command("wait", "5")
    assert parse_line("wait abc") is None


@pytest.mark.parametrize("verb", sorted(VERBS))
def test_roundtrip(verb):
    arg = {"wait": "2", "scroll": "down", "click_nth": "1", "open": "https://a.com/x"}.get(verb, "" if verb in ("close_tab", "done", "read", "list_controls", "look", "submit_search", "clipboard_paste", "window_close", "selection", "timers_cancel", "note_list", "project_show") else "x y")
    c = Command(verb, arg)
    assert parse_line(format_command(c)) == c

import json

from kus_bakisi.pipeline import MAX_ROUNDS, MAX_ROUNDS_COMPLEX, rounds_for
from kus_bakisi.trace import Trace, is_loop, redact


def test_rounds_simple_vs_complex():
    assert rounds_for("google aç") == MAX_ROUNDS
    assert rounds_for("önce ana ekrana git sonra notlarımı aç ve internette araştırma yap") == MAX_ROUNDS_COMPLEX
    assert rounds_for("a b c d e f g h i j k l m") == MAX_ROUNDS_COMPLEX
    assert MAX_ROUNDS_COMPLEX <= 12


def test_loop_detection():
    a, b = ("click", "tamam"), ("scroll", "down")
    assert is_loop([a, a, a]) and not is_loop([a, b, a]) and not is_loop([a, a])
    assert not is_loop([b, b, b, b])      # kaydırma tekrarı döngü değildir


def test_redact_hides_typed_text_and_clipboard():
    assert redact("type", "parolam 1234") == "<12 karakter>" and "parolam" not in redact("clipboard_set", "parolam")
    assert redact("open", "https://x.com") == "https://x.com"
    assert len(redact("search", "a" * 500)) <= 81


def test_trace_writes_jsonl_without_secrets(tmp_path):
    f = tmp_path / "iz.jsonl"
    t = Trace(f)
    t.add("step", "type", "gizli metin", "ok")
    t.add("step", "open", "https://a.com", "ok")
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["arg"] == "<11 karakter>" and "gizli" not in f.read_text(encoding="utf-8") and rows[1]["verb"] == "open"


def test_trace_rotates(tmp_path):
    f = tmp_path / "iz.jsonl"
    t = Trace(f, max_bytes=200)
    for _ in range(10):
        t.add("step", "open", "https://example.com/a-long-path", "ok")
    assert f.with_suffix(".old").exists()

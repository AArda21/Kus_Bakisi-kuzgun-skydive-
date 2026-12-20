import pytest
from kus_bakisi.strip import format_strip


def test_format_known_states():
    assert format_strip("working", "Google açılıyor") == "Çalışıyor: Google açılıyor"
    assert format_strip("idle") == "Hazır"
    assert format_strip("listening", "google'a g") == "Dinliyor: google'a g"


def test_unknown_state():
    with pytest.raises(ValueError):
        format_strip("uçuyor", "x")


def test_truncates_long_text():
    out = format_strip("working", "x" * 300)
    assert len(out) == 80 and out.endswith("…")

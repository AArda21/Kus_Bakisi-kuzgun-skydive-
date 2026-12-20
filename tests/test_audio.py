import pytest
from kus_bakisi.audio import (PushToTalk, Transcriber, resolve_model_dir, strip_wake_word, wer)
from kus_bakisi.config import Settings

WORDS = ("kuş bakışı", "kuşbakışı")


def test_strip_wake_word_keeps_rest_verbatim():
    assert strip_wake_word("Kuş Bakışı Google'a git", WORDS) == "Google'a git"
    assert strip_wake_word("KUŞ BAKIŞI, google'a git", WORDS) == "google'a git"
    assert strip_wake_word("kuşbakışı dur", WORDS) == "dur"


def test_strip_wake_word_none_and_empty():
    assert strip_wake_word("bugün hava güzel", WORDS) is None
    assert strip_wake_word("Kuş bakışı", WORDS) == ""
    assert strip_wake_word("", WORDS) is None
    assert strip_wake_word("kuş", WORDS) is None


def test_wer():
    assert wer("google a git", "google a git") == 0.0
    assert wer("google a git", "google git") == pytest.approx(1 / 3)
    assert wer("", "") == 0.0
    assert wer("a b", "") == 1.0


def test_push_to_talk_grace():
    t = {"now": 100.0}
    p = PushToTalk("f9", clock=lambda: t["now"], hook=False)
    assert not p.recently_held()
    p.press()
    assert p.held and p.recently_held()
    t["now"] = 110.0
    p.release()
    t["now"] = 111.0
    assert p.recently_held(grace=1.5)
    t["now"] = 112.0
    assert not p.recently_held(grace=1.5)


def test_resolve_model_dir(tmp_path, monkeypatch):
    assert resolve_model_dir(Settings(stt_model_dir=str(tmp_path))) == tmp_path
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert resolve_model_dir(Settings(stt_model="seda-v0.2")) == tmp_path / "KusBakisi" / "models" / "seda-v0.2"


def test_transcriber_missing_files_message(tmp_path):
    with pytest.raises(FileNotFoundError) as e:
        Transcriber(tmp_path)
    assert "encoder.int8.onnx" in str(e.value)


def test_accept_text_rules():
    from kus_bakisi.audio import accept_text
    stop = lambda t: t.strip().lower() == "dur"
    # sözsüz Dur her zaman geçer
    assert accept_text("dur", WORDS, False, stop) == "dur"
    # sözsüz sıradan cümle düşer
    assert accept_text("google'a git", WORDS, False, stop) is None
    # bas-konuş ya da uyandırma sözüyle geçer
    assert accept_text("google'a git", WORDS, True, stop) == "google'a git"
    assert accept_text("kuş bakışı google'a git", WORDS, False, stop) == "google'a git"
    # yalnızca uyandırma sözü: iletilecek bir şey yok
    assert accept_text("kuş bakışı", WORDS, False, None) is None


def test_partial_stop_is_immediate_but_partial_yes_is_not_consent():
    from kus_bakisi.__main__ import partial_handler

    class Voice:
        pending = True

    class App:
        def stop(self):
            events.append("stop")

    class Strip:
        def set(self, state, text):
            events.append((state, text))

    events = []
    voice = Voice()
    partial = partial_handler(App(), voice, Strip())
    partial("evet")
    assert not events
    partial("Dur!")
    assert events == ["stop"]
    voice.pending = False
    partial("şifrem gizli")
    assert "gizli" not in repr(events)

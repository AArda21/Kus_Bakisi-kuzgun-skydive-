import pytest

from kus_bakisi.commands import Command
from kus_bakisi.executors import StepResult
from kus_bakisi.pipeline import action_name
from kus_bakisi.summary import MAX_LEN, summarize

OK = StepResult(True)
ST = [(Command("open", "https://gizli-site.com/x?token=1"), OK), (Command("type", "parolam 1234"), OK)]


def test_four_states_have_distinct_sentences():
    out = {s: summarize(s, "", ST, action_name) for s in ("ok", "failed", "stopped", "declined", "denied")}
    assert out["stopped"] == "Durdurdum." and out["declined"].startswith("Onay vermedin")
    assert out["ok"].startswith("Yaptım") and out["failed"].startswith("Yapamadım")
    assert len(set(out.values())) == 5


def test_summary_never_contains_content():
    s = summarize("ok", "Tamam", ST, action_name)
    assert "gizli-site" not in s and "parolam" not in s and "token" not in s


def test_secret_in_message_is_dropped():
    s = summarize("failed", "kart numarası 4111 1111 1111 1111", [], action_name)
    assert "4111" not in s and s.startswith("Yapamadım")


def test_explanatory_note_kept_and_long_text_clipped():
    assert summarize("ok", "Okunan sonuç: 42", [], action_name) == "Okunan sonuç: 42"
    assert len(summarize("failed", "x " * 400, [], action_name)) <= MAX_LEN + 20


def test_repeated_actions_collapse_and_cap():
    steps = [(Command("scroll", "down"), OK)] * 5 + [(Command("open", "https://a.com"), OK)]
    assert summarize("ok", "", steps, action_name).count("sayfayı kaydırma") == 1


@pytest.mark.parametrize("status", ["ok", "failed"])
def test_empty_steps_generic(status):
    assert summarize(status, "", [], action_name) in {"Yaptım.", "Yapamadım."}


async def test_pipeline_reports_yaptim_without_content():
    from tests.test_pipeline import FakePlanner, mk, yes
    planner = FakePlanner([[Command("scroll", "down"), Command("open", "https://gizli-site.com/x"), Command("done")]])
    p, _, _ = mk(planner)
    r = await p.handle_text("sayfada bir şeyler yap lütfen", yes)
    assert r.status == "ok" and r.message.startswith("Yaptım") and "gizli-site" not in r.message


async def test_pipeline_denied_secret_text_keeps_reason_and_no_summary():
    from tests.test_pipeline import FakePlanner, mk, yes
    p, _, _ = mk(FakePlanner([[Command("done")]]))
    r = await p.handle_text("parolam 1234 yaz", yes)
    assert r.status == "denied" and not r.message.startswith("Yaptım")


async def test_stop_word_message_is_not_overwritten():
    from tests.test_pipeline import FakePlanner, mk, yes
    p, _, _ = mk(FakePlanner([[Command("done")]]))
    r = await p.handle_text("dur", yes)
    assert r.message == "Durduruldu" and r.status == "stopped"

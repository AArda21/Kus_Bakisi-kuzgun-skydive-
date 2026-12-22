import pytest

from kus_bakisi.commands import Command as C
from kus_bakisi.duzelt import Learned, fix_heard, parse_correction, parse_teach
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.planner import PlanCache, Planner, is_hard
from kus_bakisi.providers import EFFORT, reasoning_options
from kus_bakisi.router import route
from tests.test_pipeline import FakeDispatcher, no, yes
from tests.test_uzun_cumle import Chain, W, run


@pytest.mark.parametrize("a,b", [
    ("yutup aç kedi videosu ara", "youtube aç kedi videosu ara"), ("yutuba gir tarkan ara", "youtube'a gir tarkan ara"),
    ("krom ac", "chrome aç"), ("ekranimi izle arama kutusuna tikla kedi yaz", "ekranımı izle arama kutusuna tıkla kedi yaz"),
    ("yutup yaz", "yutup yaz"), ("yaz yutup çok güzel", "yaz yutup çok güzel"), ("arama kutusuna yutup yaz", "arama kutusuna yutup yaz"),
    ('"yutup" ara', '"yutup" ara'), ("sill şunu", "sill şunu"), ("gonder bunu", "gonder bunu"), ("krom jant ara", "krom jant ara"), ("google aç", "google aç")])
def test_fix_heard(a, b):
    assert fix_heard(a) == b


def test_teach_parsing():
    assert parse_teach("ders sitesi deyince eba'yı aç") == ("teach", "ders sitesi", "eba'yı aç")
    assert parse_teach("bunu öğren")[0] == "learn" and parse_teach("ders sitesi sözünü unut") == ("forget", "ders sitesi", "")
    assert parse_teach("google aç") is None and parse_teach("yaz annem gel deyince gittim") is None


@pytest.mark.parametrize("s", ["youtube'u aç sonra ben dur dersem durdur", "annem gel deyince gittim yaz", "ben dur dersem durdur",
                               "şu düğmeye tıkla deyince ekranı kaydır"])
def test_ordinary_sentences_are_not_teaching(s):
    assert parse_teach(s) is None


def test_meaning_is_not_trimmed():
    assert parse_teach("ders modu deyince üç işlem yap") == ("teach", "ders modu", "üç işlem yap")


async def test_corrected_stop_really_stops(tmp_path):
    _, disp, p = run(tmp_path, [])
    await p.handle_text("google aç", yes)
    stopped = []
    real = p.stop
    p.stop = lambda: (stopped.append(1), real())
    r = await p.handle_text("hayır durdur hepsini", yes)
    assert stopped and r.status == "stopped"


async def test_wrong_plan_is_not_cached(tmp_path):
    _, disp, p = run(tmp_path, ["open https://yanlis.com", "EKSİK: yanlış site", "done"])
    s = "bana şu bizim güzel siteyi getir"
    await p.handle_text(s, yes)
    assert not any(k.startswith("bana şu bizim") for k in p.planner.cache._data)


async def test_follow_up_without_any_model_stays_local(tmp_path):
    ch, disp, p = run(tmp_path, [])
    ch.providers = []
    await p.handle_text("youtube'da barış manço ara", yes)
    await p.handle_text("bir de tarkan ara", yes)
    assert len(disp.ran) == 2 and ch.users == []


@pytest.mark.parametrize("a,b", [("hayır ikinci videoyu aç", "ikinci videoyu aç"), ("yok öyle değil, ikinci videoyu aç demek istedim", "ikinci videoyu aç"),
                                 ("hayır", None), ("hayır gelemem yaz", None), ("hayır düğmesine bas", None), ("yanlış cevapları göster", None), ("yok artık daha neler", None),
                                 ("hayır selam yaz demek istedim", "selam yaz"), ("hayır dur", None), ("ikinci videoyu aç", None)])
def test_correction(a, b):
    assert parse_correction(a) == b


def test_learned_store(tmp_path):
    f = tmp_path / "o.json"
    s = Learned(f)
    assert "Öğrendim" in s.teach("Ders sitesi", "eba'yı aç") and Learned(f).apply("ders sitesi") == "eba'yı aç"
    for bad in ("dur", "evet", "tamam"):
        assert "değiştiremem" in s.teach(bad, "google aç")
    assert "öğrenmem" in s.teach("giriş sözü", "parolam 1234 yaz") and "1234" not in f.read_text(encoding="utf-8")
    assert s.forget("ders sitesi") == "Unuttum." and Learned(f).apply("ders sitesi") == "ders sitesi"
    f.write_text("bozuk", encoding="utf-8")
    assert Learned(f).listing().startswith("Henüz")


async def test_teach_then_use_and_risk_still_asks(tmp_path):
    ch, disp, p = run(tmp_path, [])
    await p.handle_text("kedi keyfi deyince youtube'da kedi videosu ara", yes)
    assert disp.ran == []
    await p.handle_text("kedi keyfi", yes)
    assert len(disp.ran) == 1 and disp.ran[0].verb in {"open", "search"}
    await p.handle_text("temizlik zamanı deyince pencereyi kapat", yes)
    r = await p.handle_text("temizlik zamanı", no)
    assert r.status == "declined" and C("window_close") not in disp.ran


async def test_correct_then_learn(tmp_path):
    ch, disp, p = run(tmp_path, ["open https://yanlis.com\ndone", "TAMAM", ])
    s = "bana şu bizim güzel siteyi getir"
    await p.handle_text(s, yes)
    p.planner.cache.put("bana şu bizim güzel siteyi getir|", [C("open", "https://yanlis.com")])
    await p.handle_text("hayır google aç demek istedim", yes)
    assert disp.ran[-1].verb == "open" and "google" in disp.ran[-1].arg
    assert p.planner.cache.get("bana şu bizim güzel siteyi getir|") is None
    assert "Öğrendim" in (await p.handle_text("bunu öğren", yes)).message
    await p.handle_text(s, yes)
    assert "google" in disp.ran[-1].arg


async def test_follow_up_gets_previous_request_but_not_for_training_provider(tmp_path):
    for trains in (False, True):
        ch, disp, p = run(tmp_path, ["open https://www.youtube.com/results?search_query=tarkan\ndone", "TAMAM"], trains=trains)
        await p.handle_text("youtube'da barış manço ara", yes)
        await p.handle_text("bir de tarkan ara", yes)
        assert disp.ran[-1].arg.endswith("tarkan")
        assert ("barış manço" in ch.users[0]) is (not trains)


async def test_unrelated_request_does_not_carry_history(tmp_path):
    ch, disp, p = run(tmp_path, ["done"])
    await p.handle_text("youtube'da barış manço ara", yes)
    await p.handle_text("bana güzel bir şeyler göster bakalım", yes)
    assert "barış" not in ch.users[0]


async def test_understood_line_is_shown_not_executed(tmp_path):
    ch, disp, p = run(tmp_path, ["# Anladım: YouTube'da kedi aramak\nopen https://www.youtube.com\ndone", "TAMAM"])
    seen = []
    p._on_event = lambda s, t: seen.append(t)
    r = await p.handle_text("youtube'u bana aç sonra güzelce kedi videosu ara ilk videoya tıkla", yes)
    assert "Anladım: YouTube'da kedi aramak" in seen and disp.ran == [C("open", "https://www.youtube.com")] and r.status == "ok"
    assert "# Anladım" in ch.users[0]


async def test_hard_sentence_thinks_more(tmp_path):
    got = []

    class E(Chain):
        async def stream(self, *a, **k):
            got.append(EFFORT.get())
            yield "done"
    pl = Planner(E([]), PlanCache(tmp_path / "c.json"))
    for s in ("haritayı göster", "youtubedan tarkan yok pardon barış manço aç"):
        async for _ in pl.plan(s, W().snapshot()):
            pass
    assert got == ["low", "medium"] and is_hard("google'ı değil youtube'u aç") and not is_hard("google aç")
    EFFORT.set("medium")
    assert reasoning_options("groq", "openai/gpt-oss-120b")["reasoning_effort"] == "medium"
    EFFORT.set("low")

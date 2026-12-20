import pytest
from kus_bakisi.commands import Command
from kus_bakisi.planner import PlanCache, Planner
from kus_bakisi.providers import AllProvidersFailed, ProviderChain
from kus_bakisi.state import ScreenState, TabInfo


class Fake:
    name, trains_on_data = "f", False

    def __init__(self, chunks, exc=None):
        self.chunks, self.exc, self.calls = chunks, exc, 0

    async def stream(self, system, user):
        self.calls += 1
        self.last_user = user
        for c in self.chunks:
            yield c
        if self.exc:
            raise self.exc


def mk(tmp_path, chunks, exc=None):
    p = Fake(chunks, exc)
    return p, Planner(ProviderChain([p]), PlanCache(tmp_path / "c.json"))


async def plan(planner, text="karmaşık iş", state=None, failure=None):
    return [c async for c in planner.plan(text, state or ScreenState([], []), failure)]


async def test_streams_commands_as_lines_complete(tmp_path):
    p, pl = mk(tmp_path, ["open https://you", "tube.com\nsea", "rch müzik\n"])
    it = pl.plan("x", ScreenState([], []))
    first = await it.__anext__()
    assert first == Command("open", "https://youtube.com")
    assert [c async for c in it] == [Command("search", "müzik")]


async def test_skips_garbage(tmp_path):
    _, pl = mk(tmp_path, ["Tabii! İşte adımlar:\nfly x\nopen https://a.com\n"])
    assert await plan(pl) == [Command("open", "https://a.com")]


async def test_last_line_without_newline(tmp_path):
    _, pl = mk(tmp_path, ["open https://a.com\nclose_tab"])
    assert await plan(pl) == [Command("open", "https://a.com"), Command("close_tab")]


async def test_cache_hit_skips_provider(tmp_path):
    p, pl = mk(tmp_path, ["open https://a.com\ndone\n"])
    await plan(pl)
    again = await plan(pl)
    assert p.calls == 1 and again[0] == Command("open", "https://a.com")


async def test_cache_persists_to_disk(tmp_path):
    p, pl = mk(tmp_path, ["open https://a.com\n"])
    await plan(pl)
    assert PlanCache(tmp_path / "c.json").get("karmaşık iş|") == [Command("open", "https://a.com")]


async def test_cache_not_written_on_failure(tmp_path):
    p, pl = mk(tmp_path, ["open https://a.com\n"], exc=AllProvidersFailed("x"))
    with pytest.raises(AllProvidersFailed):
        await plan(pl)
    assert PlanCache(tmp_path / "c.json").get("karmaşık iş|") is None


async def test_failure_replan_bypasses_cache_and_is_in_prompt(tmp_path):
    p, pl = mk(tmp_path, ["open https://a.com\n"])
    await plan(pl)
    await plan(pl, failure="click başarısız")
    assert p.calls == 2 and "click başarısız" in p.last_user


async def test_state_summary_in_prompt(tmp_path):
    p, pl = mk(tmp_path, ["done\n"])
    st = ScreenState([TabInfo("Google", "https://www.google.com/", True)], ["Not defteri"])
    await plan(pl, state=st)
    assert "Google" in p.last_user and "Not defteri" in p.last_user


def test_summary_limits_tabs():
    st = ScreenState([TabInfo(f"t{i}", f"https://a.com/{i}", i == 0) for i in range(30)], [])
    assert st.summary().count("\n") < 25 and "t0" in st.summary()


def test_cache_lru(tmp_path):
    c = PlanCache(tmp_path / "c.json", max_items=2)
    for k in "abc":
        c.put(k, [Command("done")])
    assert c.get("a") is None and c.get("c") == [Command("done")]


class Rec:
    def __init__(self, trains):
        self.name, self.trains_on_data, self.user = "r", trains, None

    async def stream(self, system, user):
        self.user = user
        yield "done\n"


@pytest.mark.parametrize("trains", [True, False])
async def test_screen_state_withheld_from_training_providers(tmp_path, trains):
    p = Rec(trains)
    planner = Planner(ProviderChain([p]), PlanCache(tmp_path / "c.json"))
    st = ScreenState([TabInfo("Banka Girişi", "https://banka.example/hesap", True)], ["Gizli pencere"])
    [c async for c in planner.plan("bir şey yap lütfen", st, failure="click A")]
    assert "bir şey yap lütfen" in p.user and "click" in p.user and ("click A" in p.user) is (not trains)
    leaked = "banka.example" in p.user or "Gizli pencere" in p.user
    assert leaked is (not trains)


@pytest.mark.parametrize("trains", [True, False])
async def test_observation_withheld_from_training_providers(tmp_path, trains):
    p = Rec(trains)
    planner = Planner(ProviderChain([p]), PlanCache(tmp_path / "c.json"))
    hist = [(Command("open", "https://a.com"), ""), (Command("read"), "GİZLİ SAYFA METNİ")]
    [c async for c in planner.plan("devam et lütfen", ScreenState([], []), history=hist)]
    assert "open" in p.user and ("https://a.com" in p.user) is (not trains)
    assert ("GİZLİ SAYFA METNİ" in p.user) is (not trains)


async def test_plan_with_read_or_history_not_cached(tmp_path):
    p, pl = mk(tmp_path, ["open https://a.com\nread\n"])
    await plan(pl)
    assert PlanCache(tmp_path / "c.json").get("karmaşık iş|") is None
    p2, pl2 = mk(tmp_path, ["open https://b.com\n"])
    [c async for c in pl2.plan("başka iş", ScreenState([], []), history=[(Command("read"), "x")])]
    assert PlanCache(tmp_path / "c.json").get("başka iş|") is None


async def test_hidden_observation_tells_training_provider_to_finish(tmp_path):
    p = Rec(True)
    planner = Planner(ProviderChain([p]), PlanCache(tmp_path / "c.json"))
    [c async for c in planner.plan("devam et lütfen", ScreenState([], []), history=[(Command("read"), "GİZLİ")])]
    assert "gizlilik nedeniyle" in p.user and "done" in p.user


async def test_hidden_note_not_sent_to_full_providers(tmp_path):
    p = Rec(False)
    planner = Planner(ProviderChain([p]), PlanCache(tmp_path / "c.json"))
    [c async for c in planner.plan("devam et lütfen", ScreenState([], []), history=[(Command("read"), "GÖRÜNÜR")])]
    assert "GÖRÜNÜR" in p.user and "gizlilik nedeniyle" not in p.user


async def test_failure_detail_not_sent_to_training_provider(tmp_path):
    for trains in (True, False):
        p = Rec(trains)
        planner = Planner(ProviderChain([p]), PlanCache(tmp_path / f"c{trains}.json"))
        [c async for c in planner.plan("devam et lütfen", ScreenState([], []), failure="click Gizli Düğme: sayfa metni")]
        assert ("Gizli Düğme" in p.user) is (not trains) and ("sayfa metni" in p.user) is (not trains)
        assert "click" in p.user


async def test_read_only_prompt_and_answer_not_cached(tmp_path):
    p, pl = mk(tmp_path, ["answer Kısa özet\n"])
    out = [c async for c in pl.plan("özetle", ScreenState())]
    assert out == [Command("answer", "Kısa özet")]
    assert PlanCache(tmp_path / "c.json").get("özetle|") is None

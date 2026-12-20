from kus_bakisi.commands import Command
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState, TabInfo
from kus_bakisi.verify import Expectation, expectation, met
from tests.test_pipeline import FakeDispatcher, FakePlanner, yes


def test_expectations_only_for_safe_steps():
    assert expectation(Command("launch", "notepad")).kind == "window"
    assert expectation(Command("open", "https://youtu.be/abc")) is None      # yönlendirme riski: doğrulanmaz
    assert expectation(Command("focus_window", "Word")).kind == "window"
    for c in (Command("click_name", "Sil"), Command("type", "x"), Command("scroll", "down"), Command("key", "ctrl+s"),
              Command("open", "javascript:alert(1)")):
        assert expectation(c) is None


def test_met_window_and_tab():
    e = expectation(Command("launch", "notepad"))
    assert met(e, ScreenState([], ["Adsız - Not Defteri"])) is True
    assert met(e, ScreenState([], ["Hesap Makinesi"])) is False
    assert met(e, ScreenState([], [])) is None                         # bilinmiyor: doğrulanamaz
    t = Expectation("tab_host", ("google.com",), "google")      # açık sekme denetimi (open için kullanılmıyor, yardımcı)
    assert met(t, ScreenState([TabInfo("G", "https://www.google.com/search?q=a", True)], [])) is True
    assert met(t, ScreenState([TabInfo("Y", "https://youtube.com/", True)], [])) is False
    assert met(t, ScreenState([], [])) is None


class SeqWatcher:
    """Her snapshot çağrısında sıradaki durumu verir (sonuncusu kalır)."""
    def __init__(self, states):
        self.states = list(states)

    def snapshot(self):
        return self.states.pop(0) if len(self.states) > 1 else self.states[0]


async def _nosleep(_):
    return None


def mkp(planner, watcher):
    disp = FakeDispatcher()
    return Pipeline(route, planner, disp, watcher, sleep=_nosleep), planner, disp


async def test_window_appears_after_wait_no_replan():
    gone, here = ScreenState([], ["Başka"]), ScreenState([], ["Adsız - Not Defteri"])
    planner = FakePlanner([[Command("launch", "notepad"), Command("done")]])
    p, _, disp = mkp(planner, SeqWatcher([gone, gone, here]))
    r = await p.handle_text("notepadi aç ve bir şeyler yapıp bitir lütfen", yes)
    assert planner.calls == 1 and r.status == "ok"


async def test_missing_window_triggers_replan_then_stops_after_two():
    state = ScreenState([], ["Başka pencere"])
    planner = FakePlanner([[Command("launch", "notepad")]])
    p, _, disp = mkp(planner, SeqWatcher([state]))
    r = await p.handle_text("notepadi aç ve bir şeyler yapıp bitir lütfen", yes)
    assert r.status == "failed" and planner.calls == 2 and "Beklenen sonuç" in r.message
    assert any("Beklenen sonuç görülmedi" in (f or "") for f in planner.failures)


async def test_unknown_state_is_not_treated_as_failure():
    planner = FakePlanner([[Command("launch", "notepad"), Command("done")]])
    p, _, _ = mkp(planner, SeqWatcher([ScreenState([], [])]))
    r = await p.handle_text("notepadi aç ve bir şeyler yapıp bitir lütfen", yes)
    assert planner.calls == 1 and r.status == "ok"

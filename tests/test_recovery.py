import pytest

from kus_bakisi import recovery
from kus_bakisi.commands import Command
from kus_bakisi.executors import StepResult
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.recovery import classify, recovery_for, security_dialog_open
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState
from tests.test_pipeline import FakePlanner, yes


@pytest.mark.parametrize("detail,cls", [
    ("'Kaydet' bulunamadı", "not_found"), ("zaman aşımı", "timeout"), ("Timeout waiting", "timeout"),
    ("öğe ekran dışı", "offscreen"), ("erişim reddedildi", "permission"), ("Access denied", "permission"),
    ("bir diyalog açık", "dialog"), ("hedef değişti", "focus"), ("şey oldu", "other"), ("", "other"),
])
def test_classify_table(detail, cls):
    assert classify(detail) == cls


def test_recovery_is_harmless_and_never_clicks():
    for cls in ("not_found", "timeout", "focus", "offscreen", "permission", "dialog", "other"):
        for verb in ("click_name", "focus_window", "list_controls", "type", "open"):
            for c in recovery_for(Command(verb, "x"), cls):
                assert c.verb in {"wait", "scroll"}
    assert recovery_for(Command("type", "x"), "not_found") == []          # yazma/geri alınamaz adım kurtarılmaz
    assert recovery_for(Command("click_name", "x"), "permission") == []


def test_security_dialog_detection():
    assert security_dialog_open(ScreenState([], ["Kullanıcı Hesabı Denetimi"]))
    assert security_dialog_open(ScreenState([], ["Chrome", "User Account Control"]))
    assert not security_dialog_open(ScreenState([], ["Not Defteri"])) and not security_dialog_open(ScreenState([], []))


class ScriptDisp:
    """click_name ilk çağrıda 'bulunamadı', sonra başarılı."""
    def __init__(self, results):
        self.ran, self.results = [], list(results)

    async def run(self, cmd):
        self.ran.append(cmd)
        if cmd.verb == "click_name" and self.results:
            r = self.results.pop(0)
            return r
        return StepResult(True)


class W:
    def __init__(self, windows=()):
        self.s = ScreenState([], list(windows))

    def snapshot(self):
        return self.s


def mkr(planner, disp, windows=()):
    return Pipeline(route, planner, disp, W(windows)), planner, disp


async def test_not_found_recovers_locally_once(monkeypatch):
    monkeypatch.setattr(recovery, "WAIT_SECONDS", "0.01")
    planner = FakePlanner([[Command("click_name", "Tamam"), Command("done")]])
    d = ScriptDisp([StepResult(False, "'Tamam' bulunamadı"), StepResult(True)])
    p, _, _ = mkr(planner, d)
    r = await p.handle_text("tamam düğmesine basıp işi bitir lütfen", yes)
    assert r.status == "ok" and planner.calls == 1
    assert [c.verb for c in d.ran].count("click_name") == 2
    assert [c.verb for c, _ in r.steps][:3] == ["click_name", "wait", "click_name"]   # kurtarma: yalnızca bekle, tıklama yok


async def test_second_not_found_goes_to_replan_not_endless(monkeypatch):
    monkeypatch.setattr(recovery, "WAIT_SECONDS", "0.01")
    planner = FakePlanner([[Command("click_name", "Tamam")]])
    d = ScriptDisp([StepResult(False, "'Tamam' bulunamadı")] * 10)
    p, _, _ = mkr(planner, d)
    await p.handle_text("tamam düğmesine basıp işi bitir lütfen", yes)
    assert [c.verb for c in d.ran].count("click_name") <= 4 and planner.calls <= 3


async def test_permission_error_stops_without_retry_or_replan():
    planner = FakePlanner([[Command("click_name", "Evet")]])
    d = ScriptDisp([StepResult(False, "erişim reddedildi")])
    p, _, _ = mkr(planner, d)
    r = await p.handle_text("evet düğmesine basıp işi bitir lütfen", yes)
    assert r.status == "failed" and "Ben dokunamam" in r.message
    assert [c.verb for c in d.ran].count("click_name") == 1 and planner.calls == 1


async def test_uac_window_blocks_every_step():
    planner = FakePlanner([[Command("click_name", "Evet"), Command("scroll", "down")]])
    d = ScriptDisp([])
    p, _, _ = mkr(planner, d, windows=["Kullanıcı Hesabı Denetimi"])
    r = await p.handle_text("bir şeyler yapıp işi bitir lütfen ve sonra kapat", yes)
    assert d.ran == [] and r.status == "failed" and "dokunamam" in r.message


async def test_uac_blocks_router_single_step_path_too():
    planner = FakePlanner([[Command("done")]])
    d = ScriptDisp([])
    p, _, _ = mkr(planner, d, windows=["User Account Control"])
    r = await p.handle_text("sekmeyi kapat", yes)           # yönlendirici tek adım
    assert d.ran == [] and r.status == "failed" and "dokunamam" in r.message and planner.calls == 0


async def test_total_recovery_cap(monkeypatch):
    monkeypatch.setattr(recovery, "WAIT_SECONDS", "0.01")
    cmds = [Command("click_name", f"Düğme{i}") for i in range(6)]
    planner = FakePlanner([cmds])
    d = ScriptDisp([StepResult(False, "bulunamadı")] * 50)
    p, _, _ = mkr(planner, d)
    r = await p.handle_text("düğmelere basıp işi bitir lütfen ve sonra kapat", yes)
    waits = [c.verb for c, _ in r.steps].count("wait")
    assert waits <= 3

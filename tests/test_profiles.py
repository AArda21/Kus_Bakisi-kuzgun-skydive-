import json

from kus_bakisi.commands import Command
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.profiles import MAX_FILE, Profiles
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState
from tests.test_pipeline import FakeDispatcher, FakePlanner, no, yes


def test_builtin_and_exe_specific():
    p = Profiles()
    assert p.lookup("notepad.exe", "Yeni belge") == [Command("key", "ctrl+n")]
    assert p.lookup("NOTEPAD.EXE", "yeni belge") == [Command("key", "ctrl+n")]
    assert p.lookup("chrome.exe", "yeni belge") is None                 # başka uygulamada geçerli değil
    assert p.lookup("", "yeni belge") is None and p.lookup("notepad.exe", "bilinmeyen") is None


def test_directory_profile_and_actions_whitelist(tmp_path):
    (tmp_path / "paint.json").write_text(json.dumps({"exe": "mspaint.exe", "commands": {
        "fırçayı aç": "click:Fırçalar", "geri al": "key:ctrl+z", "kabuk": "shell:calc.exe",
        "boş": "key:", "sayı": 5}}), encoding="utf-8")
    p = Profiles(tmp_path, builtin=False)
    assert p.lookup("mspaint.exe", "fırçayı aç") == [Command("click_name", "Fırçalar")]
    assert p.lookup("mspaint.exe", "geri al") == [Command("key", "ctrl+z")]
    for bad in ("kabuk", "boş", "sayı"):
        assert p.lookup("mspaint.exe", bad) is None                      # kabuk/program çalıştırma yok


def test_broken_and_oversized_files_ignored(tmp_path):
    (tmp_path / "a.json").write_text("{bozuk", encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps([1, 2]), encoding="utf-8")
    (tmp_path / "c.json").write_text(json.dumps({"exe": "x.exe", "commands": {"a": "key:f5"}, "pad": "x" * MAX_FILE}), encoding="utf-8")
    (tmp_path / "d.json").write_text(json.dumps({"exe": "ok.exe", "commands": {"yenile": "key:f5"}}), encoding="utf-8")
    p = Profiles(tmp_path, builtin=False)
    assert p.lookup("ok.exe", "yenile") == [Command("key", "f5")] and p.lookup("x.exe", "a") is None


class Native:
    def __init__(self, app):
        self.app = app

    def foreground_app(self):
        return self.app


class W:
    def snapshot(self):
        return ScreenState([], [])


def mk(app, profiles, planner=None):
    disp = FakeDispatcher()
    disp.native = Native(app)
    planner = planner or FakePlanner([[Command("done")]])
    return Pipeline(route, planner, disp, W(), profiles=profiles), planner, disp


async def test_profile_phrase_runs_without_model_in_matching_app():
    p, planner, disp = mk("notepad.exe", Profiles())
    r = await p.handle_text("yeni belge", yes)
    assert disp.ran == [Command("key", "ctrl+n")] and planner.calls == 0 and r.status == "ok"


async def test_other_app_falls_through_to_planner():
    p, planner, disp = mk("chrome.exe", Profiles())
    await p.handle_text("yeni belge", yes)
    assert disp.ran == [] and planner.calls == 1


async def test_destructive_profile_shortcut_still_asks_confirmation(tmp_path):
    (tmp_path / "x.json").write_text(json.dumps({"exe": "app.exe", "commands": {"hepsini temizle": "key:delete"}}), encoding="utf-8")
    prof = Profiles(tmp_path, builtin=False)
    p, _, disp = mk("app.exe", prof)
    r = await p.handle_text("hepsini temizle", no)
    assert disp.ran == [] and r.status == "declined"
    p2, _, disp2 = mk("app.exe", prof)
    await p2.handle_text("hepsini temizle", yes)
    assert disp2.ran == [Command("key", "delete")]


async def test_click_profile_with_risky_name_asks_confirmation(tmp_path):
    (tmp_path / "x.json").write_text(json.dumps({"exe": "app.exe", "commands": {
        "kaydı kaldır": "click:Sil", "gönderiyi yolla": "click:Gönder", "ödemeyi yap": "click:Öde",
        "tamamı onayla": "click:Tamam"}}), encoding="utf-8")
    prof = Profiles(tmp_path, builtin=False)
    for phrase in ("kaydı kaldır", "gönderiyi yolla", "ödemeyi yap"):
        p, _, disp = mk("app.exe", prof)
        r = await p.handle_text(phrase, no)
        assert disp.ran == [] and r.status == "declined", phrase
    p, _, disp = mk("app.exe", prof)
    await p.handle_text("tamamı onayla", no)                 # zararsız ad: onay gerekmez
    assert disp.ran == [Command("click_name", "Tamam")]

import asyncio

import pytest

from kus_bakisi.commands import Command, parse_line
from kus_bakisi.executors import Dispatcher, StepResult
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import is_read_only, route
from kus_bakisi.safety import check
from kus_bakisi.state import ScreenState
from kus_bakisi.workflows import Workflows, parse_workflow_command


# ---------- pencere yaslama
@pytest.mark.parametrize("text,keys", [
    ("pencereyi sola yasla", "win+left"), ("pencereyi sağa yasla", "win+right"),
    ("pencereyi büyüt", "win+up"), ("pencereyi küçült", "win+down"),
])
def test_window_snap_routes_to_safe_key(text, keys):
    cmds = route(text)
    assert cmds == [Command("key", keys)] and check(cmds[0]).action == "allow"


# ---------- içeriğe göre seçim
@pytest.mark.parametrize("text,target", [
    ("Giriş yap yazanı tıkla", "giriş yap"),
    ("lofi başlıklı videoyu aç", "lofi"),
    ("Daha fazla yazana tıkla", "daha fazla"),
])
def test_click_by_visible_text(text, target):
    assert route(text) == [Command("click", target)]


# ---------- hesap işlemleri: her zaman onay
@pytest.mark.parametrize("text,arg", [
    ("beğen", "like"), ("videoyu beğen", "like"), ("takip et", "follow"), ("abone ol", "follow"),
    ("videoyu kaydet", "save"), ("favorilere ekle", "save"),
])
def test_social_routes_and_requires_confirmation(text, arg):
    cmds = route(text)
    assert cmds == [Command("social", arg)] and check(cmds[0]).action == "confirm"


def test_social_bad_arg_denied():
    assert check(Command("social", "comment")).action == "deny"
    assert check(Command("social", "like now")).action == "deny"


# ---------- seçili metin
def test_selection_verb_parses_and_read_only_for_translate():
    assert parse_line("selection") == Command("selection", "")
    assert is_read_only("seçili yazıyı çevir") and is_read_only("seçili yazıyı açıkla")
    assert check(Command("selection")).action == "allow"


# ---------- zamanlayıcı
def test_timer_routes():
    assert route("10 dakika sonra sesi kapat") == [Command("later", "600 media mute")]
    assert route("30 saniye sonra sonraki video") == [Command("later", "30 media next")]
    assert route("2 saat sonra sayfayı yenile") == [Command("later", "7200 nav reload")]
    assert route("5 dakika sonra beni uyar") == [Command("later", "300 notify Süre doldu")]
    assert route("5 dakika sonra bana hatırlat: süt al") == [Command("later", "300 notify süt al")]
    assert route("zamanlayıcıları iptal et") == [Command("timers_cancel")]


def test_timer_safety():
    assert check(Command("later", "600 media mute")).action == "allow"
    assert check(Command("later", "60 click_at 1 1")).action == "deny"
    assert check(Command("later", "60 open https://a.com")).action == "allow"
    assert check(Command("later", "60 open file:///c:/x")).action == "deny"
    assert check(Command("later", "999999 media mute")).action == "deny"
    assert check(Command("later", "60 notify kart 4111 1111 1111 1111")).action == "deny"
    assert check(Command("later", "abc media mute")).action == "deny"
    assert check(Command("timers_cancel")).action == "allow"


class FW:
    def snapshot(self):
        return ScreenState([], [])


class Disp:
    def __init__(self):
        self.ran = []

    async def run(self, cmd):
        self.ran.append(cmd)
        return StepResult(True)

    async def preflight(self, cmd):
        from kus_bakisi.safety import Decision
        return Decision("allow")


async def yes(_):
    return True


def mkp(workflows=None):
    gate = asyncio.Event()
    slept = []

    async def sleep(s):
        slept.append(s)
        await gate.wait()
    events = []
    p = Pipeline(route, None, Disp(), FW(), on_event=lambda s, t: events.append((s, t)), sleep=sleep, workflows=workflows)
    return p, gate, slept, events


async def test_timer_fires_after_delay_and_runs_command():
    p, gate, slept, events = mkp()
    r = await p.handle_text("10 dakika sonra sesi kapat", yes)
    assert r.status == "ok"
    await asyncio.sleep(0)
    assert p.dispatcher.ran == [] and len(p.timers) == 1
    gate.set()
    await asyncio.sleep(0.05)
    assert p.dispatcher.ran == [Command("media", "mute")] and slept == [600.0]


async def test_stop_cancels_pending_timers():
    p, gate, slept, events = mkp()
    await p.handle_text("10 dakika sonra sesi kapat", yes)
    await p.handle_text("dur", yes)
    gate.set()
    await asyncio.sleep(0.05)
    assert p.dispatcher.ran == [] and not p.timers


async def test_timers_cancel_command_and_limit():
    p, gate, slept, events = mkp()
    for _ in range(10):
        await p.handle_text("10 dakika sonra sesi kapat", yes)
    r = await p.handle_text("10 dakika sonra sesi kapat", yes)
    assert len(p.timers) == 10 and "sınır" in r.message.lower()
    await p.handle_text("zamanlayıcıları iptal et", yes)
    assert not p.timers


async def test_reminder_emits_alert():
    p, gate, slept, events = mkp()
    await p.handle_text("5 dakika sonra bana hatırlat: süt al", yes)
    gate.set()
    await asyncio.sleep(0.05)
    assert ("alert", "süt al") in events and p.dispatcher.ran == []


# ---------- kayıtlı işler
def test_parse_workflow_commands():
    assert parse_workflow_command("ders modunu kaydet: Google'a git, sesi kapat") == ("save", "ders", "Google'a git, sesi kapat")
    assert parse_workflow_command("Ders modunu çalıştır") == ("run", "ders", "")
    assert parse_workflow_command("ders modunu sil") == ("delete", "ders", "")
    assert parse_workflow_command("kayıtlı işleri listele") == ("list", "", "")
    assert parse_workflow_command("Google'a git") is None


def test_workflow_store_roundtrip_and_limits(tmp_path):
    w = Workflows(tmp_path / "isler.json")
    assert w.save("ders", "Google'a git, sesi kapat")
    assert Workflows(tmp_path / "isler.json").get("ders") == "Google'a git, sesi kapat"
    assert not w.save("kart", "kart 4111 1111 1111 1111 yaz")        # hassas içerik kaydedilmez
    assert not w.save("x", "y modunu çalıştır")                        # iç içe iş yok
    assert not w.save("a" * 50, "Google'a git")
    assert w.delete("ders") and w.get("ders") is None


async def test_workflow_save_run_and_safety_still_applies(tmp_path):
    w = Workflows(tmp_path / "isler.json")
    p, gate, slept, events = mkp(w)
    r = await p.handle_text("ders modunu kaydet: Google'a git, sesi kapat", yes)
    assert r.status == "ok" and w.get("ders")
    assert p.dispatcher.ran == []
    r = await p.handle_text("ders modunu çalıştır", yes)
    assert [c.verb for c in p.dispatcher.ran] == ["open", "media"]
    w.save("tehlikeli", "parola yaz")  # saklama reddedilir; elle dosyaya yazılmış olsa bile çalışırken güvenlik kapısı var
    w._data["tehlikeli"] = "Ayarlar'ı aç"
    p.dispatcher.ran.clear()
    asked = []

    async def ask(reason):
        asked.append(reason)
        return False
    await p.handle_text("tehlikeli modunu çalıştır", ask)
    assert p.dispatcher.ran == [] and asked


async def test_workflow_unknown_name(tmp_path):
    p, gate, slept, events = mkp(Workflows(tmp_path / "isler.json"))
    r = await p.handle_text("yok modunu çalıştır", yes)
    assert "bulunamadı" in r.message


# ---------- chrome: social + selection
from test_chrome_executor import make  # noqa: E402


async def test_chrome_social_clicks_first_visible_matching_button():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    from test_chrome_executor import El
    hidden, shown = El(visible=False), El()
    page.role_map = {"like": [hidden, shown]}
    r = await ex.run(Command("social", "like"))
    assert r.ok and shown.clicked and not hidden.clicked


async def test_chrome_social_missing_button_fails():
    ex, st = make()
    await ex.connect()
    r = await ex.run(Command("social", "follow"))
    assert not r.ok and "bulunamadı" in r.detail


async def test_chrome_selection_returns_observation():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].pages[0].selection = "Seçili metin"
    r = await ex.run(Command("selection"))
    assert r.ok and "Seçili metin" in r.observation
    st["ctxs"][0].pages[0].selection = ""
    assert not (await ex.run(Command("selection"))).ok

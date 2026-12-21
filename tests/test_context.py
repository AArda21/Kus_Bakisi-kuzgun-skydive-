from kus_bakisi.commands import Command
from kus_bakisi.context import ASK, MAX_ENTITIES, ContextMemory, resolve
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState
from tests.test_pipeline import FakeDispatcher, FakePlanner, no, yes


def test_memory_cap_and_order():
    m = ContextMemory()
    for i in range(MAX_ENTITIES + 1):
        m.note(Command("open", f"https://s{i}.com/"))
    assert len(m.entities()) == MAX_ENTITIES and m.entities()[0][1] == "https://s1.com/"   # en eskisi düştü
    assert m.last() == ("url", f"https://s{MAX_ENTITIES}.com/")


def test_nothing_sensitive_is_remembered():
    m = ContextMemory()
    m.note(Command("type", "parolam 1234"))
    m.note(Command("clipboard_set", "gizli"))
    m.note(Command("open", "https://x.com/?token=abc123"))
    m.note(Command("open", "https://x.com/?access_token=abc"))
    m.note(Command("launch", "bilinmeyen_program"))
    assert m.entities() == []
    m.set_last_turn([Command("scroll", "down"), Command("type", "x")])     # içerik taşıyan adım: tekrarlanmaz
    assert m.last_turn == []


def test_resolve_table():
    m = ContextMemory()
    assert resolve("onu kapat", m) == ASK and resolve("aynısını yap", m) == ASK      # boş bellek: sor
    assert resolve("google aç", m) is None                                          # gönderme yok
    m.note(Command("launch", "notepad"))
    assert resolve("Onu kapat", m) == [Command("focus_window", "not defteri"), Command("window_close")]
    assert resolve("tekrar aç", m) == [Command("launch", "notepad")]
    m.note(Command("open", "https://a.com/"))
    assert resolve("onu kapat", m) == [Command("close_tab")] and resolve("onu tekrar aç", m) == [Command("open", "https://a.com/")]
    m.set_last_turn([Command("scroll", "down")])
    assert resolve("aynısını yap", m) == [Command("scroll", "down")]


class Native:
    def foreground_app(self):
        return ""


class W:
    def snapshot(self):
        return ScreenState([], [])


def mk():
    disp = FakeDispatcher()
    planner = FakePlanner([[Command("done")]])
    return Pipeline(route, planner, disp, W()), planner, disp


async def test_empty_memory_asks_and_does_nothing():
    p, planner, disp = mk()
    r = await p.handle_text("onu kapat", yes)
    assert disp.ran == [] and planner.calls == 0 and r.status == "failed" and "anlamadım" in r.message


async def test_open_then_close_it_requires_confirmation():
    p, _, disp = mk()
    await p.handle_text("not defterini aç", yes)
    assert disp.ran == [Command("launch", "notepad")]
    r = await p.handle_text("onu kapat", no)            # pencere kapatma geri alınamaz: onay şart
    assert r.status == "declined" and Command("window_close") not in disp.ran
    r2 = await p.handle_text("onu kapat", yes)
    assert Command("window_close") in disp.ran and r2.status == "ok"


async def test_repeat_same_does_not_repeat_typed_text():
    p, _, disp = mk()
    await p.handle_text("sayfayı aşağı kaydır", yes)
    await p.handle_text("aynısını yap", yes)
    assert disp.ran == [Command("scroll", "down")] * 2


async def test_sixth_entity_drops_oldest_in_pipeline():
    p, _, disp = mk()
    for i in range(6):
        p.ctx.note(Command("open", f"https://s{i}.com/"))
    assert [v for _, v in p.ctx.entities()][0] == "https://s1.com/"


def test_last_turn_skips_token_urls_and_paste_keys():
    m = ContextMemory()
    m.set_last_turn([Command("open", "https://x.com/?token=abc")])
    assert m.last_turn == []
    m.set_last_turn([Command("key", "ctrl+v")])
    assert m.last_turn == []
    m.set_last_turn([Command("open", "https://x.com/")])
    assert m.last_turn == [Command("open", "https://x.com/")]

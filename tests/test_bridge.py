import pytest

from kus_bakisi.bridge import ProjectMemory, run_relay
from kus_bakisi.commands import Command
from kus_bakisi.router import route
from kus_bakisi.safety import check
from test_extras import mkp, yes


class Ops:
    def __init__(self, replies):
        self.replies, self.sent, self.opened = list(replies), [], []

    async def open(self, who):
        self.opened.append(who)
        return who

    async def send(self, page, text):
        self.sent.append((page, text))

    async def read(self, page):
        return self.replies.pop(0)


async def rw(src, dst, text, topic):
    return f"[{src}->{dst}] özetle: {text[:10]}"


async def test_relay_alternates_and_rewrites_instead_of_copying():
    ops = Ops(["claude birinci cevap uzun", "gpt cevabı burada", "claude ikinci cevap", "gpt ikinci cevap"])
    r = await run_relay(ops, rw, "API tasarımı", "", 2, lambda: False, lambda *a: None)
    assert ops.opened == ["claude", "chatgpt"]
    who = [p for p, _ in ops.sent]
    assert who == ["claude", "chatgpt", "claude", "chatgpt"]
    assert "API tasarımı" in ops.sent[0][1]
    assert ops.sent[1][1] == "[claude->chatgpt] özetle: claude bir"
    assert ops.sent[2][1] == "[chatgpt->claude] özetle: gpt cevabı"
    assert "claude birinci cevap uzun" not in ops.sent[1][1]
    assert r.ok and len(r.transcript) == 4


async def test_relay_includes_project_context_in_first_message():
    ops = Ops(["a", "b"])
    await run_relay(ops, rw, "devam", "Proje: kuş bakışı. Notlar: x", 1, lambda: False, lambda *a: None)
    assert "kuş bakışı" in ops.sent[0][1]


async def test_relay_stops_when_user_says_stop():
    ops = Ops(["a", "b", "c", "d"])
    flag = {"n": 0}

    def stopped():
        flag["n"] += 1
        return flag["n"] > 3
    r = await run_relay(ops, rw, "konu", "", 3, stopped, lambda *a: None)
    assert r.stopped and len(ops.sent) < 5


async def test_relay_falls_back_when_rewriter_fails_or_empty():
    async def bad(*a):
        raise RuntimeError("x")

    async def empty(*a):
        return ""
    for fn in (bad, empty):
        ops = Ops(["merhaba ben claude", "gpt"])
        r = await run_relay(ops, fn, "konu", "", 1, lambda: False, lambda *a: None)
        assert r.ok and "merhaba ben claude" in ops.sent[1][1] and "claude" in ops.sent[1][1].lower()
        assert r.used_fallback


async def test_relay_aborts_on_secret_in_reply():
    ops = Ops(["kart 4111 1111 1111 1111 kullan", "x"])
    async def passthrough(s, d, t, topic):
        return t
    r = await run_relay(ops, passthrough, "konu", "", 1, lambda: False, lambda *a: None)
    assert not r.ok and "hassas" in r.message.lower() and len(ops.sent) == 1


async def test_relay_empty_reply_fails():
    ops = Ops([""])
    r = await run_relay(ops, rw, "konu", "", 1, lambda: False, lambda *a: None)
    assert not r.ok


def test_project_memory(tmp_path):
    m = ProjectMemory(tmp_path / "p.json")
    assert m.add_note("Kuş Bakışı", "Chrome testi bekliyor")
    assert not m.add_note("x", "kart 4111 1111 1111 1111")
    assert not m.add_note("x", "a" * 301)
    m.set_active("kuş bakışı")
    assert m.active == "kuş bakışı"
    m2 = ProjectMemory(tmp_path / "p.json")
    assert m2.notes("KUŞ BAKIŞI") == ["Chrome testi bekliyor"] and m2.active == "kuş bakışı"
    m2.add_log("kuş bakışı", "tur özeti")
    assert "tur özeti" in m2.context("kuş bakışı") and "Chrome testi" in m2.context("kuş bakışı")


@pytest.mark.parametrize("text,cmd", [
    ("claude ile gpt arası iletişim kur: Okul uygulaması için mimari", Command("relay", "3||Okul uygulaması için mimari")),
    ("Claude ve ChatGPT konuşsun: Hangi veritabanı?", Command("relay", "3||Hangi veritabanı?")),
    ("kuş bakışı projesini ilerlet", Command("relay", "3|kuş bakışı|")),
    ("bu projeyi ilerlet", Command("relay", "3||")),
    ("şu projeyi ilerlet", Command("relay", "3||")),
    ("proje belleğine ekle: kuş bakışı: Chrome testi bekliyor", Command("project_note", "kuş bakışı|Chrome testi bekliyor")),
    ("aktif proje kuş bakışı", Command("project_set", "kuş bakışı")),
    ("kuş bakışı projesini göster", Command("project_show", "kuş bakışı")),
    ("proje belleğini oku", Command("project_show", "")),
    ("youtubeta which house do you choose to relax videolarını kaydır",
     Command("yt_shorts", "which house do you choose to relax")),
    ("20 video kaydır", Command("swipe", "20 6")),
    ("10 video kaydır 4 saniyede bir", Command("swipe", "10 4")),
])
def test_routes(text, cmd):
    got = route(text)
    assert got is not None and cmd in got


def test_youtube_phrase_chains_shorts_and_swipe():
    assert route("youtubeta lofi videolarını kaydır") == [Command("yt_shorts", "lofi"), Command("swipe", "10 6")]


def test_safety():
    assert check(Command("relay", "3||konu")).action == "confirm"
    assert check(Command("relay", "6|a|b")).action == "confirm"
    for bad in ["7||x", "0||x", "3|x", "3||" + "a" * 501, "3||kart 4111 1111 1111 1111", "x||y", "3|" + "a" * 41 + "|y"]:
        assert check(Command("relay", bad)).action == "deny", bad
    assert check(Command("project_note", "a|merhaba")).action == "allow"
    assert check(Command("project_note", "a|kart 4111 1111 1111 1111")).action == "deny"
    assert check(Command("project_note", "merhaba")).action == "deny"
    assert check(Command("project_show", "")).action == "allow"
    assert check(Command("project_set", "kuş")).action == "allow"
    assert check(Command("yt_shorts", "lofi")).action == "allow"
    assert check(Command("yt_shorts", "kart 4111 1111 1111 1111")).action == "deny"
    assert check(Command("swipe", "20 6")).action == "allow"
    for bad in ["0 6", "51 6", "5 1", "5 61", "x"]:
        assert check(Command("swipe", bad)).action == "deny"


async def test_pipeline_project_commands_and_relay(tmp_path):
    p, gate, slept, events = mkp()
    p.projects = ProjectMemory(tmp_path / "p.json")
    calls = []

    async def relay_fn(topic, context, rounds, stopped, emit):
        from kus_bakisi.bridge import RelayResult
        calls.append((topic, context, rounds))
        return RelayResult(True, "Tur bitti", [("claude", "özet")], False)
    p.relay_fn = relay_fn
    await p.handle_text("proje belleğine ekle: kuş bakışı: Chrome testi bekliyor", yes)
    await p.handle_text("aktif proje kuş bakışı", yes)
    r = await p.handle_text("bu projeyi ilerlet", yes)
    assert calls and "Chrome testi bekliyor" in calls[0][1] and calls[0][2] == 3 and "ilerlet" in calls[0][0].lower()
    assert "Tur bitti" in r.message
    assert p.projects.notes("kuş bakışı") and "özet" in p.projects.context("kuş bakışı")
    r = await p.handle_text("proje belleğini oku", yes)
    assert "Chrome testi" in r.message


async def test_pipeline_relay_declined_does_nothing():
    p, gate, slept, events = mkp()
    called = []

    async def relay_fn(*a):
        called.append(1)
    p.relay_fn = relay_fn

    async def no(_):
        return False
    await p.handle_text("claude ile gpt arası iletişim kur: konu", no)
    assert not called


async def test_pipeline_relay_without_project_or_topic_fails_cleanly():
    p, gate, slept, events = mkp()
    from kus_bakisi.bridge import ProjectMemory as PM
    import tempfile, pathlib
    p.projects = PM(pathlib.Path(tempfile.mkdtemp()) / "p.json")
    p.relay_fn = None
    r = await p.handle_text("bu projeyi ilerlet", yes)
    assert r.status != "ok"

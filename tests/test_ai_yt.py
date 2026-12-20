import pytest

from kus_bakisi.commands import Command, parse_line, format_command
from kus_bakisi.router import route
from kus_bakisi.safety import check
from test_chrome_executor import make, El


@pytest.mark.parametrize("text,cmd", [
    ("youtube abonelikleri aç", Command("open", "https://www.youtube.com/feed/subscriptions")),
    ("youtube geçmişi", Command("open", "https://www.youtube.com/feed/history")),
    ("izleme listemi aç", Command("open", "https://www.youtube.com/playlist?list=WL")),
    ("beğendiğim videoları aç", Command("open", "https://www.youtube.com/playlist?list=LL")),
    ("youtube studio aç", Command("open", "https://studio.youtube.com")),
    ("reklamı geç", Command("yt", "skip_ad")), ("altyazıyı aç", Command("yt", "captions")),
    ("altyazıyı kapat", Command("yt", "captions")), ("sinema modu", Command("yt", "theater")),
    ("mini oynatıcı", Command("yt", "mini")), ("yorumlara in", Command("yt", "comments")),
    ("kanala git", Command("yt", "channel")),
    ("claude'u aç", Command("open", "https://claude.ai/new")),
    ("chatgpt'yi aç", Command("open", "https://chatgpt.com")),
    ("claude projeleri aç", Command("open", "https://claude.ai/projects")),
    ("Claude'a sor: Fotosentez nedir, kısaca?", Command("ask", "claude Fotosentez nedir, kısaca?")),
    ("chatgpt'ye sor: 5 sınıf için soru yaz", Command("ask", "chatgpt 5 sınıf için soru yaz")),
    ("seçili yazıyı claude'a gönder", Command("ask", "claude @secili")),
    ("bu sayfayı chatgpt'ye özetlet", Command("ask", "chatgpt @sayfa")),
])
def test_routes(text, cmd):
    assert route(text) == [cmd]


def test_ask_always_confirms_and_validates():
    assert check(Command("ask", "claude Merhaba")).action == "confirm"
    assert check(Command("ask", "chatgpt @sayfa")).action == "confirm"
    assert check(Command("ask", "gemini Merhaba")).action == "deny"
    assert check(Command("ask", "claude")).action == "deny"
    assert check(Command("ask", "claude " + "a" * 1001)).action == "deny"
    assert check(Command("ask", "claude kartım 4111 1111 1111 1111")).action == "deny"
    assert check(Command("ask", "claude parolam şudur")).action == "deny"


def test_yt_safety_and_roundtrip():
    for a in ["skip_ad", "captions", "theater", "mini", "comments", "channel"]:
        assert check(Command("yt", a)).action == "allow"
        assert parse_line(format_command(Command("yt", a))) == Command("yt", a)
    assert check(Command("yt", "x")).action == "deny"


async def test_yt_keys_only_on_youtube():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.url = "https://www.youtube.com/watch?v=a"
    assert (await ex.run(Command("yt", "captions"))).ok and page.keyboard.pressed[-1] == "c"
    assert (await ex.run(Command("yt", "theater"))).ok and page.keyboard.pressed[-1] == "t"
    assert (await ex.run(Command("yt", "mini"))).ok and page.keyboard.pressed[-1] == "i"
    page.url = "https://example.com"
    r = await ex.run(Command("yt", "captions"))
    assert not r.ok


async def test_yt_skip_ad_clicks_only_visible_button():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.url = "https://www.youtube.com/watch?v=a"
    assert not (await ex.run(Command("yt", "skip_ad"))).ok          # reklam yok
    btn = El()
    page.sel_map[".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern"] = [btn]
    assert (await ex.run(Command("yt", "skip_ad"))).ok and btn.clicked


async def test_ask_types_and_sends_in_new_tab():
    ex, st = make()
    await ex.connect()
    ctx = st["ctxs"][0]
    n = len(ctx.pages)
    r = await ex.run(Command("ask", "claude Merhaba dünya"))
    assert r.ok and len(ctx.pages) == n + 1
    new = ctx.pages[-1]
    assert new.gotos == ["https://claude.ai/new"]
    assert new.inserted == ["Merhaba dünya"] and new.keyboard.pressed[-1] == "Enter"


async def test_ask_uses_selection_and_refuses_secrets():
    ex, st = make()
    await ex.connect()
    ctx = st["ctxs"][0]
    ctx.pages[0].selection = "Bu bir ders notu"
    assert (await ex.run(Command("ask", "chatgpt @secili"))).ok
    assert ctx.pages[-1].inserted == ["Bu bir ders notu"]
    ctx.pages[-1].selection = "kart 4111 1111 1111 1111"
    r = await ex.run(Command("ask", "chatgpt @secili"))
    assert not r.ok and "gönderilmez" in r.detail.lower() or "yazılmaz" in r.detail.lower()
    ctx.pages[-1].selection = ""
    assert not (await ex.run(Command("ask", "chatgpt @secili"))).ok


async def test_ask_fails_when_no_input_box():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].no_box = True
    r = await ex.run(Command("ask", "claude Merhaba"))
    assert not r.ok and "oturum" in r.detail.lower()

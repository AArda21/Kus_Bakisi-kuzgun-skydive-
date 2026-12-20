import pytest

from kus_bakisi.commands import Command
from test_chrome_executor import make, El


async def test_yt_shorts_opens_search_and_clicks_first_short():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    btn = El()
    page.sel_map['a[href^="/shorts/"]'] = [btn]
    r = await ex.run(Command("yt_shorts", "which house do you choose to relax"))
    assert r.ok and btn.clicked
    assert page.gotos[-1] == "https://www.youtube.com/results?search_query=which%20house%20do%20you%20choose%20to%20relax%20%23shorts"
    page.sel_map.clear()
    r = await ex.run(Command("yt_shorts", "yok"))
    assert not r.ok and "short" in r.detail.lower()


async def test_swipe_presses_next_key_n_times_with_pause():
    ex, st = make()
    await ex.connect()
    slept = []

    async def sl(s):
        slept.append(s)
    ex._sleep = sl
    page = st["ctxs"][0].pages[0]
    page.url = "https://www.youtube.com/shorts/abc"
    r = await ex.run(Command("swipe", "3 5"))
    assert r.ok and page.keyboard.pressed == ["ArrowDown"] * 3 and slept == [5.0] * 3
    page.url = "https://example.com"
    assert not (await ex.run(Command("swipe", "3 5"))).ok


async def test_ai_ops_open_send_read_wait_until_stable():
    ex, st = make()
    await ex.connect()
    slept = []

    async def sl(s):
        slept.append(s)
    ex._sleep = sl
    ctx = st["ctxs"][0]
    page = await ex.ai_open("chatgpt")
    assert page.gotos == ["https://chatgpt.com"] and ctx.pages[-1] is page
    await ex.ai_send(page, "Merhaba")
    assert page.inserted == ["Merhaba"] and page.keyboard.pressed[-1] == "Enter"
    page.reply_seq = [{"text": "Mer", "busy": True}, {"text": "Merhaba dün", "busy": True},
                      {"text": "Merhaba dünya", "busy": False}, {"text": "Merhaba dünya", "busy": False}]
    assert await ex.ai_read(page, "chatgpt") == "Merhaba dünya"


async def test_ai_read_times_out_with_empty_text():
    ex, st = make()
    await ex.connect()

    async def sl(s):
        pass
    ex._sleep = sl
    page = await ex.ai_open("claude")
    page.reply_seq = [{"text": "", "busy": False}]
    assert await ex.ai_read(page, "claude", timeout=10) == ""

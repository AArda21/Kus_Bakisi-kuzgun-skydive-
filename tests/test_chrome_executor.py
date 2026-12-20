import pytest
from kus_bakisi.commands import Command
from kus_bakisi.config import Settings
from kus_bakisi.executors import StepResult
from kus_bakisi.executors.chrome import ChromeExecutor, chrome_version, read_devtools_active_port


class TargetClosedError(Exception):
    pass


class El:
    def __init__(self, visible=True):
        self.visible, self.clicked = visible, False

    async def evaluate(self, js):
        return ["Başlık", "https://www.youtube.com/watch?v=example", False, 100, 200]

    async def is_visible(self):
        return self.visible

    async def click(self):
        self.clicked = True


class Loc:
    def __init__(self, items):
        self.items = items

    async def count(self):
        return len(self.items)

    def nth(self, i):
        return self.items[i]


class Kb:
    def __init__(self, page=None):
        self.page = page
        self.typed, self.pressed = [], []

    async def type(self, t):
        self.typed.append(t)

    async def insert_text(self, t):
        self.page.inserted.append(t)

    async def press(self, k):
        self.pressed.append(k)


class Mouse:
    def __init__(self):
        self.wheels = []

    async def wheel(self, x, y):
        self.wheels.append((x, y))


class Page:
    def __init__(self, ctx, url="about:blank", title=""):
        self.ctx, self.url, self._title = ctx, url, title
        self.gotos, self.text_map, self.sel_map = [], {}, {}
        self.keyboard, self.mouse, self.active_type, self.fail = Kb(self), Mouse(), "text", None
        self.inserted = []
        self.reply_seq = []
        self.fronted = False
        self.read_data = {}
        self.active_id = "first"
        self.disposed = False
        self.media_calls, self.media_result, self.navs, self.scrolled = [], "ok", [], []
        self.role_map, self.selection = {}, ""

    def get_by_role(self, role, name=None):
        import re
        key = "like" if name is not None and name.search("Beğen") else "follow" if name is not None and name.search("Takip et") else "save"
        return Loc(self.role_map.get(key, []))

    async def wait_for_selector(self, sel, **kw):
        if getattr(self.ctx, "no_box", False):
            raise TimeoutError("yok")

    async def click(self, sel, **kw):
        pass

    async def go_back(self, **kw):
        self.navs.append("back")

    async def go_forward(self, **kw):
        self.navs.append("forward")

    async def reload(self, **kw):
        self.navs.append("reload")

    async def evaluate_handle(self, script):
        assert "activeElement" in script
        original = self.active_id
        page = self

        class Handle:
            async def evaluate(self, js):
                assert "activeElement" in js
                return page.active_type if page.active_id == original else "unknown"

            async def dispose(self):
                page.disposed = True

        return Handle()

    async def goto(self, url, **kwargs):
        if self.fail:
            raise self.fail
        self.url = url
        self.gotos.append(url)

    def get_by_text(self, t, exact=False):
        return Loc(self.text_map.get(t, []))

    def locator(self, sel):
        return Loc(self.sel_map.get(sel, []))

    async def evaluate(self, js, arg=None):
        if "/*media*/" in js:
            self.media_calls.append(arg)
            return self.media_result
        if "/*reply*/" in js:
            seq = self.reply_seq or [{"text": "", "busy": False}]
            return seq.pop(0) if len(seq) > 1 else seq[0]
        if "getSelection" in js:
            return self.selection
        if "scrollTo" in js:
            self.scrolled.append(js)
            return None
        if "querySelectorAll" in js:
            return self.read_data
        return self.active_type

    async def title(self):
        return self._title

    async def bring_to_front(self):
        self.fronted = True

    async def close(self):
        self.ctx.pages.remove(self)


class Ctx:
    def __init__(self):
        self.pages = []

    async def new_page(self):
        p = Page(self)
        self.pages.append(p)
        return p


def make(version=144, active="ws://x", attach_fail=0):
    state = {"attach": [], "ctxs": []}

    async def attach(endpoint):
        state["attach"].append(endpoint)
        if len(state["attach"]) <= attach_fail:
            raise ConnectionError("no")
        ctx = Ctx()
        ctx.pages.append(Page(ctx, "https://google.com", "Google"))
        state["ctxs"].append(ctx)
        return ctx

    async def launch():
        state["launched"] = True

    ex = ChromeExecutor(Settings(), attach=attach, launch=launch,
                        version_fn=lambda: version, activeport_fn=lambda: active)
    return ex, state


async def test_mode_auto_when_144_and_port_file():
    ex, st = make()
    await ex.connect()
    assert ex.mode == "auto" and st["attach"] == ["ws://x"]


async def test_mode_separate_when_no_version():
    ex, st = make(version=None, attach_fail=1)
    await ex.connect()
    assert ex.mode == "separate" and st.get("launched")


async def test_mode_port_when_reachable():
    ex, st = make(version=None)
    await ex.connect()
    assert ex.mode == "port" and st["attach"] == ["http://127.0.0.1:9222"]


async def test_search_navigates_current_page():
    ex, st = make()
    r = await ex.run(Command("search", "kedi videoları"))
    assert r.ok
    assert st["ctxs"][0].pages[0].gotos == ["https://www.google.com/search?q=kedi%20videolar%C4%B1"]


async def test_open_uses_new_tab_unless_blank():
    ex, st = make()
    await ex.run(Command("open", "https://github.com"))
    pages = st["ctxs"][0].pages
    assert len(pages) == 2 and pages[1].gotos == ["https://github.com"]


async def test_click_nth():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    els = [El(), El()]
    page.sel_map["#search a:has(h3)"] = els
    assert (await ex.run(Command("click_nth", "2"))).ok and els[1].clicked and not els[0].clicked
    r = await ex.run(Command("click_nth", "5"))
    assert not r.ok


async def test_click_text_picks_first_visible_and_reports_missing():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    hidden, shown = El(False), El(True)
    page.text_map["Giriş"] = [hidden, shown]
    assert (await ex.run(Command("click", "Giriş"))).ok and shown.clicked and not hidden.clicked
    r = await ex.run(Command("click", "Yok böyle"))
    assert not r.ok and "Yok böyle" in r.detail


async def test_type_refused_in_password_field():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.active_type = "password"
    r = await ex.run(Command("type", "abc"))
    assert not r.ok and page.keyboard.typed == []
    page.active_type = "text"
    assert (await ex.run(Command("type", "abc"))).ok and "".join(page.keyboard.typed) == "abc"


async def test_switch_tab_and_close_tab():
    ex, st = make()
    await ex.connect()
    ctx = st["ctxs"][0]
    gh = Page(ctx, "https://github.com/x", "GitHub")
    ctx.pages.append(gh)
    assert (await ex.run(Command("switch_tab", "github"))).ok and gh.fronted
    assert (await ex.run(Command("close_tab"))).ok and gh not in ctx.pages
    assert not (await ex.run(Command("switch_tab", "yokyok"))).ok


async def test_scroll():
    ex, st = make()
    await ex.connect()
    await ex.run(Command("scroll", "down"))
    await ex.run(Command("scroll", "up"))
    w = st["ctxs"][0].pages[0].mouse.wheels
    assert w[0][1] > 0 > w[1][1]


async def test_tabs_listing():
    ex, st = make()
    await ex.connect()
    tabs = await ex.tabs()
    assert tabs[0].title == "Google" and tabs[0].active


async def test_reconnects_once_after_disconnect():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].pages[0].fail = TargetClosedError("Target closed")
    r = await ex.run(Command("search", "x"))
    assert r.ok and len(st["attach"]) == 2


async def test_gives_up_when_reconnect_fails():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].pages[0].fail = TargetClosedError("Target closed")
    st["attach"].extend([None] * 0)

    async def bad_attach(e):
        raise ConnectionError("down")
    ex._attach = bad_attach
    ex._launch = lambda: bad_attach("x")
    r = await ex.run(Command("search", "x"))
    assert not r.ok and "bağlanılamadı" in r.detail


async def test_unknown_verb_not_ok():
    ex, _ = make()
    assert not (await ex.run(Command("launch", "calc"))).ok


def test_chrome_version_none_off_windows():
    assert chrome_version() is None


def test_read_devtools_active_port(tmp_path):
    f = tmp_path / "DevToolsActivePort"
    f.write_text("9333\n/devtools/browser/abc-123\n")
    assert read_devtools_active_port(f) == "ws://127.0.0.1:9333/devtools/browser/abc-123"
    assert read_devtools_active_port(tmp_path / "yok") is None


async def test_open_schemeless_gets_https():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].pages[0].url = "about:blank"
    await ex.run(Command("open", "github.com"))
    assert st["ctxs"][0].pages[0].gotos == ["https://github.com"]


async def test_read_returns_observation():
    ex, st = make()
    await ex.connect()
    st["ctxs"][0].pages[0].read_data = {"title": "Haber", "url": "https://h.com", "text": "Merhaba dünya " * 500,
                                       "items": ["a | Giriş", "button | Ara"]}
    r = await ex.run(Command("read"))
    assert r.ok and "Haber" in r.observation and "button | Ara" in r.observation and len(r.observation) < 3600


def test_format_observation_handles_missing_fields():
    from kus_bakisi.executors.chrome import format_observation
    assert "Sayfa" in format_observation({})


async def test_disconnect_during_submit_must_not_repeat_click():
    ex, st = make()
    await ex.connect()
    button = El()

    async def disconnected():
        raise TargetClosedError("closed")

    button.click = disconnected
    st["ctxs"][0].pages[0].text_map["Gönder"] = [button]
    assert not (await ex.run(Command("click", "Gönder"))).ok
    assert len(st["attach"]) == 1


async def test_voice_youtube_second_video_without_planner():
    from kus_bakisi.pipeline import Pipeline
    from kus_bakisi.router import route
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    videos = [El(), El()]
    page.sel_map["ytd-video-renderer a#video-title"] = videos
    page.url = "about:blank"

    async def search(url, **kwargs):
        page.url = url

    page.goto = search
    p = Pipeline(route, None, ex, None)
    r = await p.handle_text("YouTube'a gir, lofi müzik ara, ikinci sonucu aç", None)
    assert r.source == "router" and videos[1].clicked and not videos[0].clicked


def test_read_script_ignores_field_values():
    from kus_bakisi.executors.chrome import READ_JS
    assert "e.value" not in READ_JS and "password" in READ_JS


async def test_disconnect_does_not_close_user_tabs():
    ex, st = make()
    await ex.connect()
    ctx = st["ctxs"][0]
    await ex.disconnect()
    assert await ex.tabs() == [] and len(ctx.pages) == 1


@pytest.mark.parametrize("field", ["password", "iframe", "unknown", "hidden", "file"])
async def test_untrusted_active_target_prevents_typing(field):
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.active_type = field
    assert not (await ex.run(Command("type", "abc"))).ok and not page.keyboard.typed


async def test_no_sensitive_content_in_web_fields_even_without_planner():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    assert not (await ex.run(Command("type", "4111 1111 1111 1111"))).ok and not page.keyboard.typed


async def test_confirmation_bound_to_actual_browser_target():
    from kus_bakisi.executors import Dispatcher
    from kus_bakisi.pipeline import Pipeline
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    button = El()
    page.text_map["Devam"] = [button]

    async def evaluate(script):
        return ["Ödeme yap", "/checkout", False, 10, 20]

    button.evaluate = evaluate
    asked = []

    async def confirm(reason):
        asked.append(reason)
        page.url = "https://example.org/changed"
        return True

    p = Pipeline(lambda t: [Command("click", "Devam")], None, Dispatcher(ex, None), None)
    report = await p.handle_text("devam", confirm)
    assert asked and report.status == "denied" and not button.clicked


async def test_youtube_search_reuses_site_tab_and_waits_for_dom():
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.url = "https://www.youtube.com/"
    events = []

    async def goto(url, **kwargs):
        events.append((url, kwargs))

    page.goto = goto
    url = "https://www.youtube.com/results?search_query=muzik"
    await ex.run(Command("open", url))
    assert len(st["ctxs"][0].pages) == 1 and events == [(url, {"wait_until": "domcontentloaded"})]


@pytest.mark.parametrize("next_type", ["password", "text"])
async def test_focus_switch_during_typing_stops_remaining_characters(next_type):
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    typed = []

    async def type_and_switch(text):
        for char in text:
            typed.append((page.active_id, char))
            page.active_id = "second"
            page.active_type = next_type

    page.keyboard.type = type_and_switch
    result = await ex.run(Command("type", "çığ"))
    assert typed == [("first", "ç")]
    assert not result.ok and not result.retryable and page.disposed


async def _at(url):
    ex, st = make()
    await ex.connect()
    page = st["ctxs"][0].pages[0]
    page.url = url
    return ex, page


@pytest.mark.parametrize("url,nxt,prev", [
    ("https://www.youtube.com/shorts/abc", "ArrowDown", "ArrowUp"),
    ("https://www.tiktok.com/@x/video/1", "ArrowDown", "ArrowUp"),
    ("https://www.youtube.com/watch?v=abc", "Shift+N", "Shift+P"),
])
async def test_media_next_prev_per_site(url, nxt, prev):
    ex, page = await _at(url)
    assert (await ex.run(Command("media", "next"))).ok
    assert (await ex.run(Command("media", "prev"))).ok
    assert page.keyboard.pressed == [nxt, prev]


async def test_media_next_unknown_site_fails_without_keys():
    ex, page = await _at("https://example.com/")
    r = await ex.run(Command("media", "next"))
    assert not r.ok and page.keyboard.pressed == []


async def test_media_js_actions():
    ex, page = await _at("https://example.com/")
    for arg in ("pause", "play", "toggle", "mute", "unmute", "seek -10", "seek 30", "speed 1.5"):
        assert (await ex.run(Command("media", arg))).ok, arg
    assert page.media_calls == [["pause", None], ["play", None], ["toggle", None], ["mute", None],
                                ["unmute", None], ["seek", -10.0], ["seek", 30.0], ["speed", 1.5]]


async def test_media_without_video_reports_it():
    ex, page = await _at("https://example.com/")
    page.media_result = "yok"
    r = await ex.run(Command("media", "pause"))
    assert not r.ok and "video" in r.detail


async def test_media_fullscreen_uses_f_key():
    ex, page = await _at("https://www.youtube.com/watch?v=abc")
    assert (await ex.run(Command("media", "fullscreen"))).ok and page.keyboard.pressed == ["f"]


async def test_nav_commands():
    ex, page = await _at("https://example.com/")
    for arg in ("back", "forward", "reload", "top", "bottom"):
        assert (await ex.run(Command("nav", arg))).ok, arg
    assert page.navs == ["back", "forward", "reload"] and len(page.scrolled) == 2

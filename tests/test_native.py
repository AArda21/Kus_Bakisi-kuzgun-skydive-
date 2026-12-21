import pytest

from kus_bakisi.commands import Command, parse_line
from kus_bakisi.executors import Dispatcher, StepResult
from kus_bakisi.executors.native import ElementInfo, FailSafeAbort, NativeExecutor, move_duration
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route
from kus_bakisi.safety import Decision, check
from kus_bakisi.state import ScreenState


class FakeBackend:
    def __init__(self):
        self.calls = []
        self.pos = (50, 60)
        self.under = None          # imlecin altındaki öğe
        self.focused = ElementInfo("Arama kutusu", control_type="Edit")
        self.controls = {"Tamam": (300, 400)}
        self.fail_safe = False
        self.windows = {"not defteri"}

    def screen_size(self):
        return (1920, 1080)

    def position(self):
        return self.pos

    def move(self, x, y, duration):
        if self.fail_safe:
            raise FailSafeAbort()
        self.calls.append(("move", x, y))
        self.pos = (x, y)

    def click(self, button, clicks):
        self.calls.append(("click", button, clicks))

    def write(self, text):
        self.calls.append(("write", text))

    def element_at(self, x, y):
        return self.under

    def focused_element(self):
        return self.focused

    def find_control(self, name):
        return self.controls.get(name)

    def focus_window(self, part):
        return part.lower() in self.windows

    def drag(self, x1, y1, x2, y2, duration):
        self.calls.append(("drag", x1, y1, x2, y2))

    def wheel(self, clicks):
        self.calls.append(("wheel", clicks))

    def list_controls(self):
        return ["Button | Tamam", "Edit | Arama kutusu"]


def mk():
    b = FakeBackend()
    return NativeExecutor(b), b


def test_move_duration_bounds():
    assert 0 < move_duration(0) <= move_duration(500) <= move_duration(10**6) <= 0.4


async def test_click_at_moves_then_clicks():
    ex, b = mk()
    r = await ex.run(Command("click_at", "100 200"))
    assert r.ok and b.calls == [("move", 100, 200), ("click", "left", 1)]


async def test_double_right_and_here():
    ex, b = mk()
    await ex.run(Command("double_click_at", "10 20"))
    await ex.run(Command("right_click_at", "here"))
    await ex.run(Command("mouse_move", "5 6"))
    assert b.calls == [("move", 10, 20), ("click", "left", 2), ("click", "right", 1), ("move", 5, 6)]


@pytest.mark.parametrize("arg", ["-1 5", "1920 10", "10 1080", "abc", "10", "1 2 3"])
async def test_bad_or_offscreen_coordinates(arg):
    ex, b = mk()
    r = await ex.run(Command("click_at", arg))
    assert not r.ok and b.calls == []


async def test_type_native_keeps_turkish_chars():
    ex, b = mk()
    r = await ex.run(Command("type_native", "çğıöşü İĞÜŞÖÇ merhaba"))
    assert r.ok and b.calls == [("write", "çğıöşü İĞÜŞÖÇ merhaba")]


async def test_failsafe_aborts():
    ex, b = mk()
    b.fail_safe = True
    r = await ex.run(Command("click_at", "10 10"))
    assert not r.ok and r.abort


async def test_click_name_found_and_missing():
    ex, b = mk()
    assert (await ex.run(Command("click_name", "Tamam"))).ok
    assert b.calls == [("move", 300, 400), ("click", "left", 1)]
    r = await ex.run(Command("click_name", "Yok"))
    assert not r.ok and "bulunamadı" in r.detail


async def test_list_controls_and_focus_window():
    ex, b = mk()
    r = await ex.run(Command("list_controls"))
    assert r.ok and "Edit | Arama kutusu" in r.observation
    assert (await ex.run(Command("focus_window", "Not Defteri"))).ok
    assert not (await ex.run(Command("focus_window", "yok"))).ok


async def test_preflight_type_native():
    ex, b = mk()
    assert (await ex.preflight(Command("type_native", "merhaba"))).action == "allow"
    b.focused = ElementInfo("Parola", is_password=True)
    assert (await ex.preflight(Command("type_native", "merhaba"))).action == "deny"
    b.focused = None
    assert (await ex.preflight(Command("type_native", "merhaba"))).action == "confirm"
    for ct in ("Document", "Pane", "Custom", ""):
        b.focused = ElementInfo("x", control_type=ct)
        assert (await ex.preflight(Command("type_native", "merhaba"))).action == "confirm", ct
    for ct in ("Edit", "ComboBox", "50004", "50003"):
        b.focused = ElementInfo("x", control_type=ct)
        assert (await ex.preflight(Command("type_native", "merhaba"))).action == "allow", ct


async def test_preflight_click_under_cursor():
    ex, b = mk()
    assert (await ex.preflight(Command("click_at", "10 10"))).action == "allow"
    b.under = ElementInfo("Satın al")
    assert (await ex.preflight(Command("click_at", "10 10"))).action == "confirm"
    assert (await ex.preflight(Command("click_at", "here"))).action == "confirm"
    assert (await ex.preflight(Command("mouse_move", "10 10"))).action == "allow"


async def test_preflight_click_name_resolves_to_point():
    ex, b = mk()
    b.controls["Sil"] = (5, 5)
    assert (await ex.preflight(Command("click_name", "Tamam"))).action == "allow"
    b.under = ElementInfo("Sil")
    assert (await ex.preflight(Command("click_name", "Sil"))).action == "confirm"


def test_safety_rules():
    assert check(Command("type_native", "4111 1111 1111 1111")).action == "deny"
    assert check(Command("type_native", "parola 1234")).action == "deny"
    assert check(Command("type_native", "selam")).action == "allow"
    assert check(Command("click_name", "Sil")).action == "confirm"
    assert check(Command("click_name", "Tamam")).action == "allow"
    assert check(Command("click_at", "abc")).action == "deny"
    assert check(Command("click_at", "10 20")).action == "allow"
    assert check(Command("focus_window", "cmd")).action == "allow"


def test_parse_native_verbs():
    assert parse_line("click_at 10 20") == Command("click_at", "10 20")
    assert parse_line("list_controls") == Command("list_controls", "")
    assert parse_line("type_native merhaba") == Command("type_native", "merhaba")


def test_router_native():
    assert route("tıkla") == [Command("click_at", "here")]
    assert route("çift tıkla") == [Command("double_click_at", "here")]
    assert route("sağ tıkla") == [Command("right_click_at", "here")]
    assert route("yaz Merhaba Dünya") == [Command("type_native", "Merhaba Dünya")]
    assert route("not defteri penceresine geç") == [Command("focus_window", "not defteri")]
    assert route("Tamam düğmesine tıkla") == [Command("click_name", "tamam")]


class Rec:
    def __init__(self):
        self.calls = []

    async def run(self, cmd):
        self.calls.append(cmd)
        return StepResult(True)


async def test_dispatcher_native_routing_and_preflight():
    ex, b = mk()
    d = Dispatcher(Rec(), Rec(), None, ex)
    assert (await d.run(Command("click_at", "1 1"))).ok and b.calls
    assert (await d.preflight(Command("open", "https://a.com"))).action == "allow"
    b.focused = ElementInfo("x", is_password=True)
    assert (await d.preflight(Command("type_native", "a"))).action == "deny"
    assert not (await Dispatcher(Rec(), Rec()).run(Command("click_at", "1 1"))).ok


class FW:
    def snapshot(self):
        return ScreenState([], [])


class AbortDisp:
    def __init__(self, pre=None):
        self.ran, self.pre = [], pre

    async def preflight(self, cmd):
        return self.pre or Decision("allow")

    async def run(self, cmd):
        self.ran.append(cmd)
        return StepResult(False, "acil", abort=cmd.verb == "click_at")


async def yes(_):
    return True


async def test_pipeline_abort_stops_everything():
    d = AbortDisp()
    p = Pipeline(lambda t: [Command("click_at", "1 1"), Command("type_native", "x")], None, d, FW())
    r = await p.handle_text("bir şey yap bakalım", yes)
    assert [c.verb for c in d.ran] == ["click_at"] and r.stopped


async def test_pipeline_preflight_deny_skips_and_confirm_asks():
    d = AbortDisp(Decision("deny", "parola alanı"))
    p = Pipeline(lambda t: [Command("type_native", "x")], None, d, FW())
    r = await p.handle_text("bir şey yap bakalım", yes)
    assert d.ran == [] and "parola" in r.message
    asked = []

    async def ask(reason):
        asked.append(reason)
        return False
    d2 = AbortDisp(Decision("confirm", "alan okunamadı"))
    p2 = Pipeline(lambda t: [Command("type_native", "x")], None, d2, FW())
    await p2.handle_text("bir şey yap bakalım", ask)
    assert asked == ["alan okunamadı"] and d2.ran == []


async def test_drag_and_wheel():
    ex, b = mk()
    assert (await ex.run(Command("drag", "10 20 300 400"))).ok
    assert b.calls == [("move", 10, 20), ("drag", 10, 20, 300, 400)]
    b.calls.clear()
    assert (await ex.run(Command("wheel", "down 5"))).ok and (await ex.run(Command("wheel", "up"))).ok
    assert b.calls == [("wheel", -5), ("wheel", 3)]
    assert not (await ex.run(Command("drag", "10 20 5000 400"))).ok
    assert not (await ex.run(Command("wheel", "sideways"))).ok


def test_safety_drag_wheel():
    assert check(Command("drag", "1 2 3 4")).action == "allow"
    assert check(Command("drag", "1 2 3")).action == "deny"
    assert check(Command("wheel", "down 3")).action == "allow"
    assert check(Command("wheel", "x")).action == "deny"


async def test_drag_preflight_checks_start_and_drop_target():
    ex, b = mk()
    assert (await ex.preflight(Command("drag", "10 10 200 200"))).action == "allow"
    b.under = ElementInfo("Geri Dönüşüm Kutusu")
    assert (await ex.preflight(Command("drag", "10 10 200 200"))).action == "confirm"
    b.under = ElementInfo("Çöp Kutusu")
    assert (await ex.preflight(Command("drag", "10 10 200 200"))).action == "confirm"


@pytest.mark.parametrize("arg", ["shift 0", "ctrl 6", "delete 1", "a 3", "win+r 1", "alt nan"])
def test_hold_has_a_narrow_key_and_duration_range(arg):
    assert check(Command("hold", arg)).action == "deny"


@pytest.mark.parametrize("stop", ["dur", "corner"])
async def test_hold_releases_on_stop_and_corner(stop):
    import asyncio
    ex, b = mk()
    down = asyncio.Event()

    def press(key):
        b.calls.append(("down", key))
        down.set()

    b.key_down = press
    b.key_up = lambda key: b.calls.append(("up", key))
    p = Pipeline(lambda _: [parse_line("hold shift 5"), Command("click_at", "here")],
                 None, Dispatcher(Rec(), Rec(), native=ex), FW())
    task = asyncio.create_task(p.handle_text("shift basılı tut", yes))
    await asyncio.wait_for(down.wait(), .3)
    if stop == "dur":
        p.stop()
    else:
        b.pos = (0, 0)
    assert (await asyncio.wait_for(task, .5)).stopped
    assert b.calls == [("down", "shift"), ("up", "shift")]


async def test_corner_aborts_while_confirming():
    import asyncio
    ex, b = mk()

    async def prompt(_):
        b.pos = (1919, 1079)
        await asyncio.sleep(10)

    p = Pipeline(lambda _: [Command("click_name", "Sil")], None, Dispatcher(Rec(), Rec(), native=ex), FW())
    assert (await asyncio.wait_for(p.handle_text("sil düğmesine bas", prompt), .5)).stopped
    assert not b.calls


class Clipboard(FakeBackend):
    def __init__(self):
        super().__init__()
        self.title, self.owner, self.seq, self.text = "Notepad", "editor", 1, "İzmir çğıöşü"

    def window_info(self):
        return (1, self.title, "editor.exe")

    def clipboard_info(self):
        return self.seq, self.owner

    def clipboard_read(self):
        return self.text

    def clipboard_set(self, text):
        self.text = text
        self.seq += 1


@pytest.mark.parametrize("bad", ["bu şifrem abc", "4111.1111.1111.1111", "123 456 789 01", "PIN 1234"])
async def test_clipboard_blocks_sensitive_values_at_both_boundaries(bad):
    b = Clipboard()
    b.text = bad
    ex = NativeExecutor(b)
    assert check(Command("clipboard_set", bad)).action == "deny"
    assert (await ex.preflight(Command("clipboard_paste"))).action == "deny"
    assert not (await ex.run(Command("clipboard_paste"))).ok and not b.calls


@pytest.mark.parametrize("origin", ["title", "owner"])
async def test_password_manager_window_or_clipboard_owner_denied(origin):
    b = Clipboard()
    setattr(b, origin, "KeePassXC")
    ex = NativeExecutor(b)
    assert (await ex.preflight(Command("clipboard_paste"))).action == "deny"
    if origin == "title":
        assert (await ex.preflight(Command("clipboard_set", "test"))).action == "deny"


async def test_clipboard_is_local_and_bound_to_approved_version():
    b = Clipboard()
    ex = NativeExecutor(b)
    p = Pipeline(lambda _: [parse_line("clipboard_paste")], None, Dispatcher(Rec(), Rec(), native=ex), FW())

    async def change(reason):
        b.clipboard_set("Değişti")
        return True

    r = await p.handle_text("yapıştır", change)
    assert not b.calls and "değişti" in r.message
    assert (await ex.run(Command("clipboard_set", "Iğdır"))).ok
    r = await p.handle_text("yapıştır", yes)
    assert b.calls == [("write", "Iğdır")] and "Iğdır" not in repr(r)


@pytest.mark.parametrize("field", [None, ElementInfo("Password", False, "Edit"), ElementInfo("x", True, "Edit"),
                                    ElementInfo("x", False, "Document")])
async def test_no_writes_to_unverified_or_password_fields(field):
    b = Clipboard()
    b.focused = field
    ex = NativeExecutor(b)
    for cmd in [Command("type_native", "test"), Command("clipboard_paste")]:
        assert not (await ex.run(cmd)).ok
    assert not b.calls


class Desktop(Clipboard):
    def monitors(self):
        return [(-800, 0, 0, 600), (0, 0, 1920, 1080)]

    def window(self, handle, op, *args):
        self.calls.append((handle, op, *args))


async def test_negative_monitor_and_gap():
    b = Desktop()
    ex = NativeExecutor(b)
    for cmd in [Command("mouse_move", "-400 100"), Command("drag", "-700 100 25 25")]:
        assert check(cmd).action == "allow" and (await ex.run(cmd)).ok
    assert not (await ex.run(Command("mouse_move", "-1 800"))).ok
    b.pos = (-800, 599)
    assert (await ex.run(Command("mouse_move", "50 50"))).abort


@pytest.mark.parametrize("line", ["window_resize 0 0", "window_resize -1 50", "window_move 1",
                                  "window_move here", "window_resize 400000 20"])
def test_window_command_validation(line):
    verb, arg = line.split(" ", 1)
    assert check(Command(verb, arg)).action == "deny"


async def test_window_actions_and_close_target_change():
    b = Desktop()
    ex = NativeExecutor(b)
    d = Dispatcher(Rec(), Rec(), native=ex)
    for line in ("window_move -700 40", "window_resize 620 440"):
        cmd = parse_line(line)
        assert (await d.run(cmd)).ok
    assert not (await d.run(Command("window_move", "-500 620"))).ok
    assert check(Command("window_close")).action == "confirm"
    p = Pipeline(lambda _: [parse_line("window_close")], None, d, FW())

    async def change(reason):
        b.title = "İkinci pencere"
        return True

    await p.handle_text("pencereyi kapat", change)
    assert b.calls == [(1, "window_move", -700, 40), (1, "window_resize", 620, 440)]
    await p.handle_text("pencereyi kapat", yes)
    assert b.calls[-1] == (1, "window_close")


async def test_cancel_native_worker_before_click():
    import asyncio
    import threading
    b = Desktop()
    ready, release, done = threading.Event(), threading.Event(), threading.Event()

    def delayed_move(*args):
        ready.set()
        release.wait(1)
        done.set()

    b.move = delayed_move
    ex = NativeExecutor(b)
    task = asyncio.create_task(ex.run(Command("click_at", "20 30")))
    await asyncio.to_thread(ready.wait, .25)
    task.cancel()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.to_thread(done.wait, .25)
    await asyncio.sleep(.01)
    assert not b.calls


@pytest.mark.parametrize("verb,arg", [("click_at", "here"), ("drag", "10 10 30 30"), ("key", "enter")])
async def test_same_label_on_a_new_window_needs_new_approval(verb, arg):
    b = Desktop()
    b.under = ElementInfo("Gönder", False, "Button")
    keys = Rec()
    p = Pipeline(lambda _: [Command(verb, arg)], None, Dispatcher(Rec(), keys, native=NativeExecutor(b)), FW())

    async def switch(reason):
        b.title = "Yeni pencere"
        return True

    r = await p.handle_text("uygula", switch)
    assert r.status == "denied" and not b.calls and not keys.calls


async def test_motion_cannot_replace_verified_button():
    b = Desktop()
    b.under = ElementInfo("İleri", False, "Button")

    def move(x, y, duration):
        b.under = ElementInfo("Satın al", False, "Button")

    b.move = move
    p = Pipeline(lambda _: [Command("click_at", "50 60")], None, Dispatcher(Rec(), Rec(), native=NativeExecutor(b)), FW())
    r = await p.handle_text("tıkla", yes)
    assert not b.calls and r.status != "ok"


async def test_corner_probe_failure_stops_before_dispatch():
    b = Desktop()

    def missing():
        raise OSError("ekran kapalı")

    b.monitors = missing
    p = Pipeline(route, None, Dispatcher(Rec(), Rec(), native=NativeExecutor(b)), FW())
    report = await p.handle_text("tıkla", yes)
    assert report.stopped and not b.calls


@pytest.mark.parametrize("cmd", [
    Command("click_at", "200 100"), Command("click_name", "Devam"), Command("drag", "200 100 350 150"),
    Command("right_click_at", "200 100"), Command("double_click_at", "200 100"),
])
async def test_pointer_drift_after_move_cancels_action(cmd):
    b = Desktop()
    b.controls["Devam"] = (200, 100)
    b.element_at = lambda x, y: ElementInfo("Gönder" if x == 500 else "Devam", False, "Button")

    def drift(x, y, duration):
        b.pos = (500, 100)

    b.move = drift
    p = Pipeline(lambda _: [cmd], None, Dispatcher(Rec(), Rec(), native=NativeExecutor(b)), FW())

    async def refuse(_):
        return False

    r = await p.handle_text("devam et", refuse)
    assert not b.calls and r.status == "failed"
    assert len(r.steps) == 1 and not r.steps[0][1].retryable


class SearchBackend(FakeBackend):
    def __init__(self, exe="chrome.exe", field="Ara", ctype="Edit", password=False):
        super().__init__()
        self.win, self.exe, self.keys = 7, exe, []
        self.focused = ElementInfo(field, password, ctype, (1,))

    def window_info(self):
        return (self.win, "başlık", self.exe)

    def key_down(self, k):
        self.keys.append(k)

    def key_up(self, k):
        pass


GO = Command("submit_search")


async def _type_then_preflight(b, text="kedi"):
    ex = NativeExecutor(b)
    await ex.run(Command("type_native", text))
    return ex, (await ex.preflight(GO)).action


async def test_submit_search_is_free_only_in_a_real_browser_search_box():
    b = SearchBackend()
    ex, action = await _type_then_preflight(b)
    assert action == "allow" and (await ex.run(GO)).ok and b.keys == ["enter"]
    assert not (await ex.run(GO)).ok and b.keys == ["enter"]                       # denetimsiz ikinci basış yok
    assert (await ex.preflight(GO)).action == "confirm"                             # yeniden yazmadan onaysız olmaz


@pytest.mark.parametrize("exe,field,text", [
    ("SearchHost.exe", "Arama kutusu", "powershell"), ("StartMenuExperienceHost.exe", "Ara", "cmd"), ("explorer.exe", "Ara", "x"),
    ("bilinmeyen.exe", "Ara", "x"), ("WhatsApp.exe", "Ara", "x"),
    ("chrome.exe", "Ara sınav notu", "90"), ("chrome.exe", "Ara toplam", "5"), ("chrome.exe", "Ara ver", "x"), ("chrome.exe", "Arama nedeni", "x"),
    ("chrome.exe", "Komut ara", "x"), ("Code.exe", "Run command or search", "x"), ("chrome.exe", "Reply or search", "x"),
    ("chrome.exe", "Mesaj yaz veya ara", "x"), ("chrome.exe", "Adres ve arama çubuğu", "x"), ("chrome.exe", "Ara", "/sil"), ("chrome.exe", "Ara", ">komut")])
async def test_submit_search_elsewhere_asks_first(exe, field, text):
    b = SearchBackend(exe, field)
    _, action = await _type_then_preflight(b, text)
    assert action == "confirm" and b.keys == []


async def test_submit_search_target_must_not_change():
    b = SearchBackend()
    ex, _ = await _type_then_preflight(b)
    b.focused = ElementInfo("Mesaj", control_type="Edit", identity=(2,))
    assert not (await ex.run(GO)).ok and b.keys == []
    b = SearchBackend()                                            # araya başka adım girerse onay ister
    ex = NativeExecutor(b)
    await ex.run(Command("type_native", "kedi"))
    await ex.run(Command("wheel", "down"))
    assert (await ex.preflight(GO)).action == "confirm"
    for bad in (SearchBackend(password=True), SearchBackend("KeePass.exe", "Search"), SearchBackend(ctype="Button")):
        assert (await NativeExecutor(bad).preflight(GO)).action == "deny"


def test_plain_enter_still_needs_confirmation():
    assert check(Command("key", "enter")).action == "confirm"

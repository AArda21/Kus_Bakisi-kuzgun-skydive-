import pytest

from kus_bakisi.commands import Command
from kus_bakisi.executors import Dispatcher, StepResult
from kus_bakisi.executors.native import ElementInfo, NativeExecutor
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route
from kus_bakisi.safety import check


class App:
    def __init__(self):
        self.log = []
        self.window = None
        self.field = ElementInfo("Metin", False, "Document")

    async def run(self, cmd):
        assert cmd.verb == "launch"
        self.log.append(cmd.arg)
        exe = {"notepad": "notepad.exe", "explorer": "explorer.exe", "settings": "SystemSettings.exe",
               "calc": "CalculatorApp.exe", "paint": "mspaint.exe"}[cmd.arg]
        self.window = 12, "Test", exe
        return StepResult(True)

    def position(self):
        return 1, 2

    def screen_size(self):
        return 1920, 1080

    def window_info(self):
        return self.window

    def shortcut(self, hwnd, action):
        assert hwnd == self.window[0]
        self.log.append(action)
        return True

    def focused_element(self):
        return self.field

    def write(self, text):
        self.log.append(text)


def make_app():
    app = App()
    return app, Pipeline(route, None, Dispatcher(None, app, native=NativeExecutor(app)), None)


async def yes(_):
    return True


@pytest.mark.parametrize("text", ["merhaba dünya", "çğıöşü", "İçerik, sonra Çığ!"])
async def test_notepad_waits_for_editor_before_typing(text):
    app, p = make_app()
    r = await p.handle_text(f"Not defterini aç, '{text}' yaz", yes)
    assert r.message == "Tamam" and app.log == ["notepad", "notepad.editor", text]


@pytest.mark.parametrize("phrase,app_name,action", [
    ("Dosya gezginini aç, İndirilenler'e git", "explorer", "explorer.downloads"),
    ("Dosya gezginini aç ve belgelerime git", "explorer", "explorer.documents"),
    ("Ayarları aç, sisteme git", "settings", "settings.system"),
    ("Hesap makinesini aç, geçmişi göster", "calc", "calculator.history"),
    ("Paint'i aç, fırçaları aç", "paint", "paint.brushes")
])
async def test_shortcut_dispatch(phrase, app_name, action):
    app, p = make_app()
    asked = []

    async def confirm(reason):
        asked.append(reason)
        return True

    r = await p.handle_text(phrase, confirm)
    assert r.source == "router" and app.log == [app_name, action]
    if app_name == "settings":
        assert asked


async def test_editor_password_or_window_change_never_writes():
    app, p = make_app()
    app.field = ElementInfo("test", True, "Edit")
    await p.handle_text("Not defterini aç, 'abc' yaz", yes)
    assert "abc" not in app.log

    def switch(hwnd, action):
        app.window = 13, "Diğer", "other.exe"
        return True

    app.shortcut = switch
    app.field = ElementInfo("test", False, "Edit")
    await p.handle_text("Not defterini aç, 'abc' yaz", yes)
    assert "abc" not in app.log


def test_shortcut_allowlist():
    assert check(Command("uia", "settings.delete")).action == "deny"
    assert check(Command("notepad_write", "12345678901")).action == "deny"
    assert check(Command("uia", "settings.system")).action == "confirm"


def test_shortcuts_require_exact_names_and_known_app():
    from kus_bakisi.shortcuts import matches, same_app
    assert matches("explorer.downloads", "TreeItem", "İndirilenler")
    assert matches("explorer.downloads", "TreeItem", "Downloads")
    assert not matches("explorer.downloads", "TreeItem", "İndirilenler 2")
    assert not matches("explorer.downloads", "Edit", "Downloads")
    assert not same_app("notepad.editor", (55, "Not Defteri", "chrome.exe"))
    assert not same_app("settings.system", (55, "Diğer", "ApplicationFrameHost.exe"))

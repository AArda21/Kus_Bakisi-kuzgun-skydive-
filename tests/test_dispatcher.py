from kus_bakisi.commands import Command
from kus_bakisi.executors import Dispatcher, StepResult


class Rec:
    def __init__(self):
        self.calls = []

    async def run(self, cmd):
        self.calls.append(cmd)
        return StepResult(True)


async def test_routing():
    chrome, win = Rec(), Rec()
    d = Dispatcher(chrome, win)
    for c in [Command("open", "u"), Command("search", "q"), Command("click", "t"), Command("click_nth", "1"),
              Command("type", "x"), Command("switch_tab", "g"), Command("close_tab"), Command("scroll", "down")]:
        assert (await d.run(c)).ok
    for c in [Command("launch", "calc"), Command("key", "ctrl+t"), Command("wait", "1")]:
        assert (await d.run(c)).ok
    assert len(chrome.calls) == 8 and [c.verb for c in win.calls] == ["launch", "key", "wait"]
    assert (await d.run(Command("done"))).ok and len(chrome.calls) == 8

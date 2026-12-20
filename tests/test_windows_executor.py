from kus_bakisi.commands import Command
from kus_bakisi.executors.windows import WindowsExecutor


class Rec:
    def __init__(self):
        self.launched, self.hot, self.slept = [], [], []

    def launcher(self, exe):
        self.launched.append(exe)

    def hotkey(self, *keys):
        self.hot.append(keys)

    async def sleep(self, s):
        self.slept.append(s)


def mk():
    r = Rec()
    return r, WindowsExecutor(launcher=r.launcher, keys=r.hotkey, sleep=r.sleep)


async def test_launch_calc():
    r, ex = mk()
    assert (await ex.run(Command("launch", "calc"))).ok and r.launched == ["calc.exe"]


async def test_launch_unknown_refused():
    r, ex = mk()
    res = await ex.run(Command("launch", "powershell"))
    assert not res.ok and r.launched == []


async def test_key_combo():
    r, ex = mk()
    assert (await ex.run(Command("key", "Ctrl+T"))).ok and r.hot == [("ctrl", "t")]


async def test_wait():
    r, ex = mk()
    assert (await ex.run(Command("wait", "2"))).ok and r.slept == [2.0]


async def test_unknown_verb():
    r, ex = mk()
    assert not (await ex.run(Command("open", "x"))).ok


async def test_windows_list_empty_off_windows():
    r, ex = mk()
    assert await ex.windows() == []


async def test_raw_key_data_is_rejected_before_backend():
    r, ex = mk()
    assert not (await ex.run(Command("key", "8"))).ok and not r.hot

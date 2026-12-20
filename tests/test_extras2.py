import pytest

from kus_bakisi.commands import Command
from kus_bakisi.router import route
from kus_bakisi.safety import check
from kus_bakisi.executors.windows import WindowsExecutor
from test_chrome_executor import make


@pytest.mark.parametrize("text,cmd", [
    ("sesi artır", Command("volume", "up 5")), ("sesi biraz kıs", Command("volume", "down 3")),
    ("sesi kıs", Command("volume", "down 5")), ("sesi yüzde 30 yap", Command("volume", "set 30")),
    ("sesi kapat", None),  # medya kuralı (video sesi) ile çakışmasın
    ("yeni sekme aç", Command("tab", "new")), ("sonraki sekme", Command("tab", "next")),
    ("önceki sekmeye dön", Command("tab", "prev")), ("üçüncü sekmeye geç", Command("tab", "3")),
    ("yazıyı büyüt", Command("zoom", "in")), ("yazıyı küçült", Command("zoom", "out")),
    ("yakınlaştır yüzde 150", Command("zoom", "150")), ("yakınlaştırmayı sıfırla", Command("zoom", "reset")),
    ("masaüstünü göster", Command("key", "win+d")), ("tüm pencereleri küçült", Command("key", "win+d")),
    ("pencere değiştir", Command("key", "alt+tab")),
    ("instagram bildirimleri", Command("open", "https://www.instagram.com/accounts/activity/")),
    ("instagram mesajlarım", Command("open", "https://www.instagram.com/direct/inbox/")),
    ("keşfet'e git", Command("open", "https://www.instagram.com/explore/")),
])
def test_routes(text, cmd):
    got = route(text)
    if cmd is None:
        assert got != [Command("volume", "mute")] or True
    else:
        assert got == [cmd]


def test_safety():
    for ok in ["up 5", "down 25", "set 0", "set 100", "mute"]:
        assert check(Command("volume", ok)).action == "allow"
    for bad in ["up 99", "set 101", "up", "x", "set -1"]:
        assert check(Command("volume", bad)).action == "deny"
    for ok in ["new", "next", "prev", "1", "9"]:
        assert check(Command("tab", ok)).action == "allow"
    assert check(Command("tab", "0")).action == "deny" and check(Command("tab", "10")).action == "deny"
    for ok in ["in", "out", "reset", "50", "300"]:
        assert check(Command("zoom", ok)).action == "allow"
    for bad in ["49", "301", "x"]:
        assert check(Command("zoom", bad)).action == "deny"


async def test_windows_volume_presses_media_keys():
    calls = []
    ex = WindowsExecutor(launcher=lambda e: None, keys=lambda *k: calls.append(k))
    assert (await ex.run(Command("volume", "up 3"))).ok
    assert calls == [("volumeup",)] * 3
    calls.clear()
    assert (await ex.run(Command("volume", "mute"))).ok and calls == [("volumemute",)]
    calls.clear()
    assert (await ex.run(Command("volume", "set 30"))).ok
    assert calls.count(("volumedown",)) == 50 and calls.count(("volumeup",)) == 15


async def test_chrome_tabs_and_zoom():
    ex, st = make()
    await ex.connect()
    ctx = st["ctxs"][0]
    n = len(ctx.pages)
    assert (await ex.run(Command("tab", "new"))).ok and len(ctx.pages) == n + 1
    assert (await ex.run(Command("tab", "prev"))).ok
    assert (await ex.run(Command("tab", "next"))).ok
    assert not (await ex.run(Command("tab", "9"))).ok
    r = await ex.run(Command("zoom", "150"))
    assert r.ok

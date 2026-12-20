import asyncio
from kus_bakisi.state import ScreenState, StateWatcher, TabInfo


async def test_snapshot_updates_and_survives_errors():
    box = {"tabs": [TabInfo("A", "https://a", True)], "boom": False}

    async def tabs():
        if box["boom"]:
            raise RuntimeError("x")
        return list(box["tabs"])

    async def wins():
        return ["Not defteri"]

    w = StateWatcher(tabs, wins, interval=0.01)
    assert w.snapshot() == ScreenState([], [])
    await w.start()
    await asyncio.sleep(0.05)
    assert w.snapshot().tabs[0].title == "A" and w.snapshot().windows == ["Not defteri"]
    box["tabs"] = [TabInfo("B", "https://b", True)]
    await asyncio.sleep(0.05)
    assert w.snapshot().tabs[0].title == "B"
    box["boom"] = True
    await asyncio.sleep(0.05)
    assert w.snapshot().tabs[0].title == "B"          # eski durum korunur
    await w.stop()


async def test_stop_halts_polling():
    calls = []

    async def tabs():
        calls.append(1)
        return []

    async def wins():
        return []

    w = StateWatcher(tabs, wins, interval=0.01)
    await w.start()
    await asyncio.sleep(0.03)
    await w.stop()
    n = len(calls)
    await asyncio.sleep(0.05)
    assert len(calls) == n


async def test_snapshot_instant_with_slow_source():
    async def tabs():
        await asyncio.sleep(5)
        return []

    async def wins():
        return []

    w = StateWatcher(tabs, wins, interval=0.01, source_timeout=0.05)
    await w.start()
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    w.snapshot()
    assert loop.time() - t0 < 0.01
    await asyncio.sleep(0.1)
    await w.stop()

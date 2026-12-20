import asyncio

from kus_bakisi.executors import StepResult
from kus_bakisi.api import KusBakisi
from kus_bakisi.config import Settings


async def test_api_noise_without_network(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    k = KusBakisi(Settings())
    r = await k.handle_text("hmm")
    assert r.source == "none" and r.steps == []


async def test_api_default_confirm_denies(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    k = KusBakisi(Settings())
    assert await k.default_confirm("neden") is False


def setup_app(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(KusBakisi, "_make_native", staticmethod(lambda: None))
    app = KusBakisi(Settings())
    calls = []

    def callback(label):
        async def record(*args):
            calls.append(label)
            return StepResult(True)
        return record

    app.chrome.connect = callback("connect")
    app.chrome.disconnect = callback("disconnect")
    app.watcher.start = callback("start")
    app.watcher.stop = callback("stop")
    app.chrome.run = callback("open")
    return app, calls


async def test_context_lifecycle_idempotence_and_restart(tmp_path, monkeypatch):
    app, calls = setup_app(tmp_path, monkeypatch)
    async with app as client:
        await client.start()
        result = await client.handle_text("Google'a git")
        assert result.status == "ok" and result.source == "router"
    await app.close()
    assert calls == ["connect", "start", "open", "stop", "disconnect"]
    await app.start()
    await app.close()
    assert calls[-4:] == ["connect", "start", "stop", "disconnect"]


async def test_public_status_and_forced_read_only(tmp_path, monkeypatch):
    app, calls = setup_app(tmp_path, monkeypatch)
    assert (await app.handle_text("hmm")).status == "noop"
    assert (await app.handle_text("parola 123 yaz")).status == "denied"
    assert (await app.handle_text("Google'a git", read_only=True)).status == "denied"
    assert (await app.handle_text("pencereyi kapat")).status == "declined"
    assert (await app.handle_text("dur")).status == "stopped"
    assert not calls


async def test_close_cancels_inflight_and_waits_for_cleanup(tmp_path, monkeypatch):
    app, calls = setup_app(tmp_path, monkeypatch)
    await app.start()
    ready = asyncio.Event()

    async def pending(reason):
        ready.set()
        try:
            await asyncio.sleep(10)
        finally:
            calls.append("cancel")

    task = asyncio.create_task(app.handle_text("pencereyi kapat", pending))
    await asyncio.wait_for(ready.wait(), .5)
    await app.close()
    assert calls[-3:] == ["cancel", "stop", "disconnect"]
    assert (await task).status == "stopped"


async def test_stop_from_kuzgun_thread(tmp_path, monkeypatch):
    app, _ = setup_app(tmp_path, monkeypatch)
    ready = asyncio.Event()

    async def pending(reason):
        ready.set()
        await asyncio.sleep(10)

    task = asyncio.create_task(app.handle_text("pencereyi kapat", pending))
    await asyncio.wait_for(ready.wait(), .5)
    await asyncio.to_thread(app.stop)
    assert (await asyncio.wait_for(task, .5)).stopped

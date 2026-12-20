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

import asyncio
import pytest
from kus_bakisi.confirm import VoiceConfirm, is_yes


@pytest.mark.parametrize("t", ["evet", "Evet tamam", "onayla", "olur"])
def test_yes(t):
    assert is_yes(t) is True


@pytest.mark.parametrize("t", ["hayır", "hayir", "dur", "iptal", "evet hayır", "bilmem", ""])
def test_not_yes(t):
    assert is_yes(t) is False


async def test_feed_resolves_pending():
    vc = VoiceConfirm(timeout=1.0)
    task = asyncio.create_task(vc("ödeme"))
    await asyncio.sleep(0.01)
    assert vc.feed("evet") is True
    assert await task is True
    assert vc.feed("evet") is False  # bekleyen yok


async def test_timeout_means_no():
    vc = VoiceConfirm(timeout=0.05)
    assert await vc("x") is False

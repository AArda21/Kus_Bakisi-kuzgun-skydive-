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


async def test_pending_property_and_bypass_use():
    vc = VoiceConfirm(timeout=1.0)
    assert vc.pending is False
    task = asyncio.create_task(vc("x"))
    await asyncio.sleep(0.01)
    assert vc.pending is True
    vc.feed("hayır")
    assert await task is False and vc.pending is False


@pytest.mark.parametrize("text", ["evet değil", "onayla dedim mi", "tamam ama bekle", "bunu yapma olur mu"])
def test_ambiguous_voice_not_consent(text):
    assert not is_yes(text)

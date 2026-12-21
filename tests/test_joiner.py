import asyncio

from kus_bakisi.audio import UtteranceJoiner, join_delay, route_final
from kus_bakisi.router import is_stop_word

WAKE = ("kuş bakışı",)


class Rig:
    def __init__(self, held=lambda: False):
        self.got = []
        self.j = UtteranceJoiner(self.on_text, held=held, delay=lambda t: 0.05)

    async def on_text(self, t):
        self.got.append(t)

    async def say(self, t, held=False, pending=False):
        await route_final(t, WAKE, held, lambda x: is_stop_word(x) or pending, self.j, self.on_text)


async def test_three_breaths_become_one_request():
    r = Rig()
    await r.say("kuş bakışı ekranımı izle")
    await asyncio.sleep(0.02)
    await r.say("oradan arama kutusuna tıkla")
    await asyncio.sleep(0.02)
    await r.say("kedi videoları yaz")
    await asyncio.sleep(0.12)
    assert r.got == ["ekranımı izle oradan arama kutusuna tıkla kedi videoları yaz"]


async def test_speech_outside_window_without_wake_word_is_ignored():
    r = Rig()
    await r.say("kuş bakışı google aç")
    await asyncio.sleep(0.12)
    await r.say("yandaki arkadaşın lafı")
    await asyncio.sleep(0.12)
    assert r.got == ["google aç"]


async def test_stop_is_immediate_and_drops_half_sentence():
    r = Rig()
    await r.say("kuş bakışı şunu yap")
    await r.say("dur")
    assert r.got == ["dur"]
    await asyncio.sleep(0.12)
    assert r.got == ["dur"]


async def test_confirmation_answer_is_not_buffered():
    r = Rig()
    await r.say("evet", pending=True)
    assert r.got == ["evet"]


async def test_partial_speech_and_held_key_keep_sentence_open():
    held = [True]
    r = Rig(held=lambda: held[0])
    await r.say("not defterini aç", held=True)
    await asyncio.sleep(0.15)
    assert r.got == []
    await r.say("merhaba yaz", held=True)
    held[0] = False
    for _ in range(4):
        await asyncio.sleep(0.03)
        r.j.partial()
    assert r.got == []
    await asyncio.sleep(0.12)
    assert r.got == ["not defterini aç merhaba yaz"]


def test_delays():
    assert join_delay("google aç") < join_delay("arama kutusuna tıkla kedi videoları yaz") < join_delay("ekranımı izle ve")


async def test_wake_word_alone_then_command():
    r = Rig()
    await r.say("kuş bakışı")
    await asyncio.sleep(0.08)
    await r.say("google aç")
    await asyncio.sleep(0.12)
    await r.say("başkasının lafı")
    await asyncio.sleep(0.12)
    assert r.got == ["google aç"]


async def test_wake_word_plus_stop_is_immediate():
    r = Rig()
    await r.say("kuş bakışı dur")
    assert r.got == ["dur"]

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


async def test_waiting_tamam_never_answers_a_later_question():
    """H1: soru açılmadan söylenen söz, birleştirici beklerken açılan sorunun cevabı olamaz."""
    from kus_bakisi.__main__ import SpeechGate
    from kus_bakisi.confirm import VoiceConfirm
    voice, commands = VoiceConfirm(timeout=3), []
    gate = SpeechGate(voice)

    async def on_command(t):
        commands.append(t)

    async def on_text(t):
        voice.feed(t)
    j = UtteranceJoiner(on_command, delay=lambda t: 0.05)

    async def final(t, held=False):
        def direct(x):
            answer = gate.final()
            return is_stop_word(x) or answer
        await route_final(t, WAKE, held, direct, j, on_text)
    await final("tamam", held=True)
    ask = asyncio.create_task(voice("Mesaj gönderilecek"))
    await asyncio.sleep(0.12)
    assert commands == ["tamam"] and voice.pending                # soru hâlâ bekliyor
    voice.feed("hayır")
    assert await ask is False
    gate.partial()                                                  # konuşma sorudan ÖNCE başladı
    await asyncio.sleep(0.02)
    ask = asyncio.create_task(voice("Mesaj gönderilecek"))
    await asyncio.sleep(0.02)
    await final("evet", held=True)
    assert voice.pending
    await final("evet", held=True)                                  # kısmi metin hiç gelmedi: başlangıcı bilinmiyor
    assert voice.pending
    await asyncio.sleep(0.52)
    gate.partial()                                                  # soru ekrandayken başlayan "evet"
    await final("evet")
    assert await ask is True


async def test_other_people_cannot_extend_the_command():
    r = Rig()
    await r.say("not defterini aç", held=True)
    await r.say("ali o dosyayı kopyala")                          # F9 bırakıldıktan sonra başkası
    await asyncio.sleep(0.12)
    assert r.got == ["not defterini aç"]
    dropped = []
    await r.say("kuş bakışı arama kutusuna kedi yaz")
    await route_final("ali o dosyayı sil", WAKE, False, None, r.j, r.on_text, dropped.append)
    await asyncio.sleep(0.12)
    assert r.got == ["not defterini aç"] and dropped


async def test_endless_chatter_is_capped():
    r = Rig()
    r.j.MAX_WAKE_SECONDS = 0.2
    await r.say("kuş bakışı google aç")
    for _ in range(12):
        await asyncio.sleep(0.03)
        r.j.partial()
    assert r.got == ["google aç"]

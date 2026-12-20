package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class FastTest {
    private val router = Router()
    @Test fun phoneAndRecognitionExamples() {
        val cases = mapOf(
            "bunu kapat" to Command("nav", "back"),
            "geri dön" to Command("nav", "back"),
            "sağa kaydır" to Command("scroll", "right"),
            "sola kaydır" to Command("scroll", "left"),
            "Kuş, geri don" to Command("nav", "back"),
            "lutfen saga kaydir" to Command("scroll", "right"),
            "sola kaydr" to Command("scroll", "left"),
            "geri döön" to Command("nav", "back"),
            "yutubdan enes batur izle" to Command("yt_search", "enes batur"),
            "YouTube dan kedi ara" to Command("yt_search", "kedi"),
            "You Tubedan kedi aç" to Command("yt_search", "kedi"),
            "YouTube'dan kedi izle" to Command("yt_search", "kedi"),
            "hesap makinesini aç" to Command("open_app", "hesap makinesi")
        )
        for ((input, expected) in cases) {
            assertEquals(listOf(expected), router.route(input), input)
            assertEquals(Action.ALLOW, Safety.check(expected).action)
        }
    }

    @Test fun noFuzzySensitiveOrNegatedActions() {
        for (input in listOf("sil", "gönderme", "geri dönme", "sola kaydırma", "gönderi", "sesi kapatma", "hayır"))
            assertNull(router.route(input), input)
        assertEquals(listOf(Command("type", "geri döön, sonra sil")), router.route("yaz: geri döön, sonra sil"))
        assertTrue(router.isStop("Kuş, dur!"))
        assertTrue(router.isStop("YouTube aç, dur"))
    }

    @Test fun boundedLocalCacheRevalidatesAndExpires() = runBlocking {
        var calls = 0
        var now = 0L
        val cache = CachedPlanner(Planner { calls++; listOf(Command("media", "play")) }, clock = { now })
        repeat(2) { cache.plan("bilinmeyen deyim") }
        assertEquals(1, calls)
        now = 610_000
        cache.plan("bilinmeyen deyim")
        assertEquals(2, calls)
        val p = ControllerTest.FakePlatform()
        val c = Controller(Router(), p, MemoryNotes(), this, { false }, {}, planner = cache)
        c.handle("sağa kaydır")
        assertEquals(2, calls)
        assertEquals(listOf(Command("scroll", "right")), p.ran)
        repeat(2) { c.handle("anlayamadım durdum") }
        assertEquals(2, calls)
        assertEquals(1, p.ran.size)
    }
}

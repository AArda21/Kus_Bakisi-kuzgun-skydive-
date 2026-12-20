package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class FeedTest {
    private val r = Router()

    @Test fun examplesFromAndroidHandoff() {
        val phrases = mapOf(
            "Ekranı sağa kaydır" to listOf(Command("scroll", "right")),
            "Ekranı sola kaydır" to listOf(Command("scroll", "left")),
            "TikTok'a git, TikTok'tan teker teker ben dur diyene kadar video kaydır" to
                listOf(Command("open_app", "tiktok"), Command("feed", "tiktok auto")),
            "YouTube'a gir, YouTube Shorts'tan bir video aç" to
                listOf(Command("open_app", "youtube"), Command("shorts")),
            "Shorts'ta dur diyene kadar kaydır" to listOf(Command("feed", "youtube auto")),
            "Shorts'a gir, ben kaydır dedikçe kaydır" to listOf(Command("shorts"), Command("feed", "youtube manual")),
            "TikTok'ta her 5 saniyede bir dur diyene kadar kaydır" to listOf(Command("feed", "tiktok 5"))
        )
        for ((text, plan) in phrases) {
            assertFalse(r.isStop(text), text)
            assertEquals(plan, r.route(text), text)
            assertTrue(plan.all { Safety.check(it).action == Action.ALLOW })
        }
        assertTrue(r.isStop("dur, şimdi dur"))
        assertTrue(r.isStop("ben dur diyene kadar kaydır, dur"))
        assertEquals(Action.DENY, Safety.check(Command("feed", "unknown auto")).action)
        assertEquals(Action.DENY, Safety.check(Command("feed", "youtube 0")).action)
    }

    @Test fun correctForegroundAndInterruptBeforeNextSwipe() = runBlocking {
        var pkg = Apps.YOUTUBE
        var swipes = 0
        val port = object : FeedPort {
            override fun foreground() = pkg
            override suspend fun advance() = true.also { swipes++ }
        }
        val feed = FeedLoop(port)
        var active = true
        feed.run("youtube 3", { active }) { active = false }
        assertEquals(0, swipes)
        active = true
        feed.run("youtube 3", { active }) { pkg = "com.whatsapp" }
        assertEquals(0, swipes)
        pkg = Apps.YOUTUBE
        var waited = 0L
        feed.run("youtube 4", { active }) { waited += it; if (swipes > 0) active = false }
        assertEquals(1, swipes)
        assertTrue(waited >= 4000)
    }

    @Test fun manualModeAcceptsOnlyExplicitSwipeInTargetApplication() {
        val gate = WakeGate()
        assertNull(gate.hear("kaydır"))
        assertEquals("kaydır", gate.hear("kaydır", manual = true))
        assertNull(gate.hear("mesajı gönder", manual = true))
        assertNull(gate.hear("sesi aç", manual = true))
        assertEquals("dur", gate.hear("dur", manual = true))
    }

    @Test fun localFallbackOnlyAfterUnavailablePlanner() = runBlocking {
        val phone = ControllerTest.FakePlatform()
        val said = mutableListOf<String>()
        var calls = 0
        val c = Controller(r, phone, MemoryNotes(), this, { false }, { said += it },
            planner = Planner { calls++; null })
        c.handle("ya şu sesi biraz kısabilir misin acaba")
        assertEquals(1, calls)
        assertEquals(Command("volume", "down 3"), phone.ran.single())
        c.handle("anlaşılmayan şey")
        assertTrue(said.last().endsWith("?"))
        val deny = Controller(r, phone, MemoryNotes(), this, { true }, {}, planner = Planner { emptyList() })
        deny.handle("ya şu sesi biraz kısabilir misin acaba")
        assertEquals(1, phone.ran.size)
    }
}

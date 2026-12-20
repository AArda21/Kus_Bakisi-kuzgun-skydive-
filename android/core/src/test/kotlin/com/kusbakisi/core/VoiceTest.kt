package com.kusbakisi.core

import kotlin.test.*

class VoiceTest {
    @Test fun wakeDoesNotTriggerOnConversationAndPreservesDictation() {
        var now = 0L
        val gate = WakeGate { now }
        assertNull(gate.hear("geri dön"))
        assertNull(gate.hear("küçük kuş geri dön"))
        assertNull(gate.hear("kuşlar"))
        assertEquals("yaz: İyi Günler!", gate.hear("Kuş, yaz: İyi Günler!"))
        assertNull(gate.hear("Kuş"))
        now = 1000
        assertEquals("geri dön", gate.hear("geri dön"))
        assertNull(gate.hear("ileri"))
        gate.hear("Kuş")
        now = 9000
        assertNull(gate.hear("geri dön"))
    }

    @Test fun stopAlwaysWinsAndConsentIsExact() {
        val gate = WakeGate()
        assertEquals("dur", gate.hear("Dur"))
        assertEquals("dur", gate.hear("Kuş dur", confirming = true))
        assertNull(gate.hear("evet"))
        assertNull(gate.hear("evet tamam", confirming = true))
        assertNull(gate.hear("Kuş geri dön", confirming = true))
        assertEquals("evet", gate.hear("Evet.", confirming = true))
        assertEquals("hayır", gate.hear("hayir", confirming = true))
        assertNull(gate.hear("Kuş anlayamadım durdum"))
    }

    @Test fun backoffIsFiniteAndIdleDoesNotBusyLoop() {
        assertTrue(WakeGate.retryDelay(0) >= 300)
        assertTrue(WakeGate.retryDelay(4) > WakeGate.retryDelay(1))
        assertTrue(WakeGate.retryDelay(99) <= 30000)
    }

    @Test fun historyIsVolatileBoundedAndExcludesMessagesAndUnknowns() {
        val h = SafeHistory()
        listOf("Meltem aç", "yaz: Merhaba", "şifrem", "mesajı oku", "Spotify'da Mavi çal", "okul ara",
            "Whatsapp mesaj gönder: selam", "not al: kuzgun").forEach { h.remember(it, Router().route(it)) }
        assertTrue(h.rows.isEmpty())
        repeat(30) { h.remember("geri dön", Router().route("geri dön")) }
        assertEquals(1, h.rows.size)
        h.remember("YouTube aç", Router().route("YouTube aç"))
        assertEquals("YouTube aç", h.rows.first())
    }
}

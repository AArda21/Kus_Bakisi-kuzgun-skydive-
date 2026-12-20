package com.kusbakisi.core

import kotlinx.coroutines.awaitCancellation
import kotlinx.coroutines.runBlocking
import kotlin.test.*

class SessionTest {
    @Test fun timeOutWithoutReplyRejectsAndDoesNotRunTail() = runBlocking {
        val phone = ControllerTest.FakePlatform()
        var asked = false
        val c = Controller(Router(), phone, MemoryNotes(), this, { asked = true; awaitCancellation() }, {})
        val start = System.nanoTime()
        c.handle("Gönder yazanı tıkla, geri dön")
        assertTrue(asked)
        assertTrue(phone.ran.isEmpty())
        assertTrue((System.nanoTime() - start) / 1_000_000 >= 14_900L)
    }

    @Test fun speechAndOldConfirmationSessionsCannotExecuteCommands() {
        val gate = WakeGate()
        assertNull(gate.session("Kuş, geri dön", null, null, echo = true))
        assertNull(gate.session("evet", 1, 2, echo = false))
        assertNull(gate.session("Kuş, gönder yazanı tıkla", null, 2, echo = false))
        assertNull(gate.session("evet", 1, 1, echo = true))
        assertEquals("evet", gate.session("Evet", 2, 2, echo = false))
        assertEquals("dur", gate.session("Kuş dur!", 1, 2, echo = true))
        assertNull(gate.session("Videoyu durdur", null, null, echo = true))
        assertNull(gate.session("Kuş, ikiye bas", 1, null, echo = false))
    }

    @Test fun specialRequestsCannotFallThroughToCloudOrOpenOtherApps() = runBlocking {
        val p = ControllerTest.FakePlatform()
        var called = 0
        val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, planner = Planner { called++; null })
        for (text in listOf("bilgisayarda YouTube aç", "bilgisayarda sesi kapat", "ekrandakini ChatGPT'ye gönder",
            "son mesajımı paylaş", "0850 123 45 67 ara", "şifremi hesabıma yaz")) c.handle(text)
        assertEquals(0, called)
        assertTrue(p.ran.isEmpty())
    }

    @Test fun invalidModelArgumentsShouldNotCacheOrSkipToAnotherPlan() = runBlocking {
        val fake = PlannerTest.FakeHttp("""{"text":"sms 111\nmedia next"}""")
        var backups = 0
        val planner = ChainPlanner(listOf(GeminiPlanner({ "unittest" }, fake), Planner { backups++; listOf(Command("media", "play")) }))
        val phone = ControllerTest.FakePlatform()
        Controller(Router(), phone, MemoryNotes(), this, { true }, {}, planner = planner).handle("belirsiz ifade")
        assertTrue(phone.ran.isEmpty())
        assertEquals(0, backups)
    }
}

package com.kusbakisi.core

import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlin.test.*

class GuardTest {
    @Test fun secretsAreRejectedBeforeAllSinks() {
        for (text in listOf("123 456 789 01", "4111,1111,1111,1111", "SIFREM", "T.C. kimlik", "PIN", "kart numarası")) {
            for (verb in listOf("say", "type", "click_text", "note_add", "notify", "search", "open_app"))
                assertEquals(Action.DENY, Safety.check(Command(verb, text)).action, "$verb $text")
        }
    }

    @Test fun noPhoneOrSmsAndNoUrlBypass() {
        for (arg in listOf("Telefon", "SMS", "Mesajlar", "Dialer"))
            assertEquals(Action.DENY, Safety.check(Command("open_app", arg)).action)
        for (arg in listOf("Ara", "Sesli arama", "SMS gönder", "Call", "Görüntülü ara"))
            assertEquals(Action.DENY, Safety.check(Command("click_text", arg)).action)
        for (url in listOf("http://x:y@site.org", "https://a.org/4111111111111111.apk", "https://x.org/%C5%9Fifre", "tel:112", "sms:1"))
            assertEquals(Action.DENY, Safety.check(Command("open_url", url)).action)
    }

    @Test fun confirmAccountAndMoneyToo() {
        for (label in listOf("Giriş yap", "Log in", "Hesap", "Çıkış yap", "Para transferi", "İndir", "Beğen", "Ayarlar", "GÖNDER", "SIL", "Kaydet"))
            assertEquals(Action.CONFIRM, Safety.check(Command("click_text", label)).action, label)
        for (url in listOf("https://x.org/y%2Eapk?m=0", "https://x.org/payment", "https://x.org/x.zip#s"))
            assertEquals(Action.CONFIRM, Safety.check(Command("open_url", url)).action)
    }

    @Test fun malformedPlanCannotSkipToNextActionOrProvider() = runBlocking {
        for (plan in listOf("sms 112\nmedia play", "media play\ncall 112", "media play\n".repeat(7))) {
            assertNull(LlmPlanner.parse(plan))
        }
        val chain = ChainPlanner(listOf(
            GeminiPlanner({ "test" }, PlannerTest.FakeHttp("""{"text":"call 112\\nmedia play"}""")),
            Planner { error("A rejected plan must stop here") }
        ))
        assertEquals(emptyList(), chain.plan("test"))
    }

    @Test fun rejectedOrRefusedPlanNeverRunsItsTail() = runBlocking {
        val p = ControllerTest.FakePlatform()
        val log = mutableListOf<String>()
        for (first in listOf(Command("say", "Yapamam"), Command("sms", "112"), Command("say", "şifre: xyz"))) {
            val c = Controller(Router(), p, MemoryNotes(), this, { true }, { log += it },
                planner = Planner { listOf(first, Command("media", "play")) })
            c.handle("belirsiz talep")
        }
        assertTrue(p.ran.isEmpty())
        assertFalse(log.any { "xyz" in it })
    }

    @Test fun stopOutlivesDelayedModelAndConfirmation() = runBlocking {
        val p = ControllerTest.FakePlatform()
        val gate = CompletableDeferred<Boolean>()
        val c = Controller(Router(), p, MemoryNotes(), this, { gate.await() }, {},
            planner = Planner { gate.await(); listOf(Command("media", "next")) })
        val old = launch { c.handle("belirsiz talep") }
        kotlinx.coroutines.yield()
        c.stop()
        val confirm = launch { c.handle("Gönder yazanı tıkla") }
        kotlinx.coroutines.yield()
        c.handle("dur")
        c.handle("geri")
        gate.complete(true)
        old.join()
        confirm.join()
        assertEquals(listOf(Command("nav", "back")), p.ran)
    }

    @Test fun noCloudForSensitiveOrGarbageInput() = runBlocking {
        var calls = 0
        val p = ControllerTest.FakePlatform()
        val c = Controller(Router(), p, MemoryNotes(), this, { false }, {}, planner = Planner { calls++; null })
        listOf("şifrem neydi", "anlayamadım durdum", "ekrandakileri yorumla", "112'yi ara", "SMS gönder",
            "mesajımı incele", "bilgisayarda dosya bul", "kart numaramı söyle").forEach { c.handle(it) }
        assertEquals(0, calls)
        assertTrue(p.ran.isEmpty())
    }

    @Test fun providerBoundaryChecksEvenWithoutController() = runBlocking {
        val h = PlannerTest.FakeHttp(null)
        for (model in listOf(GeminiPlanner({ "test" }, h), LlmPlanner({ "test" }, h))) {
            for (text in listOf("şifreyi göster", "ekrandaki yazıyı çevir", "mesajımı cevapla")) {
                assertNull(model.plan(text))
                assertEquals("", h.body)
            }
        }
    }
}

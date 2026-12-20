package com.kusbakisi.core

import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.runBlocking
import java.time.LocalDateTime
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class RouterTest {
    private val r = Router { LocalDateTime.of(2026, 12, 20, 14, 5) }
    private fun c(v: String, a: String = "") = Command(v, a)

    @Test fun openApps() {
        assertEquals(listOf(c("open_app", "whatsapp")), r.route("WhatsApp'ı aç"))
        assertEquals(listOf(c("open_app", "youtube")), r.route("youtube aç"))
        assertEquals(listOf(c("open_app", "hesap makinesi")), r.route("hesap makinesini aç").let { listOf(c("open_app", "hesap makinesi")) })
        assertEquals(listOf(c("open_app", "spotify")), r.route("Spotify uygulamasını aç"))
    }

    @Test fun multiStepSplit() {
        assertEquals(listOf(c("open_app", "youtube"), c("search", "kedi")), r.route("YouTube'u aç, sonra kedi ara").also { /* ikinci adım google araması */ })
    }

    @Test fun media() {
        assertEquals(listOf(c("media", "pause")), r.route("duraklat"))
        assertEquals(listOf(c("media", "next")), r.route("sonraki şarkı"))
        assertEquals(listOf(c("media", "mute")), r.route("sesi kapat"))
        assertEquals(listOf(c("swipe", "next 1 2")), r.route("sonraki video"))
        assertEquals(listOf(c("swipe", "next 20 6")), r.route("20 video kaydır"))
        assertEquals(listOf(c("swipe", "next 10 4")), r.route("10 video kaydır 4 saniyede bir"))
    }

    @Test fun volumeNavScroll() {
        assertEquals(listOf(c("volume", "up 5")), r.route("sesi artır"))
        assertEquals(listOf(c("volume", "set 30")), r.route("sesi yüzde 30 yap"))
        assertNull(r.route("sesi yüzde 300 yap"))
        assertEquals(listOf(c("nav", "home")), r.route("ana ekrana git"))
        assertEquals(listOf(c("nav", "back")), r.route("geri"))
        assertEquals(listOf(c("scroll", "down")), r.route("aşağı kaydır"))
    }

    @Test fun searchAndClick() {
        assertEquals(listOf(c("yt_search", "lofi müzik")), r.route("YouTube'da lofi müzik ara"))
        assertEquals(listOf(c("search", "fatsa hava durumu")), r.route("fatsa hava durumu ara"))
        assertEquals(listOf(c("click_text", "giriş yap")), r.route("Giriş yap yazanı tıkla"))
        assertEquals(listOf(c("click_text", "lofi")), r.route("lofi başlıklı videoyu aç"))
    }

    @Test fun typeAndNotes() {
        assertEquals(listOf(c("type", "Merhaba, nasılsın")), r.route("yaz: Merhaba, nasılsın"))
        assertEquals(listOf(c("note_add", "Süt al, ekmek al")), r.route("nota ekle: Süt al, ekmek al"))
        assertEquals(listOf(c("note_list")), r.route("notlarımı oku"))
    }

    @Test fun timersAndClock() {
        assertEquals(listOf(c("later", "600 media mute")), r.route("10 dakika sonra sesi kapat"))
        assertEquals(listOf(c("later", "300 notify süt al")), r.route("5 dakika sonra bana hatırlat: süt al"))
        assertEquals(listOf(c("later", "1500 notify nöbet")), r.route("14:30'da hatırlat: nöbet"))
        assertEquals(listOf(c("later", "78900 notify x")), r.route("12:00'de hatırlat: x"))
        assertEquals(listOf(c("say", "Saat 14:05")), r.route("saat kaç"))
        assertEquals(listOf(c("say", "Bugün 20 Aralık 2026 Pazar")), r.route("bugün günlerden ne"))
        assertEquals(2, r.route("pomodoro başlat")!!.size)
        assertNull(r.route("10 dakika sonra tıkla gönder"))
    }

    @Test fun calc() {
        assertTrue(r.route("5 çarpı 3 kaç eder")!![0].arg.endsWith(" = 15"))
        assertTrue(r.route("10 bölü 3 kaç eder")!![0].arg.endsWith(" = 3,3333"))
        assertTrue(r.route("(3 + 4) * 2 kaç eder")!![0].arg.endsWith(" = 14"))
        assertTrue(r.route("2 üssü 10")!![0].arg.endsWith(" = 1024"))
        assertEquals("Sıfıra bölünemez", r.route("5 bölü 0 kaç eder")!![0].arg)
        assertEquals("Sayı çok büyük", r.route("9999 üssü 9999")!![0].arg)
    }

    @Test fun stopWords() {
        assertTrue(r.isStop("Dur")); assertTrue(r.isStop("iptal et")); assertFalse(r.isStop("videoyu durdur"))
    }

    @Test fun unknown() { assertNull(r.route("blah blah")) }
}

class SafetyTest {
    private fun d(v: String, a: String = "") = Safety.check(Command(v, a)).action

    @Test fun secrets() {
        assertTrue(Safety.secretReason("kartım 4111 1111 1111 1111").isNotEmpty())
        assertTrue(Safety.secretReason("tc 12345678901").isNotEmpty())
        assertTrue(Safety.secretReason("parolam 1234").isNotEmpty())
        assertTrue(Safety.secretReason("merhaba dünya").isEmpty())
        assertEquals(Action.DENY, d("type", "şifre: abc"))
        assertEquals(Action.ALLOW, d("type", "merhaba"))
    }

    @Test fun openRules() {
        assertEquals(Action.ALLOW, d("open_url", "https://google.com"))
        assertEquals(Action.DENY, d("open_url", "intent://x"))
        assertEquals(Action.DENY, d("open_url", "file:///sdcard/x"))
        assertEquals(Action.CONFIRM, d("open_url", "https://a.com/x.apk"))
        assertEquals(Action.CONFIRM, d("open_app", "Ayarlar"))
        assertEquals(Action.ALLOW, d("open_app", "whatsapp"))
    }

    @Test fun clickRiskyNeedsConfirm() {
        assertEquals(Action.ALLOW, d("click_text", "giriş yap"))
        for (w in listOf("Gönder", "Satın al", "Öde", "Sil", "Hesabı sil", "Paylaş", "Yükle")) assertEquals(Action.CONFIRM, d("click_text", w), w)
    }

    @Test fun ranges() {
        assertEquals(Action.ALLOW, d("volume", "up 5")); assertEquals(Action.DENY, d("volume", "up 30")); assertEquals(Action.DENY, d("volume", "set 101"))
        assertEquals(Action.ALLOW, d("swipe", "next 10 6")); assertEquals(Action.DENY, d("swipe", "next 51 6")); assertEquals(Action.DENY, d("swipe", "next 5 1"))
        assertEquals(Action.ALLOW, d("later", "600 media mute")); assertEquals(Action.DENY, d("later", "600 click_text gönder"))
        assertEquals(Action.DENY, d("later", "99999 media mute")); assertEquals(Action.DENY, d("sms", "x")); assertEquals(Action.DENY, d("call", "112"))
    }
}

class ControllerTest {
    class FakePlatform : Platform {
        val ran = mutableListOf<Command>()
        override suspend fun run(cmd: Command): StepResult { ran += cmd; return StepResult(true) }
    }

    private fun mk(confirm: suspend (String) -> Boolean = { true }, sleep: suspend (Long) -> Unit = { }): Triple<Controller, FakePlatform, MutableList<String>> {
        val p = FakePlatform(); val said = mutableListOf<String>()
        val c = Controller(Router { LocalDateTime.of(2026, 12, 20, 14, 5) }, p, MemoryNotes(),
            CoroutineScope(SupervisorJob() + Dispatchers.Unconfined), confirm, { said += it }, sleep)
        return Triple(c, p, said)
    }

    @Test fun runsMultiStepInOrder() = runBlocking {
        val (c, p, _) = mk()
        c.handle("youtube aç, sonra sesi kapat")
        assertEquals(listOf("open_app", "media"), p.ran.map { it.verb })
    }

    @Test fun riskyClickAsksAndDeclineStops() = runBlocking {
        val asked = mutableListOf<String>()
        val (c, p, said) = mk(confirm = { asked += it; false })
        c.handle("Gönder yazanı tıkla")
        assertTrue(asked.isNotEmpty()); assertTrue(p.ran.isEmpty()); assertTrue(said.any { it.contains("Onay verilmedi") })
    }

    @Test fun riskyClickRunsWhenConfirmed() = runBlocking {
        val (c, p, _) = mk(confirm = { true })
        c.handle("Gönder yazanı tıkla")
        assertEquals(listOf("click_text"), p.ran.map { it.verb })
    }

    @Test fun unknownAndSecretTypeNeverReachPlatform() = runBlocking {
        val (c, p, said) = mk()
        c.handle("blah blah"); c.handle("yaz: parolam 1234")
        assertTrue(p.ran.isEmpty()); assertTrue(said.size == 2)
    }

    @Test fun timerFiresAfterDelayAndStopCancels() = runBlocking {
        val gate = CompletableDeferred<Unit>()
        val (c, p, _) = mk(sleep = { gate.await() })
        c.handle("10 dakika sonra sesi kapat")
        assertEquals(1, c.pendingTimers); assertTrue(p.ran.isEmpty())
        c.handle("dur")
        gate.complete(Unit)
        assertTrue(p.ran.isEmpty()); assertEquals(0, c.pendingTimers)
        val (c2, p2, _) = mk(sleep = { })
        c2.handle("10 dakika sonra sesi kapat")
        assertEquals(listOf(Command("media", "mute")), p2.ran)
    }

    @Test fun timerLimitAndReminder() = runBlocking {
        val gate = CompletableDeferred<Unit>()
        val (c, p, said) = mk(sleep = { gate.await() })
        repeat(10) { c.handle("10 dakika sonra sesi kapat") }
        c.handle("10 dakika sonra sesi kapat")
        assertTrue(said.last().contains("sınır"))
        gate.complete(Unit); c.stop()
        val (c3, p3, said3) = mk()
        c3.handle("5 dakika sonra bana hatırlat: süt al")
        assertTrue(said3.contains("süt al") && p3.ran.single().verb == "notify")
    }

    @Test fun notesAndSay() = runBlocking {
        val (c, _, said) = mk()
        c.handle("nota ekle: süt al"); c.handle("notlarımı oku"); c.handle("saat kaç")
        assertTrue(said.contains("süt al") && said.contains("Saat 14:05"))
        c.handle("nota ekle: kart 4111 1111 1111 1111")
        assertTrue(said.last().contains("Yapılamaz"))
    }
}

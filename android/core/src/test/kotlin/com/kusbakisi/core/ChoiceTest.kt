package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class ChoiceTest {
    private class Local : Platform, ScreenPort {
        var frame = Frame("com.android.chrome", 3, listOf(
            Item("x", "Ana sayfa", true, zone = "sol ust"), Item("y", "Sil", true, zone = "sag ust"),
            Item("z", "123 456 789 01", true), Item("w", "Sesli arama", true)))
        val clicked = mutableListOf<String>()
        val shown = mutableListOf<String>()
        override fun snapshot() = frame
        override fun perform(expected: Frame, item: Item, text: String?) = true.also { clicked += item.key }
        override fun showLocal(text: String) { shown += text }
        override suspend fun run(cmd: Command) = StepResult(false)
    }

    @Test fun visibleNumbersExcludePrivateAndForbiddenFieldsAndStillAsk() = runBlocking {
        val p = Local()
        var approved = false
        var prompts = 0
        val requests = mutableListOf<String>()
        val c = Controller(Router(), p, MemoryNotes(), this, { prompts++; approved }, {}, sleep = {},
            planner = Planner { requests += it; null })
        c.handle("Düğmeleri numarala")
        assertEquals("1 • Ana sayfa\n2 • Sil", p.shown.single())
        c.handle("İkiye bas")
        assertEquals(1, prompts)
        assertTrue(p.clicked.isEmpty())
        approved = true
        c.handle("2 numaraya bas")
        assertTrue(p.clicked.isEmpty(), "onay verilmeyen liste tekrar kullanılamaz")
        c.handle("seçenekleri göster")
        c.handle("2'ye bas")
        assertEquals(listOf("y"), p.clicked)
        assertTrue(requests.isEmpty())
    }

    @Test fun oldNumbersExpireOnStopTimeOrScreenChange() = runBlocking {
        for (reason in listOf("order", "window", "timeout", "stop", "app")) {
            val p = Local()
            var now = 0L
            val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, sleep = {}, monotonicMs = { now })
            c.handle("seçenekleri göster")
            when (reason) {
                "order" -> p.frame = p.frame.copy(items = p.frame.items.reversed())
                "window" -> p.frame = p.frame.copy(window = 8)
                "timeout" -> now = 16_000L
                "stop" -> c.stop()
                "app" -> p.frame = p.frame.copy(app = Apps.YOUTUBE)
            }
            c.handle("1 numaraya bas")
            assertTrue(p.clicked.isEmpty(), reason)
        }
    }

    @Test fun coordinatesResolveToUniqueControlsOnly() = runBlocking {
        val p = Local()
        val c = Controller(Router(), p, MemoryNotes(), this, { false }, {}, sleep = {})
        c.handle("sol üstteki düğmeye bas")
        c.handle("sağ üsttekine bas")
        p.frame = p.frame.copy(items = p.frame.items + Item("a", "Diğer", true, zone = "sol ust"))
        c.handle("sol üstteki düğmeye bas")
        assertEquals(listOf("x"), p.clicked)
    }

    @Test fun unverifiedTypingStopsBeforeNextClick() = runBlocking {
        val p = Local()
        p.frame = p.frame.copy(items = listOf(Item("e", "Metin", editable = true, focused = true), Item("t", "Tamam", true)))
        val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, sleep = {}, planner = Planner {
            listOf(Command("type", "deneme"), Command("click_text", "Tamam"))
        })
        c.handle("belirsiz ifade")
        assertEquals(listOf("e"), p.clicked)
    }
}

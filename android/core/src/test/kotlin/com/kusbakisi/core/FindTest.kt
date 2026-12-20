package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class FindTest {
    class Phone : Platform, ScreenPort {
        val first = Frame("demo", 1, listOf(Item("1", "Yardım", true)))
        var frame = first
        val next = first.copy(items = listOf(Item("2", "Gizlilik", true), Item("3", "Hesabı sil", true)))
        var transition: () -> Unit = { frame = next }
        var scrolls = 0
        val clicks = mutableListOf<String>()
        override fun snapshot() = frame
        override fun perform(expected: Frame, item: Item, text: String?) = true.also { clicks.add(item.key) }
        override fun pageForward(expected: Frame): Boolean {
            check(expected == frame)
            scrolls++
            transition()
            return true
        }
        override fun showLocal(text: String) = Unit
        override suspend fun run(cmd: Command) = StepResult(false)
    }

    @Test fun findOnlyNeverClicksAndFindWithClickAsksOnRealButton() = runBlocking {
        val p = Phone()
        var asked = 0
        var calls = 0
        val c = Controller(Router(), p, MemoryNotes(), this, { asked++; false }, {}, sleep = {},
            planner = Planner { calls++; null })
        c.handle("bu sayfada Gizlilik bul")
        assertEquals(1, p.scrolls)
        assertTrue(p.clicks.isEmpty())
        c.handle("Hesabı sil yazısını bul ve tıkla")
        assertEquals(1, asked)
        assertTrue(p.clicks.isEmpty())
        c.handle("Gizlilik yazısını bul ve tıkla")
        assertEquals(listOf("2"), p.clicks)
        assertEquals(0, calls)
    }

    @Test fun repeatedPageNewWindowOrAmbiguityNeverGetsAnotherGesture() = runBlocking {
        for (reason in listOf("same", "app", "window", "duplicate", "stop")) {
            val p = Phone()
            val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, sleep = {})
            p.transition = {
                when (reason) {
                    "same" -> Unit
                    "app" -> p.frame = p.next.copy(app = "other")
                    "window" -> p.frame = p.next.copy(window = 2)
                    "duplicate" -> p.frame = p.next.copy(items = p.next.items + p.next.items.first())
                    "stop" -> c.stop()
                }
            }
            c.handle("Gizlilik yazısını bul ve tıkla")
            assertEquals(1, p.scrolls, reason)
            assertTrue(p.clicks.isEmpty(), reason)
        }
    }

    @Test fun atMostEightObservationsNoNetwork() = runBlocking {
        val p = Phone()
        p.transition = { p.frame = p.first.copy(items = listOf(Item(p.scrolls.toString(), "Öğe " + p.scrolls, true))) }
        val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, sleep = {})
        c.handle("listede adres bul")
        assertEquals(7, p.scrolls)
        assertTrue(p.clicks.isEmpty())
    }
}

package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class AlarmTest {
    private val ids = mutableSetOf<String>()
    private val data = mutableMapOf<String, String>()
    private val store = object : LocalStore {
        override fun put(key: String, value: String?) {
            if (value == null) data.remove(key) else data[key] = value
        }
        override fun get(key: String) = data[key]
    }
    private fun fresh() = TimerQueue(store, { id, _ -> ids.add(id) }, { ids.remove(it) })

    @Test fun survivesControllerAndDequeuesOnlyOnce() = runBlocking {
        val p = ControllerTest.FakePlatform()
        val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, queue = fresh())
        c.handle("3 dakika sonra sesi kapat")
        val id = ids.single()
        assertTrue(p.ran.isEmpty())
        assertEquals(Command("media", "mute"), fresh().take(id))
        assertNull(fresh().take(id))
        assertEquals(0, c.pendingTimers)
    }

    @Test fun stopInvalidatesLateBroadcastAndRechecksSafety() = runBlocking {
        val queue = fresh()
        assertFalse(queue.schedule(60, Command("click_text", "Gönder")))
        assertFalse(queue.schedule(60, Command("open_app", "ayarlar")))
        assertFalse(queue.schedule(60, Command("notify", "şifrem")))
        assertTrue(queue.schedule(60, Command("notify", "Ders")))
        val id = ids.single()
        Controller(Router(), ControllerTest.FakePlatform(), MemoryNotes(), this, { true }, {}, queue = fresh()).handle("dur")
        assertTrue(ids.isEmpty())
        assertNull(fresh().take(id))
    }

    @Test fun queueLimitAndFailedRegistration() {
        assertFalse(TimerQueue(store, { _, _ -> false }, {}).schedule(60, Command("notify", "x")))
        assertEquals(0, fresh().size)
        repeat(10) { assertTrue(fresh().schedule(60, Command("notify", "x"))) }
        assertFalse(fresh().schedule(60, Command("notify", "x")))
        assertEquals(10, ids.size)
        fresh().cancelAll()
        assertTrue(ids.isEmpty())
    }
}

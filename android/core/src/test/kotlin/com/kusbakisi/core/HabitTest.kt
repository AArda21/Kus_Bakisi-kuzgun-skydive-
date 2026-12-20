package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import java.time.LocalDateTime
import kotlin.test.*

class HabitTest {
    private val now = LocalDateTime.of(2026, 12, 20, 20, 0)
    private class Store : LocalStore {
        val data = mutableMapOf<String, String>()
        override fun get(key: String) = data[key]
        override fun put(key: String, value: String?) {
            if (value == null) data.remove(key) else data[key] = value
        }
    }

    @Test fun onlyKnownAppsWithConsentAreCountedAndNeverLaunchedBySuggestion() = runBlocking {
        val store = Store()
        val p = ControllerTest.FakePlatform()
        var allow = false
        val said = mutableListOf<String>()
        val local = LocalPreferences(store) { now }
        val c = Controller(Router(), p, MemoryNotes(), this, { allow }, { said += it }, preferences = local)
        c.handle("YouTube aç")
        assertTrue(store.data.isEmpty())
        c.handle("öğrenmeyi aç")
        assertFalse(local.learning)
        allow = true
        c.handle("öğrenmeyi aç")
        assertTrue(local.learning)
        repeat(3) { c.handle("YouTube aç") }
        c.handle("Meltem aç")
        c.handle("yaz: özel metin")
        c.handle("not al: okul adresi")
        val before = p.ran.toList()
        c.handle("öğrendiklerini göster")
        assertTrue("youtube" in said.last() && "20" in said.last())
        c.handle("şimdi ne açayım")
        assertTrue("youtube" in said.last())
        c.handle("her zamanki modum")
        assertEquals(before, p.ran)
        assertFalse(store.data.toString().contains(Regex("meltem|özel|adres", RegexOption.IGNORE_CASE)))
        c.handle("öğrenmeyi kapat")
        assertFalse(local.learning)
        val data = store.data.toMap()
        c.handle("Spotify aç")
        assertEquals(data, store.data)
        allow = false
        c.handle("hepsini sil")
        assertEquals(data, store.data)
        allow = true
        c.handle("hepsini sil")
        assertFalse("youtube" in store.data.toString())
    }

    @Test fun modesAreExplicitSafeAndRecheckedOnEveryRun() = runBlocking {
        val p = ControllerTest.FakePlatform()
        val local = LocalPreferences(Store()) { now }
        var allow = true
        val c = Controller(Router(), p, MemoryNotes(), this, { allow }, {}, preferences = local)
        c.handle("ders modu: sesi kapat, rahatsız etme aç, Notlar'ı aç")
        assertTrue(p.ran.isEmpty())
        allow = false
        c.handle("ders modu")
        assertEquals(listOf(Command("media", "mute")), p.ran)
        allow = true
        c.handle("ders modu")
        assertEquals(listOf("media", "dnd", "open_app"), p.ran.takeLast(3).map { it.verb })
        val n = p.ran.size
        c.handle("akşam modu: yaz: gizli, hesap sil")
        c.handle("akşam modu")
        assertEquals(n, p.ran.size)
    }

    @Test fun unsuccessfulLaunchAndModelOutputDoNotTrain() = runBlocking {
        val store = Store()
        val local = LocalPreferences(store) { now }
        local.learning = true
        val p = object : Platform {
            override suspend fun run(cmd: Command) = StepResult(cmd.arg != "youtube")
        }
        val c = Controller(Router(), p, MemoryNotes(), this, { true }, {}, preferences = local,
            planner = Planner { listOf(Command("open_app", "spotify")) })
        c.handle("YouTube aç")
        c.handle("belirsiz komut")
        assertEquals(1, store.data.size)
    }
}

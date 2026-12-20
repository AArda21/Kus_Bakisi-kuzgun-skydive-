package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class LaunchTest {
    @Test fun waitsForForegroundWithoutRepeatingIntent() = runBlocking {
        var waits = 0
        val launched = LaunchCheck.verify("target", { if (waits == 2) "target" else "launcher" }, { waits++ })
        assertTrue(launched)
        assertEquals(2, waits)
        waits = 0
        assertFalse(LaunchCheck.verify("target", { null }, { waits++ }))
        assertTrue(waits in 1..8)
    }

    @Test fun onSilentVendorBlockOfferOneShortcutAndStopThePlan() = runBlocking {
        val attempts = mutableListOf<Command>()
        val offered = mutableListOf<String>()
        val phone = object : Platform, LaunchCheck {
            override fun activePackage() = "com.android.launcher"
            override fun offerOpen(app: String) = offered.add(app)
            override suspend fun run(cmd: Command): StepResult {
                attempts += cmd
                return StepResult(true)
            }
        }
        val c = Controller(Router(), phone, MemoryNotes(), this, { true }, {}, sleep = {})
        c.handle("YouTube aç, sesi kapat")
        assertEquals(listOf(Command("open_app", "youtube")), attempts)
        assertEquals(listOf("youtube"), offered)
        c.handle("ayarlar aç")
        assertEquals(1, offered.size)
    }

    @Test fun devicePrivacyChecksOnActualLabels() {
        for (label in listOf("Hesabım", "Hesabı kapat", "Gönder", "Ödeme yap", "Yayımla", "İmzala", "Allow", "Save", "Continue to checkout", "Sign in"))
            assertEquals(Action.CONFIRM, Safety.check(Command("click_text", label)).action, label)
        for (label in listOf("Arama başlat", "Video Call", "SMS", "Numarayı çevir", "Telefon et", "Mesajlar"))
            assertEquals(Action.DENY, Safety.check(Command("click_text", label)).action, label)
        for (raw in listOf("S İ F R E 1234", "PİN 5678", "kimliğim", "tek kullanımlık kod", "kredi kartım",
            "şifrem abc", "１２３４５６７８９０１", "kart no", "TCKN"))
            assertFalse(Safety.secretReason(raw).isEmpty(), raw)
    }

    @Test fun noLaterAppChangeEvenIfFileNameIsObfuscated() {
        for (arg in listOf("60 open_url https://x.com/x%2eapk", "10 open_app Settings", "10 open_url https://x.com/checkout"))
            assertEquals(Action.DENY, Safety.check(Command("later", arg)).action)
    }
}

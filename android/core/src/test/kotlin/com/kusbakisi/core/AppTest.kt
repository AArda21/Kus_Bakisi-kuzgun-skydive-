package com.kusbakisi.core

import kotlinx.coroutines.runBlocking
import kotlin.test.*

class AppTest {
    @Test fun fastPathsKeepApplicationScope() {
        val cases = mapOf(
            "YouTube'da reklamı geç" to "youtube skip",
            "TikTok'ta beğen" to "tiktok like",
            "Instagram'da sonraki reels" to "instagram next",
            "Spotify'da sonraki şarkı" to "spotify next",
            "Spotify'da duraklat" to "spotify pause",
            "Chrome'da yeni sekme aç" to "chrome tab",
            "WhatsApp'ta son mesajı oku" to "whatsapp read",
            "Telegram'da mesajı oku" to "telegram read",
            "Instagram mesajını oku" to "instagram read"
        )
        cases.forEach { (text, arg) -> assertEquals(listOf(Command("app_action", arg)), Router().route(text), text) }
        assertEquals(listOf(Command("chrome_search", "fatsa")), Router().route("Chrome'da Fatsa ara"))
        assertEquals("directions", Router().route("haritada Fatsa yol tarifi")?.single()?.verb)
        assertEquals(listOf(Command("open_app", "youtube"), Command("yt_search", "enes batur"),
            Command("pick", "video 2"), Command("volume", "down 5")),
            Router().route("YouTube'u aç, enes batur'un son videosunu bul, ikincisini aç, sonra sesi kıs"))
    }

    @Test fun neverSendWithoutApprovalOrWhenChatChanged() = runBlocking {
        for (app in listOf("whatsapp", "instagram", "telegram", "chatgpt", "claude")) {
            val chat = app in listOf("whatsapp", "instagram", "telegram")
            val input = if (chat) "$app mesaj gönder: Merhaba, nasılsın?" else "$app sor: Merhaba, nasılsın?"
            val expected = if (chat) "send_message" else "ask_app"
            assertEquals(listOf(Command(expected, "$app Merhaba, nasılsın?")), Router().route(input))
            for (mode in listOf("no", "yes", "changed", "wrongApp", "wrongDraft")) {
                var asked = 0
                val actions = mutableListOf<String>()
                val field = Item("a", "Mesaj", editable = true, focused = true)
                val send = Item("b", "Gönder", true)
                var frame = Frame(if (mode == "wrongApp") "other" else Apps.packages.getValue(app), 1, listOf(field, send))
                val phone = object : Platform, ScreenPort {
                    override suspend fun run(cmd: Command) = StepResult(false)
                    override fun snapshot() = frame
                    override fun perform(expected: Frame, item: Item, text: String?): Boolean {
                        actions += text ?: item.label
                        if (text != null) frame = frame.copy(items = listOf(field.copy(draft = if (mode == "wrongDraft") "farklı" else text), send))
                        return true
                    }
                    override fun showLocal(text: String) = Unit
                }
                val c = Controller(Router(), phone, MemoryNotes(), this, {
                    asked++
                    if (mode == "changed") frame = frame.copy(window = 2)
                    mode != "no"
                }, {}, sleep = {})
                c.handle(input)
                if (mode == "yes") {
                    assertTrue(asked >= 1)
                    assertEquals(listOf("Merhaba, nasılsın?", "Gönder"), actions)
                } else {
                    assertFalse("Gönder" in actions)
                    if (mode != "wrongDraft") assertTrue(actions.isEmpty())
                }
            }
        }
    }

    @Test fun blockedPayloadAndUnknownProvider() {
        for (cmd in listOf(Command("send_message", "sms merhaba"), Command("ask_app", "unknown hi"),
            Command("ask_app", "chatgpt şifrem"), Command("send_message", "whatsapp 12345678901")))
            assertEquals(Action.DENY, Safety.check(cmd).action)
    }
}

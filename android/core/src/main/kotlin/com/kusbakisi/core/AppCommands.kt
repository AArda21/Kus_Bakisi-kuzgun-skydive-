package com.kusbakisi.core

internal object AppCommands {
    val chat = setOf("whatsapp", "telegram", "instagram")
    val assistants = setOf("claude", "chatgpt")
    private val prefix = Regex("""^(whatsapp|telegram|instagram|chatgpt|chat gpt|claude)(?:['’]?(?:ta|da|de|te|ye|a|e))?\s+(?:mesaj\s+)?(gönder|gonder|sor)\s*[:,]?\s+(.+)$""", RegexOption.IGNORE_CASE)
    private val videos = setOf("youtube", "tiktok", "instagram")
    private val actions = mapOf(
        "reklami gec" to "skip", "reklam gec" to "skip", "kanali ac" to "channel", "kanala git" to "channel",
        "begen" to "like", "videoyu begen" to "like", "yeni sekme ac" to "tab", "sekmeleri goster" to "tabs",
        "sonraki sarki" to "next", "onceki sarki" to "prev", "duraklat" to "pause", "oynat" to "play",
        "devam et" to "play", "mesaji oku" to "read", "son mesaji oku" to "read", "mesajini oku" to "read",
        "mesajlari oku" to "read", "sonraki video" to "next", "onceki video" to "prev",
        "sonraki reels" to "next", "onceki reels" to "prev", "sonraki shorts" to "next", "onceki shorts" to "prev"
    )
    val targets = mapOf(
        "skip" to setOf("reklami gec", "skip ad", "skip ads", "reklamlari gec"),
        "channel" to setOf("kanala git", "kanali goruntule", "go to channel", "view channel"),
        "like" to setOf("begen", "like", "videoyu begen"),
        "tabs" to setOf("sekmeleri degistir", "switch tabs", "sekmeler", "tabs"),
        "tab" to setOf("yeni sekme", "new tab"),
        "play" to setOf("oynat", "play", "cal"), "pause" to setOf("duraklat", "pause"),
        "next" to setOf("sonraki", "next", "sonraki sarki"), "prev" to setOf("onceki", "previous", "onceki sarki")
    )

    fun allowed(app: String, action: String) = when {
        app in chat && action == "read" -> true
        app in videos -> action in setOf("like", "next", "prev", "channel") || (app == "youtube" && action == "skip")
        app == "spotify" -> action in setOf("next", "prev", "play", "pause")
        app == "chrome" -> action in setOf("tab", "tabs")
        else -> false
    }

    fun outgoing(raw: String): Command? {
        val m = prefix.matchEntire(raw) ?: return null
        val app = Text.fold(m.groupValues[1]).replace(" ", "")
        val verb = if (Text.fold(m.groupValues[2]) == "sor") "ask_app" else "send_message"
        return Command(verb, "$app " + m.groupValues[3])
    }

    fun shortcut(text: String): Command? {
        val folded = Text.fold(text)
        val first = folded.substringBefore(" ")
        val app = when (first) {
            "shorts" -> "youtube"
            "reels" -> "instagram"
            else -> first
        }
        val rest = folded.substringAfter(" ", "")
        if (app == "chrome" && rest.endsWith(" ara")) return Command("chrome_search", text.substringAfter(" ").substringBeforeLast(" "))
        if (app == "haritada" && rest.endsWith(" yol tarifi")) return Command("directions", text.substringAfter(" ").removeSuffix(" yol tarifi"))
        if (folded in setOf("reklami gec", "reklam gec", "kanali ac", "kanala git"))
            return Command("app_action", "youtube " + actions.getValue(folded))
        if (folded in setOf("sonraki reels", "onceki reels", "sonraki shorts", "onceki shorts"))
            return Command("app_action", (if ("reels" in folded) "instagram " else "youtube ") + actions.getValue(folded))
        val action = actions[rest] ?: return null
        return if (allowed(app, action)) Command("app_action", "$app $action") else null
    }
}

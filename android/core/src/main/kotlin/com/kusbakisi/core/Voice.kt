package com.kusbakisi.core

class WakeGate(private val clock: () -> Long = { System.nanoTime() / 1_000_000 }) {
    private var armedUntil = Long.MIN_VALUE
    private val prefix = Regex("""^(?:hey\s+)?ku[şs](?:[!,:.?\s]+|$)""", RegexOption.IGNORE_CASE)
    private val router = Router()

    fun hear(raw: String, confirming: Boolean = false, manual: Boolean = false): String? {
        val now = clock()
        val text = raw.trim()
        val awake = prefix.containsMatchIn(text)
        val command = prefix.replaceFirst(text, "").trim()
        val armed = now < armedUntil
        armedUntil = Long.MIN_VALUE
        if (router.isStop(text)) return "dur"
        if (confirming) return when (Text.fold(command)) {
            "evet" -> "evet"
            "hayir" -> "hayır"
            else -> null
        }
        if (manual && Text.fold(command) == "kaydir") return "kaydır"
        if (awake && command.isEmpty()) { armedUntil = now + 6_000; return null }
        if ((!awake && !armed) || FastCommands.ignore(command)) return null
        return command
    }

    companion object {
        fun retryDelay(errors: Int) = (400L shl errors.coerceIn(0, 7)).coerceAtMost(30_000L)
    }
}

/** Sadece sabit komutları o oturumda tekrar edebilmek için. Disk, model veya ekran verisi içermez. */
class SafeHistory {
    private val entries = mutableListOf<String>()
    val rows get() = entries.toList()

    fun remember(text: String, plan: List<Command>?) {
        val cmd = plan?.singleOrNull() ?: return
        if (cmd.verb !in setOf("media", "volume", "nav", "scroll", "swipe") &&
            !(cmd.verb == "open_app" && cmd.arg in Apps.packages)) return
        if (text.length > 55 || Safety.check(cmd).action != Action.ALLOW || Safety.secretReason(text).isNotEmpty()) return
        entries.remove(text)
        entries.add(0, text)
        if (entries.size > 12) entries.removeAt(entries.lastIndex)
    }

    fun clear() = entries.clear()
}

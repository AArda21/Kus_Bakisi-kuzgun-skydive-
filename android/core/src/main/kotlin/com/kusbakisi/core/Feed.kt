package com.kusbakisi.core

interface FeedPort {
    fun foreground(): String?
    suspend fun advance(): Boolean
    fun progress(): Float? = null
    fun intervalSeconds(): Int = 12
    fun canListen(): Boolean = true
    fun manual(app: String) {}
}

/** Sürekli kaydırma tek bir kullanıcı isteğidir. Uygulama değişirse geri dönmeyi beklemez. */
class FeedLoop(private val port: FeedPort) {
    suspend fun run(arg: String, active: () -> Boolean, pause: suspend (Long) -> Unit): StepResult {
        if (!FeedLanguage.valid(arg) || !port.canListen()) return StepResult(false, "Önce Ayarlar’dan Kuş dinlemesini aç.")
        val target = Apps.packages.getValue(arg.substringBefore(" "))
        val mode = arg.substringAfter(" ")
        val stopped = StepResult(false, "Uygulama veya dinleme durumu değişti. Kaydırma durdu.")
        var attempts = 0
        while (active() && port.foreground() != target && ++attempts < 8) pause(250)
        fun ready() = active() && port.canListen() && port.foreground() == target
        if (!ready()) return stopped
        if (mode == "manual") {
            port.manual(target)
            return StepResult(true, "Her kaydır dediğinde bir video ilerleyeceğim.")
        }
        val interval = (mode.toIntOrNull() ?: port.intervalSeconds().coerceIn(2, 60)) * 1000L
        while (ready()) {
            var elapsed = 0L
            var previous: Float? = null
            while (ready()) {
                val position = if (mode == "auto") port.progress() else null
                if (position != null && position >= .98f && previous != null && previous < position) break
                if (elapsed >= interval && (position == null || previous == position || elapsed >= 180_000L)) break
                previous = position
                val tick = if (position != null && position > .85f) 250L else 1000L
                pause(tick)
                elapsed += tick
            }
            if (!ready() || !port.advance()) return stopped
        }
        return stopped
    }
}

internal object FeedLanguage {
    private val interval = Regex("""(?:her )?(\d+) saniyede(?: bir)?""")
    private val until = Regex("""\bdur (?:diyene|deyene) (?:kadar|dek)\b""")
    private val grammar = Regex("""(?:tiktok|youtube|shorts|reels|instagram|teker|bir|video|videolari|ben|her|sen|saniyede|kaydir|dedikce|dur|diyene|deyene|kadar|dek|gir|git|ac|basla|kaydirma[yi]+|kaydirma|otomatik|surekli|ta|da|tan|dan|\d+)""")
    fun valid(arg: String) = arg.substringBefore(" ") in setOf("youtube", "tiktok", "instagram") &&
        (arg.substringAfter(" ") in setOf("manual", "auto") || arg.substringAfter(" ").toIntOrNull() in 2..600)

    fun stopText(text: String): String {
        val n = Text.fold(text)
        return if ("kaydir" in n) until.replace(n, "") else n
    }

    fun parse(text: String): List<Command>? {
        val n = Text.fold(text).replace(Regex("""\b(tiktok|youtube|shorts|reels|instagram)(?:ta|tan|da|dan|a|u)\b"""), "$1")
        if (n in setOf("shorts ac", "youtube shorts ac", "shorts gir", "shorts git", "youtube shorts gir",
            "youtube shorts bir video ac")) return listOf(Command("shorts"))
        if (n in setOf("youtube gir youtube shorts bir video ac", "youtube ac youtube shorts bir video ac")) return listOf(Command("open_app", "youtube"), Command("shorts"))
        if (!n.contains("kaydir") || !n.split(" ").all(grammar::matches)) return null
        val manual = "kaydir dedikce" in n
        if (!manual && !until.containsMatchIn(n) && "surekli" !in n && "otomatik" !in n) return null
        val target = when {
            "tiktok" in n -> "tiktok"
            "shorts" in n || "youtube" in n -> "youtube"
            "reels" in n || "instagram" in n -> "instagram"
            else -> return null
        }
        val mode = if (manual) "manual" else interval.find(n)?.groupValues?.get(1) ?: "auto"
        val launch = Regex("""\b(?:gir|git|ac)\b""").containsMatchIn(n)
        return buildList {
            if (launch) add(if (target == "youtube") Command("shorts") else Command("open_app", target))
            add(Command("feed", "$target $mode"))
        }
    }
}

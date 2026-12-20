package com.kusbakisi.core

/** Sayı sözcüklerini yalnızca süre, kaydırma sayısı ve ses yüzdesi konumunda çevirir. */
internal object Spoken {
    private val ones = listOf("sifir", "bir", "iki", "uc", "dort", "bes", "alti", "yedi", "sekiz", "dokuz")
    private val tens = listOf("", "on", "yirmi", "otuz", "kirk", "elli", "altmis", "yetmis", "seksen", "doksan")
    private val duration = Regex("""^([\p{L}]+(?:\s+[\p{L}]+)?)\s+((?:saniye|sn|dakika|dk|saat)\s+sonra\s+.+)$""", RegexOption.IGNORE_CASE)
    private val volume = Regex("""^sesi (?:yüzde\s+|yuzde\s+|%\s*)(.+) yap$""", RegexOption.IGNORE_CASE)
    private val count = Regex("""^([\p{L}\d]+(?:\s+[\p{L}]+)?) ((?:tane )?video kaydır)(?: (.+) saniyede bir)?$""", RegexOption.IGNORE_CASE)

    private fun number(input: String): Int? {
        val words = Text.fold(input).split(" ")
        if (words.size == 1) {
            val n = words[0]
            return n.toIntOrNull() ?: ones.indexOf(n).takeIf { it >= 0 }
                ?: tens.indexOf(n).takeIf { it > 0 }?.times(10) ?: 100.takeIf { n == "yuz" }
        }
        val t = tens.indexOf(words.first())
        val u = ones.indexOf(words.last())
        return if (words.size == 2 && t > 0 && u > 0) 10 * t + u else null
    }

    fun quantities(raw: String): String {
        duration.matchEntire(raw)?.groupValues?.let { m ->
            val n = number(m[1]) ?: return raw
            return "$n " + m[2]
        }
        volume.matchEntire(raw)?.groupValues?.let { m ->
            val n = number(m[1]) ?: return raw
            return "sesi yüzde $n yap"
        }
        count.matchEntire(raw)?.groupValues?.let { m ->
            val n = number(m[1]) ?: return raw
            if (m[3].isBlank()) return "$n video kaydır"
            val delay = number(m[3]) ?: return raw
            return "$n video kaydır $delay saniyede bir"
        }
        return raw
    }

    fun appName(name: String): String = when (Text.fold(name)) {
        "vatsap", "whats app", "whatsappi" -> "whatsapp"
        "kamera", "kamerayi", "kameraya" -> "kamera"
        "ayarlari", "ayarlara", "ayarlar" -> "ayarlar"
        "tik tok", "tiktoku", "tiktoka" -> "tiktok"
        "hesap makinesini" -> "hesap makinesi"
        "chat gpt" -> "chatgpt"
        "spotifyi" -> "spotify"
        else -> name
    }

    private val spotify = Regex("""^spotify(?:dan|da|den|i)? (?:ac )?(.+?) (?:ac|cal|dinle|ara)$""")
    fun spotify(text: String): Command? {
        val m = spotify.matchEntire(Text.fold(text)) ?: return null
        val indexes = m.groups[1]!!.range
        val query = text.substring(indexes).removeSuffix(" şarkısı").removeSuffix(" şarkı")
        if (Text.fold(query) in setOf("sarki", "bir", "bir sarki", "muzik", "uygulamasini")) return null
        return Command("open_url", "https://open.spotify.com/search/" + java.net.URLEncoder.encode(query, "UTF-8"))
    }
}

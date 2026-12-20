package com.kusbakisi.core

/** Yakın eşleme yalnızca bu küçük, yan etkisi sınırlı sözlükte yapılır. */
internal object FastCommands {
    private val gestures = mapOf(
        "saga kaydir" to Command("scroll", "right"), "sola kaydir" to Command("scroll", "left"),
        "asagi kaydir" to Command("scroll", "down"), "yukari kaydir" to Command("scroll", "up"),
        "geri don" to Command("nav", "back"), "bunu kapat" to Command("nav", "back"),
        "ana ekrana don" to Command("nav", "home"), "sonraki video" to Command("swipe", "next 1 2"),
        "onceki video" to Command("swipe", "prev 1 2"), "sesi kis" to Command("volume", "down 5")
    )
    private val negative = Regex("""\b\w*(?:ma|me|mayin|meyin|masin|mesin)\b""")
    private val lead = Regex("""^(?:lutfen |simdi |bana |hemen )+""")
    private val youtube = Regex("""^(?:you ?tube|yu ?tub[eu]?|yut[üu]p|yt)(?: ?(?:dan|den|tan|ten|da|de|ta|te|u|yi))? (.+)$""")
    private val noise = setOf("", "anlayamadim", "anlayamadim durdum", "durdum", "tekrar dene", "anlayamadim tekrar dene", "evet", "hayir")
    fun ignore(text: String) = Text.fold(text) in noise

    fun gesture(text: String): Command? {
        val folded = Text.fold(text).replace(lead, "").removePrefix("ekrani ")
        gestures[folded]?.let { return it }
        if (folded.length !in 6..16 || negative.containsMatchIn(folded)) return null
        return gestures.filterKeys { oneEdit(it, folded) }.values.distinct().singleOrNull()
    }

    private fun oneEdit(a: String, b: String): Boolean {
        if (kotlin.math.abs(a.length - b.length) > 1) return false
        val i = a.commonPrefixWith(b).length
        return when {
            a.length == b.length -> a.drop(i + 1) == b.drop(i + 1)
            a.length < b.length -> a.drop(i) == b.drop(i + 1)
            else -> a.drop(i + 1) == b.drop(i)
        }
    }

    fun correctSite(text: String): String {
        val rest = youtube.matchEntire(Text.fold(text))?.groupValues?.get(1) ?: return text
        // Sorgunun kendisi Türkçe karakterlerini korur.
        return "youtube " + text.takeLast(rest.length)
    }
}

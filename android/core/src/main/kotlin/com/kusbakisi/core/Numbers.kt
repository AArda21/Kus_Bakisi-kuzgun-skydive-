package com.kusbakisi.core

/** "yüzde elli" -> "yüzde 50", "on beş saniyede" -> "15 saniyede" (0–999). */
object Numbers {
    private val ONES = mapOf("sıfır" to 0, "bir" to 1, "iki" to 2, "üç" to 3, "dört" to 4, "beş" to 5, "altı" to 6, "yedi" to 7, "sekiz" to 8, "dokuz" to 9)
    private val TENS = mapOf("on" to 10, "yirmi" to 20, "otuz" to 30, "kırk" to 40, "elli" to 50, "altmış" to 60, "yetmiş" to 70, "seksen" to 80, "doksan" to 90)
    /** "bir" tek başına sayı olarak değiştirilmez ("bir video" gibi) — yalnız başka sayı sözcüğüyle birlikteyse. */
    fun toDigits(s: String): String {
        val words = s.split(" ")
        val out = mutableListOf<String>()
        var i = 0
        while (i < words.size) {
            var j = i; var v = 0; var used = 0
            val w0 = Text.lower(words[j])
            if (w0 == "yüz") { v = 100; j++; used++ }
            else if (ONES[w0] != null && j + 1 < words.size && Text.lower(words[j + 1]) == "yüz") { v = ONES.getValue(w0) * 100; j += 2; used += 2 }
            if (j < words.size) TENS[Text.lower(words[j])]?.let { v += it; j++; used++ }
            if (j < words.size) ONES[Text.lower(words[j])]?.let { o ->
                if (used > 0 || (o != 1 && o != 0)) { v += o; j++; used++ }
            }
            if (used == 0) { out += words[i]; i++ } else { out += v.toString(); i = j }
        }
        return out.joinToString(" ")
    }
}

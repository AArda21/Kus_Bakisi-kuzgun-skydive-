package com.kusbakisi.core

/** Mikrofondan gelen yazıyı süzer: yankı (uygulamanın kendi sesi), Whisper uydurmaları, evet/hayır. */
object Speech {
    private val HALLUCINATION = Regex(
        "altyazı|alt yazı|izlediğiniz için teşekkür|abone olmayı unutma|beğenmeyi unutma|m\\.k\\.|www\\.|\\bamara\\b|thanks for watching|subtitles by",
        RegexOption.IGNORE_CASE)

    /** null: dikkate alınmayacak (boş, uydurma ya da anlamsız). */
    fun clean(text: String?): String? {
        val t = text?.trim()?.trim('.', ' ', '…') ?: return null
        if (t.isEmpty() || t.length > 400) return null
        if (HALLUCINATION.containsMatchIn(t) && t.split(" ").size <= 8) return null
        if (Text.normalize(t).isEmpty()) return null
        return t
    }

    private val YES = setOf("evet", "evt", "tamam", "olur", "onaylıyorum", "onayla", "yap", "devam", "devam et", "aynen", "tabii", "tabi", "evet yap", "kesinlikle")
    private val NO = setOf("hayır", "hayir", "yok", "iptal", "vazgeç", "yapma", "dur", "istemiyorum", "hayır yapma", "olmaz")
    fun yesNo(text: String): Boolean? {
        val n = Text.normalize(text)
        return when {
            n in YES || n.split(" ").firstOrNull() == "evet" -> true
            n in NO || n.split(" ").firstOrNull() in setOf("hayır", "hayir", "iptal") -> false
            else -> null
        }
    }
}

/** Son söylediklerimizi tutar; mikrofon bunları geri duyarsa yankı sayar. */
class EchoGuard(private val windowMs: Long = 20_000) {
    private val recent = ArrayDeque<Pair<Long, Set<String>>>()
    private fun words(s: String) = Text.fold(s).split(" ").filter { it.length >= 2 }.toSet()

    @Synchronized fun spoke(text: String, now: Long) {
        recent.addLast(now to words(text)); while (recent.size > 6) recent.removeFirst()
    }

    @Synchronized fun isEcho(heard: String, now: Long): Boolean {
        val h = words(heard)
        if (h.isEmpty()) return true
        return recent.any { (t, s) -> now - t <= windowMs && s.isNotEmpty() && h.count { it in s }.toDouble() / h.size >= 0.6 }
    }
}

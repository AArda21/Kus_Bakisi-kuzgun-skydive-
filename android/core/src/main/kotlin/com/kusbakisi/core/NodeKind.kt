package com.kusbakisi.core

/** Paket, görünüm kimliği ve etiket ipuçları. Bilinmeyen öğeyi sıralamaya katma. */
object NodeKind {
    private val video = Regex("""\b(?:video title|video renderer|video player|video card|shorts|goruntuleme|izlenme|views|views ago)\b""")
    private val message = Regex("""\b(?:message text|message body|message content|row message text|msg text|message bubble)\b""")
    private val ad = Regex("""\b(?:reklam|ad|sponsorlu|sponsored|advertisement)\b""")

    fun classify(app: String, id: String, label: String, button: Boolean): String {
        val name = Text.fold(id)
        val hint = "$name " + Text.fold(label)
        return when {
            app in Apps.messengers && message.containsMatchIn(name) -> "message"
            !button || ad.containsMatchIn(hint) -> ""
            app == Apps.YOUTUBE && video.containsMatchIn(hint) -> "video"
            "search result" in name || "sonuc" in name || "result title" in name -> "result"
            else -> ""
        }
    }
}

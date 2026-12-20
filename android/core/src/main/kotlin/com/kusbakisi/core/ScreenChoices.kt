package com.kusbakisi.core

import java.security.MessageDigest

/** Ekran metni yerine yalnızca kısa ömürlü bir karşılaştırma değeri saklanır. */
internal class ScreenChoices(private val now: () -> Long) {
    private var signature: ByteArray? = null
    private var expires = 0L

    fun invalidate() { signature = null }

    fun describe(frame: Frame): String? {
        invalidate()
        val buttons = targets(frame)
        if (buttons.isEmpty()) return null
        val labels = buttons.map { it.label }
        if (Regex("""(?:\d[\s.,/-]*){11}""").containsMatchIn(labels.joinToString(" "))) return null
        signature = signature(frame)
        expires = now() + 15_000
        return labels.mapIndexed { i, name -> (i + 1).toString() + " • " + name.take(48) }.joinToString("\n")
    }

    fun consume(frame: Frame, index: Int): Item? {
        val value = signature ?: return null
        invalidate()
        if (now() >= expires || !value.contentEquals(signature(frame))) return null
        return targets(frame).getOrNull(index - 1)
    }

    private fun targets(frame: Frame) = frame.items.filter {
        it.clickable && !it.editable && it.kind != "message" && !Safety.forbiddenRequest(it.risk) &&
            Safety.check(Command("click_text", it.label)).action != Action.DENY
    }.take(10)

    private fun signature(frame: Frame): ByteArray {
        val digest = MessageDigest.getInstance("SHA-256")
        fun add(value: String) {
            digest.update(value.length.toString().toByteArray())
            digest.update(0)
            digest.update(value.toByteArray())
        }
        add(frame.app)
        add(frame.window.toString())
        for (item in frame.items) {
            add(item.key); add(item.label); add(item.risk); add(item.kind); add(item.draft)
            add(item.clickable.toString()); add(item.focused.toString()); add(item.editable.toString())
        }
        return digest.digest()
    }

    companion object {
        private val spoken = listOf("bire", "ikiye", "uce", "dorde", "bese", "altiya", "yediye", "sekize", "dokuza", "ona")
        private val select = Regex("""(\w+) (?:numaraya |numarali dugmeye )?(?:tikla|bas|sec)""")
        private val zone = Regex("""(sag ust|sol ust|sag alt|sol alt|orta)(?:teki|taki|daki|teki[n]e|taki[n]e|daki[n]e)(?: dugmeye| butona)? (?:bas|tikla)""")

        fun parse(s: String): Command? {
            if (s in setOf("dugmeleri numarala", "secenekleri goster", "ekrani numarala", "tiklanabilir ogeleri goster")) return Command("choices")
            val word = select.matchEntire(s)?.groupValues?.get(1)
            if (word != null) {
                val i = word.toIntOrNull() ?: (spoken.indexOf(word) + 1)
                if (i in 1..10) return Command("choose", i.toString())
            }
            return zone.matchEntire(s)?.let { Command("zone", it.groupValues[1]) }
        }
    }
}

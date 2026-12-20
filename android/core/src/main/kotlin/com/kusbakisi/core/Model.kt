package com.kusbakisi.core

import java.util.Locale

data class Command(val verb: String, val arg: String = "")

/** Ekrandaki bir öğe: yazısı, türü (düğme/alan/liste/resim…), 3x3 konumu (sağ-üst, orta, alt…). Yalnız yerelde ve trainsOnData=false modele. */
data class UiItem(val label: String, val role: String = "", val zone: String = "", val clickable: Boolean = true, val scrollable: Boolean = false)

object Zones {
    /** row 0..2 (üst/orta/alt), col 0..2 (sol/orta/sağ) -> "sağ-üst", "üst", "orta", "sol" … */
    fun of(row: Int, col: Int): String {
        val r = listOf("üst", "orta", "alt")[row.coerceIn(0, 2)]; val c = listOf("sol", "orta", "sağ")[col.coerceIn(0, 2)]
        return when { r == "orta" && c == "orta" -> "orta"; c == "orta" -> r; r == "orta" -> c; else -> "$c-$r" }
    }
}

data class StepResult(val ok: Boolean, val detail: String = "")

enum class Action { ALLOW, CONFIRM, DENY }

data class Decision(val action: Action, val reason: String = "")

object Text {
    private val tr = Locale("tr", "TR")
    private val apos = Regex("['’‘`´]\\p{L}+")
    private val punct = Regex("[^\\p{L}\\p{N}\\s:.]")
    private val stray = Regex("(?<!\\d)\\.|\\.(?!\\d)")

    fun lower(s: String): String = s.lowercase(tr)

    fun normalize(s: String): String {
        var t = lower(s)
        t = apos.replace(t, "")
        t = punct.replace(t, " ")
        t = stray.replace(t, " ")
        return t.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }.joinToString(" ")
    }

    private const val FROM = "ıöüğşç"
    private const val TO = "iougsc"
    fun fold(s: String): String = normalize(s).map { c -> val i = FROM.indexOf(c); if (i >= 0) TO[i] else c }.joinToString("")
}

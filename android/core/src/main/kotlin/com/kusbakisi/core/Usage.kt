package com.kusbakisi.core

import java.time.LocalDateTime

/** Yalnızca "hangi uygulama, hangi saat/gün" bilgisi. Ekran içeriği, mesaj, kişi, konum, parola ASLA tutulmaz. */
data class UsageEntry(val app: String, val hour: Int, val dow: Int)

interface UsageStore {
    var enabled: Boolean
    fun record(e: UsageEntry)
    fun all(): List<UsageEntry>
    fun clear()
}

class MemoryUsage : UsageStore {
    override var enabled = false
    private val items = mutableListOf<UsageEntry>()
    override fun record(e: UsageEntry) { if (enabled) { items += e; if (items.size > MAX) items.removeAt(0) } }
    override fun all() = items.toList()
    override fun clear() = items.clear()
    companion object { const val MAX = 500 }
}

object Usage {
    fun clean(app: String): String? {
        val a = app.trim().lowercase()
        return if (a.isEmpty() || a.length > 40 || Safety.secretReason(a).isNotEmpty()) null else a
    }

    fun top(all: List<UsageEntry>, n: Int = 5): List<Pair<String, Int>> =
        all.groupingBy { it.app }.eachCount().entries.sortedByDescending { it.value }.take(n).map { it.key to it.value }

    /** Şu saate (±1 saat) yakın en sık açılan uygulama; en az 3 kayıt ister. */
    fun suggest(all: List<UsageEntry>, now: LocalDateTime): String? {
        val near = all.filter { val d = Math.abs(it.hour - now.hour); minOf(d, 24 - d) <= 1 }
        val best = top(near, 1).firstOrNull() ?: return null
        return if (best.second >= 3) best.first else null
    }

    fun summary(all: List<UsageEntry>): String {
        if (all.isEmpty()) return "Henüz öğrenilmiş bir şey yok."
        val t = top(all, 5).joinToString(", ") { "${it.first} (${it.second})" }
        return "Toplam ${all.size} kayıt. En sık: $t."
    }
}

package com.kusbakisi.core

import java.time.LocalDateTime

interface LocalStore {
    fun get(key: String): String?
    fun put(key: String, value: String?)
}

/** Sabit uygulama sözlüğü × haftanın günü × saat. Serbest metin ve tarih tutulmaz. */
class LocalPreferences(private val store: LocalStore, private val now: () -> LocalDateTime = { LocalDateTime.now() }) {
    var learning: Boolean
        get() = store.get("learn") == "on"
        set(value) = store.put("learn", if (value) "on" else null)

    private data class Count(val app: String, val day: Int, val hour: Int, val count: Int)

    private fun counts(): List<Count> = store.get("counts").orEmpty().lines().mapNotNull { line ->
        val parts = line.split(" ")
        if (parts.size != 4 || parts[0] !in Apps.packages) return@mapNotNull null
        val day = parts[1].toIntOrNull()?.takeIf { it in 1..7 } ?: return@mapNotNull null
        val hour = parts[2].toIntOrNull()?.takeIf { it in 0..23 } ?: return@mapNotNull null
        val count = parts[3].toIntOrNull()?.takeIf { it in 1..9999 } ?: return@mapNotNull null
        Count(parts[0], day, hour, count)
    }

    fun record(app: String) {
        if (!learning || app !in Apps.packages) return
        val time = now()
        val rows = counts().toMutableList()
        val i = rows.indexOfFirst { it.app == app && it.day == time.dayOfWeek.value && it.hour == time.hour }
        if (i < 0) rows.add(Count(app, time.dayOfWeek.value, time.hour, 1))
        else rows[i] = rows[i].copy(count = (rows[i].count + 1).coerceAtMost(9999))
        store.put("counts", rows.joinToString("\n") { listOf(it.app, it.day, it.hour, it.count).joinToString(" ") })
    }

    fun summary(): String {
        val days = listOf("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")
        return counts().sortedByDescending { it.count }.joinToString("\n") {
            it.app + " • " + days[it.day - 1] + " " + it.hour + ".00 • " + it.count + " kez"
        }.ifBlank { "Öğrenilmiş bilgi yok." }
    }

    fun suggest(): String {
        if (!learning) return "Öğrenme kapalı."
        val time = now()
        val top = counts().filter { it.hour == time.hour }.groupBy { it.app }.mapValues { (_, rows) ->
            rows.sumOf { it.count * if (it.day == time.dayOfWeek.value) 2 else 1 }
        }.maxByOrNull { it.value } ?: return "Bu saat için henüz önerim yok."
        return "Bu saatte sık açtığın uygulama • " + top.key + "."
    }

    fun clear() = store.put("counts", null)

    // Rutinler açık bir kaydetme talebiyle oluşturulur. Dikte, kişi ve konum kabul edilmez.
    private fun allowed(cmd: Command) = Safety.check(cmd).action != Action.DENY && when (cmd.verb) {
        "media", "volume", "dnd" -> true
        "open_app" -> cmd.arg in Apps.packages || cmd.arg in setOf("notlar", "kamera", "hesap makinesi")
        else -> false
    }

    fun save(name: String, plan: List<Command>?): Boolean {
        if (name !in modes || plan == null || plan.size !in 1..Controller.MAX_STEPS || !plan.all(::allowed)) return false
        store.put("mode.$name", plan.joinToString("\n") { it.verb + " " + it.arg })
        return true
    }

    fun mode(name: String): List<Command>? = store.get("mode.$name")?.lines()
        ?.map { Command(it.substringBefore(" "), it.substringAfter(" ", "")) }
        ?.takeIf { name in modes && it.size in 1..Controller.MAX_STEPS && it.all(::allowed) }

    companion object {
        val modes = setOf("ders modu", "aksam modu", "sabah modu", "odak modu", "her zamanki modum")
        fun command(raw: String): Command? {
            val n = Text.fold(raw)
            val name = n.substringBefore(":").trim()
            if (name in modes) return if (':' in raw) Command("mode_save", "$name:" + raw.substringAfter(":"))
                else Command("mode", name)
            return when (n) {
                "ogrenmeyi ac" -> Command("learning", "on")
                "ogrenmeyi kapat" -> Command("learning", "off")
                "ogrendiklerini goster", "sik kullandiklarim" -> Command("learning", "show")
                "simdi ne acayim", "uygulama oner" -> Command("learning", "suggest")
                "ogrendiklerini sil", "hepsini sil" -> Command("learning", "clear")
                else -> null
            }
        }
    }
}

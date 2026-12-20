package com.kusbakisi.core

/** Kullanıcının açıkça "hatırla" dediği kısa bilgiler (yerelde). Gizli bilgi (parola, kart, kimlik) kabul edilmez. */
interface FactStore {
    fun all(): List<String>
    fun add(text: String): Boolean
    /** İçinde geçen kelimeye göre siler; silinen sayısı. */
    fun remove(query: String): Int
}

class MemoryFacts : FactStore {
    private val items = mutableListOf<String>()
    override fun all() = items.toList()
    override fun add(text: String): Boolean {
        val t = text.trim()
        if (t.isEmpty() || t.length > 200 || Safety.secretReason(t).isNotEmpty() || items.size >= 100) return false
        items.removeAll { Text.fold(it) == Text.fold(t) }; items += t; return true
    }
    override fun remove(query: String): Int {
        val q = Text.fold(query); if (q.isEmpty()) return 0
        val before = items.size; items.removeAll { Text.fold(it).contains(q) }; return before - items.size
    }
}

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

/** Kullanıcının kendini anlattığı metin ("beni tanı"): telefonda durur; yalnızca eğitimde veri kullanmayan modellere gider. */
interface ProfileStore {
    fun get(): String
    /** Parola/kart/kimlik içeriyorsa ya da çok uzunsa false. */
    fun set(text: String): Boolean
    fun clear()
}

class MemoryProfile : ProfileStore {
    private var t = ""
    override fun get() = t
    override fun set(text: String): Boolean {
        val s = text.trim()
        if (s.length > MAX || Safety.secretReason(s).isNotEmpty()) return false
        t = s; return true
    }
    override fun clear() { t = "" }
    companion object { const val MAX = 6000 }
}

package com.kusbakisi.core

import kotlin.math.sqrt

/** Konuşmacı vektörü (x-vector) hesapları. Vektörün kendisi telefonda üretilir ve yalnızca telefonda saklanır. */
object Voiceprint {
    const val TIGHT = 0.45; const val NORMAL = 0.55; const val LOOSE = 0.70

    fun parse(s: String?): FloatArray? {
        if (s.isNullOrBlank()) return null
        val v = s.split(",").mapNotNull { it.trim().toFloatOrNull() }
        return v.takeIf { it.size >= 16 }?.toFloatArray()
    }
    fun format(v: FloatArray) = v.joinToString(",")

    fun mean(vs: List<FloatArray>): FloatArray? {
        if (vs.isEmpty() || vs.any { it.size != vs[0].size }) return null
        // Her vektör önce birim uzunluğa getirilir: biri diğerlerinden "yüksek sesli" diye baskın çıkmasın.
        val out = FloatArray(vs[0].size)
        for (v in vs) { val n = norm(v).takeIf { it > 0 } ?: continue; for (i in out.indices) out[i] += v[i] / n.toFloat() }
        for (i in out.indices) out[i] /= vs.size
        return out
    }

    private fun norm(v: FloatArray): Double { var s = 0.0; for (x in v) s += x.toDouble() * x; return sqrt(s) }

    /** 1 - kosinüs benzerliği: 0 aynı yön, 1 dik, 2 zıt. Boyut uyuşmazsa ya da sıfır vektörse 2 (kabul etme). */
    fun distance(a: FloatArray, b: FloatArray): Double {
        if (a.size != b.size || a.isEmpty()) return 2.0
        var dot = 0.0; for (i in a.indices) dot += a[i].toDouble() * b[i]
        val na = norm(a); val nb = norm(b)
        if (na == 0.0 || nb == 0.0) return 2.0
        return 1.0 - dot / (na * nb)
    }

    fun same(a: FloatArray, b: FloatArray, threshold: Double) = distance(a, b) <= threshold

    /** Kayıtlı bir ses izi varsa ve vektör hesaplanabildiyse karşılaştırır; hesaplanamazsa KABUL eder (kullanıcıyı kilitleme). */
    fun accept(enrolled: FloatArray?, sample: FloatArray?, threshold: Double): Boolean =
        enrolled == null || sample == null || same(enrolled, sample, threshold)

    /** Çevrimdışı "dur" algılama: yalnızca bu tek sözcükler (ya da tekrarı) durdurur; başka sözcük karışırsa durdurmaz. */
    val STOP_WORDS = setOf("dur", "yeter", "kes", "sus", "bekle", "iptal", "durdur", "vazgeç")
    fun isStopOnly(text: String): Boolean {
        val w = text.trim().lowercase().split(Regex("\\s+")).filter { it.isNotEmpty() }
        return w.isNotEmpty() && w.size <= 3 && w.all { it in STOP_WORDS }
    }
}

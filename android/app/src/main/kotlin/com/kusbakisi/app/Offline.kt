package com.kusbakisi.app

import android.content.Context
import com.kusbakisi.core.Voiceprint
import org.vosk.Model
import org.vosk.Recognizer
import org.vosk.SpeakerModel
import java.io.File
import kotlin.concurrent.thread

/**
 * Tamamen telefonda (internetsiz) çalışan iki özellik, Vosk ile:
 *  1) Anlık "dur / yeter / kes" algılama: yalnızca bu sözcüklere kilitli küçük bir tanıyıcı; uygulama konuşurken ya da Whisper
 *     beklerken bile durdurur.
 *  2) Konuşmacı doğrulama: sesin x-vector'ü kaydedilir; "yalnızca beni dinle" açıkken başka seslerden gelen cümleler Whisper'a gitmez.
 * Modeller APK içindedir (assets), ilk açılışta uygulama klasörüne açılır. Hiçbir ses ya da vektör telefondan çıkmaz.
 */
object Offline {
    @Volatile var ready = false; private set
    @Volatile var status = "Çevrimdışı modeller yükleniyor…"; private set
    var onStop: (() -> Unit)? = null
    @Volatile var enrolling = 0
    private val samples = mutableListOf<FloatArray>()
    private var model: Model? = null
    private var spk: SpeakerModel? = null
    private var stopRec: Recognizer? = null
    private var lastFire = 0L
    private var streak = 0
    private val lock = Any()
    private lateinit var ctx: Context
    private val prefs get() = Brain.prefs

    fun init(c: Context) {
        ctx = c.applicationContext
        if (ready) return
        thread(name = "vosk-init") {
            try {
                val root = File(ctx.filesDir, "vosk"); root.mkdirs()
                val tr = unpack("vosk-tr", File(root, "tr-0.3")); val sp = unpack("vosk-spk", File(root, "spk-0.4"))
                val m = Model(tr.absolutePath)
                synchronized(lock) {
                    model = m; spk = SpeakerModel(sp.absolutePath)
                    stopRec = Recognizer(m, 16000f, "[\"" + Voiceprint.STOP_WORDS.joinToString("\", \"") + "\", \"[unk]\"]")
                }
                ready = true; status = "Çevrimdışı modeller hazır"
            } catch (e: Throwable) { status = "Çevrimdışı modeller yüklenemedi: ${e.javaClass.simpleName}" }
        }
    }

    /** assets/<dir> klasörünü hedefe kopyalar (bir kez; bitti işareti ile). */
    private fun unpack(dir: String, dest: File): File {
        val done = File(dest, ".ok")
        if (done.exists()) return dest
        dest.deleteRecursively(); dest.mkdirs()
        fun copy(path: String, out: File) {
            val kids = ctx.assets.list(path) ?: emptyArray()
            if (kids.isEmpty()) { ctx.assets.open(path).use { i -> out.outputStream().use { o -> i.copyTo(o) } } }
            else { out.mkdirs(); for (k in kids) copy("$path/$k", File(out, k)) }
        }
        copy(dir, dest); done.writeText("ok")
        return dest
    }

    /** VoiceCapture her 30 ms'lik karede çağırır (uygulama konuşurken de). "dur" algılanırsa onStop çalışır. */
    fun feed(buf: ShortArray, n: Int) {
        if (!ready) return
        val hit = synchronized(lock) {
            val r = stopRec ?: return
            val ended = r.acceptWaveForm(buf, n)
            val text = Regex("\"(?:text|partial)\"\\s*:\\s*\"([^\"]*)\"").find(if (ended) r.result else r.partialResult)?.groupValues?.get(1) ?: ""
            if (ended) { streak = 0; if (Voiceprint.isStopOnly(text)) true else false }
            else if (Voiceprint.isStopOnly(text)) { streak++; streak >= 3 } else { streak = 0; false }
        }
        val now = System.currentTimeMillis()
        if (hit && now - lastFire > 1500) { lastFire = now; synchronized(lock) { stopRec?.reset(); streak = 0 }; onStop?.invoke() }
    }

    // ---- konuşmacı doğrulama
    val enrolled: FloatArray? get() = Voiceprint.parse(prefs.getString("voiceprint", null))
    var speakerLock: Boolean
        get() = prefs.getBoolean("speaker_lock", false) && enrolled != null
        set(v) { prefs.edit().putBoolean("speaker_lock", v).apply() }
    val threshold get() = prefs.getFloat("speaker_thr", Voiceprint.NORMAL.toFloat()).toDouble()
    fun setStrictness(t: Double) { prefs.edit().putFloat("speaker_thr", t.toFloat()).apply() }
    fun clearVoice() { prefs.edit().remove("voiceprint").putBoolean("speaker_lock", false).apply() }
    fun startEnroll() { synchronized(samples) { samples.clear() }; enrolling = 3 }

    /** wav'dan x-vector; konuşma çok kısaysa ya da model hazır değilse null. */
    private fun vector(wav: ByteArray): FloatArray? {
        if (!ready || wav.size < 44 + 16000 * 2 * 3 / 2) return null            // en az ~1,5 sn
        return try {
            val m = model ?: return null; val s = spk ?: return null
            val r = Recognizer(m, 16000f, s)
            try {
                r.acceptWaveForm(wav.copyOfRange(44, wav.size), wav.size - 44)
                val json = r.finalResult
                val arr = Regex("\"spk\"\\s*:\\s*\\[([^\\]]*)\\]").find(json)?.groupValues?.get(1) ?: return null
                Voiceprint.parse(arr)
            } finally { r.close() }
        } catch (e: Throwable) { null }
    }

    /**
     * Whisper'a göndermeden önce çağrılır. false: bu cümleyi yok say (ses kaydı alınıyor ya da başka birinin sesi).
     */
    fun gate(wav: ByteArray): Boolean {
        if (enrolling > 0) {
            val v = vector(wav)
            if (v == null) { Brain.say("Çok kısa ya da ses modeli hazır değil. Biraz daha uzun bir cümle söyle."); return false }
            val done: Boolean
            synchronized(samples) { samples += v; enrolling--; done = enrolling == 0 }
            if (done) {
                val avg = synchronized(samples) { Voiceprint.mean(samples.toList()) }
                if (avg != null) { prefs.edit().putString("voiceprint", Voiceprint.format(avg)).apply(); Brain.say("Sesin kaydedildi. \"Sadece benim sesimi dinle\" dersen yalnızca seni dinlerim.") }
                else Brain.say("Ses kaydı olmadı, tekrar dene: \"sesimi öğren\".")
            } else Brain.say("Güzel. $enrolling tane daha söyle.")
            return false
        }
        if (!speakerLock) return true
        return Voiceprint.accept(enrolled, vector(wav), threshold)
    }
}

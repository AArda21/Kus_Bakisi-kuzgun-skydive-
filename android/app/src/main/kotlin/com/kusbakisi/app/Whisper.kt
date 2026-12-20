package com.kusbakisi.app

import com.kusbakisi.core.NetLog
import java.io.DataOutputStream
import java.net.HttpURLConnection
import java.net.URL

/** Groq Whisper ile Türkçe konuşmayı yazıya döker. Yalnızca kullanıcının sesi gider; Groq bunu eğitimde kullanmaz. */
object Whisper {
    private val MODELS = listOf("whisper-large-v3-turbo", "whisper-large-v3")
    private var mi = 0
    /** Sık geçen sözcükler: tanımayı bu yöne çeker. */
    private const val HINT = "Kuş Bakışı. YouTube, Shorts, TikTok, Instagram, Reels, WhatsApp, Spotify, kaydır, sağa kaydır, sola kaydır, sonraki video, dur, aç, kapat, geri, ana ekran, sesi kıs, sesi aç, tıkla, ekranda ne var."

    fun transcribe(wav: ByteArray, key: String): String? {
        if (key.isBlank()) return null
        while (mi < MODELS.size) {
            val r = post(wav, key, MODELS[mi])
            if (r != null) return r
            if (!NetLog.modelGone()) return null
            mi++
        }
        mi = 0; return null
    }

    private fun post(wav: ByteArray, key: String, model: String): String? {
        val boundary = "kus" + System.nanoTime()
        val c = URL("https://api.groq.com/openai/v1/audio/transcriptions").openConnection() as HttpURLConnection
        return try {
            c.requestMethod = "POST"; c.doOutput = true; c.connectTimeout = 8000; c.readTimeout = 20000
            c.setRequestProperty("Authorization", "Bearer ${key.trim()}")
            c.setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
            DataOutputStream(c.outputStream).use { o ->
                fun field(n: String, v: String) { o.writeBytes("--$boundary\r\nContent-Disposition: form-data; name=\"$n\"\r\n\r\n"); o.write(v.toByteArray()); o.writeBytes("\r\n") }
                field("model", model); field("language", "tr"); field("response_format", "json"); field("temperature", "0"); field("prompt", HINT)
                o.writeBytes("--$boundary\r\nContent-Disposition: form-data; name=\"file\"; filename=\"ses.wav\"\r\nContent-Type: audio/wav\r\n\r\n")
                o.write(wav); o.writeBytes("\r\n--$boundary--\r\n")
            }
            NetLog.code = c.responseCode
            if (c.responseCode !in 200..299) {
                NetLog.last = "Ses tanıma HTTP ${c.responseCode}: " + (c.errorStream?.bufferedReader()?.readText() ?: "").take(140); null
            } else {
                val body = c.inputStream.bufferedReader().readText()
                Regex("\"text\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"").find(body)?.groupValues?.get(1)
                    ?.replace(Regex("\\\\u([0-9a-fA-F]{4})")) { it.groupValues[1].toInt(16).toChar().toString() }
                    ?.replace("\\n", " ")?.replace("\\\"", "\"")?.replace("\\\\", "\\")
            }
        } catch (e: Exception) { NetLog.code = -1; NetLog.last = "Ses tanıma: bağlantı yok"; null } finally { c.disconnect() }
    }
}

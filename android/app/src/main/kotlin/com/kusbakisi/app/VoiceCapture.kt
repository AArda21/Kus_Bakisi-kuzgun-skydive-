package com.kusbakisi.app

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.AutomaticGainControl
import android.media.audiofx.NoiseSuppressor
import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.sqrt

/**
 * Mikrofonu "görüntülü arama" modunda açar: telefonun kendi hoparlöründen çıkan ses (video, uygulamanın konuşması)
 * yankı engelleyiciyle mikrofondan çıkarılır. Konuşma başlayınca kaydeder, susunca bırakır (enerji tabanlı VAD).
 */
class VoiceCapture {
    companion object { const val RATE = 16000; private const val FRAME = 480 /* 30 ms */ }

    private var rec: AudioRecord? = null
    private val fx = mutableListOf<android.media.audiofx.AudioEffect>()
    var hasEchoCancel = false; private set

    @SuppressLint("MissingPermission")
    private fun open(): AudioRecord {
        rec?.let { return it }
        val min = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val size = maxOf(min, FRAME * 2 * 20)
        val r = try {
            AudioRecord(MediaRecorder.AudioSource.VOICE_COMMUNICATION, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size)
                .takeIf { it.state == AudioRecord.STATE_INITIALIZED }
        } catch (e: Exception) { null } ?: AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size)
        val sid = r.audioSessionId
        if (AcousticEchoCanceler.isAvailable()) AcousticEchoCanceler.create(sid)?.let { it.enabled = true; fx += it; hasEchoCancel = true }
        if (NoiseSuppressor.isAvailable()) NoiseSuppressor.create(sid)?.let { it.enabled = true; fx += it }
        // AGC kapalı: arka plan sesini (video) büyütüp konuşma sanmasın.
        r.startRecording()
        rec = r
        return r
    }

    private var floor = 300.0

    /**
     * Bir konuşma parçası bekler. pause() true olduğu sürece (uygulama konuşurken) dinlemez.
     * Konuşma yoksa ya da iptal edilirse null döner. Dönen: 16 kHz mono WAV.
     */
    fun nextUtterance(pause: () -> Boolean, cancelled: () -> Boolean, onStart: () -> Unit = {}, maxMs: Int = 15_000): ByteArray? {
        val r = open()
        val buf = ShortArray(FRAME)
        val pre = ArrayDeque<ShortArray>()          // konuşmanın başı kesilmesin diye ~300 ms önceden tut
        val out = ByteArrayOutputStream()
        var speaking = false; var silentMs = 0; var speechMs = 0; var totalMs = 0
        while (!cancelled()) {
            val n = r.read(buf, 0, FRAME)
            if (n <= 0) continue
            Offline.feed(buf, n)                       // internetsiz anlık "dur" algılama (uygulama konuşurken de)
            if (pause()) {
                // Uygulama konuşmaya başladı. O ana dek söylediklerin yeterince uzunsa kaybolmasın, teslim et.
                if (speaking) return if (speechMs >= 400) wav(out.toByteArray()) else null
                pre.clear(); continue
            }
            var sum = 0.0
            for (i in 0 until n) sum += buf[i].toDouble() * buf[i]
            val rms = sqrt(sum / n)
            val threshold = maxOf(floor * 2.6, 550.0)
            if (!speaking) {
                floor = floor * 0.97 + rms * 0.03
                pre.addLast(buf.copyOf(n)); if (pre.size > 10) pre.removeFirst()
                if (rms > threshold) {
                    speaking = true; onStart()
                    for (p in pre) writePcm(out, p)
                }
            } else {
                writePcm(out, buf.copyOf(n))
                totalMs += 30
                if (rms > threshold * 0.6) { speechMs += 30; silentMs = 0 } else silentMs += 30
                if (silentMs >= 700 || totalMs >= maxMs) {
                    return if (speechMs >= 250) wav(out.toByteArray()) else { speaking = false; out.reset(); speechMs = 0; totalMs = 0; silentMs = 0; null }
                }
            }
        }
        return null
    }

    private fun writePcm(out: ByteArrayOutputStream, s: ShortArray) {
        val b = ByteBuffer.allocate(s.size * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (v in s) b.putShort(v)
        out.write(b.array())
    }

    private fun wav(pcm: ByteArray): ByteArray {
        val h = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN)
        h.put("RIFF".toByteArray()); h.putInt(36 + pcm.size); h.put("WAVE".toByteArray())
        h.put("fmt ".toByteArray()); h.putInt(16); h.putShort(1); h.putShort(1); h.putInt(RATE); h.putInt(RATE * 2); h.putShort(2); h.putShort(16)
        h.put("data".toByteArray()); h.putInt(pcm.size)
        return h.array() + pcm
    }

    fun release() {
        fx.forEach { try { it.release() } catch (_: Exception) {} }; fx.clear()
        try { rec?.stop() } catch (_: Exception) {}
        rec?.release(); rec = null
    }
}

package com.kusbakisi.app

import android.Manifest
import android.app.*
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.os.*
import android.speech.SpeechRecognizer
import com.kusbakisi.core.WakeGate

/** Kullanıcı açar. Mikrofon açıkken kalıcı Dur bildirimi bulunur. Ses dosyası oluşturulmaz. */
class WakeService : Service() {
    private val app get() = application as KusApp
    private val input by lazy { SpeechInput(this) }
    private val gate = WakeGate()
    private val handler = Handler(Looper.getMainLooper())
    private var errors = 0
    private var running = false
    private var single = false
    override fun onBind(intent: Intent?) = null

    override fun onStartCommand(intent: Intent?, flags: Int, id: Int): Int {
        if (intent?.action == "stop") { app.stop(); stopSelf(); return START_NOT_STICKY }
        if (running) return START_NOT_STICKY
        try {
            val channel = "local_voice"
            getSystemService(NotificationManager::class.java).createNotificationChannel(
                NotificationChannel(channel, "Eller serbest", NotificationManager.IMPORTANCE_LOW))
            val open = PendingIntent.getActivity(this, 1, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
            val stop = PendingIntent.getService(this, 2, Intent(this, WakeService::class.java).setAction("stop"), PendingIntent.FLAG_IMMUTABLE)
            val notification = Notification.Builder(this, channel).setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentTitle("Kuş • Yerel dinleme açık").setContentText("Komut için “Kuş”, bitirmek için “Dur” de.")
                .setOngoing(true).setContentIntent(open).addAction(Notification.Action.Builder(null, "Dur", stop).build()).build()
            if (Build.VERSION.SDK_INT >= 30) startForeground(13, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            else startForeground(13, notification)
            if (!SpeechInput.onDevice(this) || checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
                throw SecurityException()
            running = true
            app.wake = this
            app.initSpeech()
            app.activity?.refresh()
            listen()
        } catch (_: RuntimeException) {
            app.say("Cihazda yerel Türkçe tanıma veya mikrofon izni yok.")
            finishListening()
        }
        return START_NOT_STICKY
    }

    private fun schedule(ms: Long) {
        handler.removeCallbacksAndMessages(null)
        if (running) handler.postDelayed({ listen() }, ms)
    }

    fun pauseForSpeech() {
        input.close()
        schedule(500)
    }

    fun direct() {
        if (!running || app.confirming) return
        single = true
        schedule(0)
    }

    private fun listen() {
        if (!running) return
        if (app.locked) { single = false; schedule(3500); return }
        if (app.speaking) { schedule(400); return }
        val approval = app.confirming
        val direct = single
        single = false
        // Takılı kalan tanıyıcı yeni bir oturumla değiştirilir.
        schedule(24_000)
        input.start(true, { partial ->
            if (direct) app.activity?.transcript(partial)
        }) { raw, error ->
            if (!running) return@start
            if (error in setOf(SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS, SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED,
                    SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE)) {
                app.say("Türkçe çevrimdışı dil paketini ve mikrofon iznini denetle.")
                finishListening()
                return@start
            }
            errors = if (error == 0 || error == SpeechRecognizer.ERROR_NO_MATCH || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) 0 else errors + 1
            if (errors >= 6) {
                app.say("Ses tanıma yanıt vermedi. Dinlemeyi kapattım.")
                finishListening()
                return@start
            }
            if (raw != null && !app.locked && !app.speaking) {
                val command = if (direct && !approval) raw else gate.hear(raw, approval, app.manualPackage != null)
                if (command != null && (approval == app.confirming || command == "dur")) {
                    app.activity?.transcript(command)
                    app.submit(command)
                }
            }
            schedule(WakeGate.retryDelay(errors))
        }
    }

    fun finishListening() {
        running = false
        app.manualPackage = null
        handler.removeCallbacksAndMessages(null)
        input.close()
        if (app.wake === this) app.wake = null
        app.activity?.refresh()
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        if (running) {
            running = false
            handler.removeCallbacksAndMessages(null)
            input.close()
            if (app.wake === this) app.wake = null
            app.activity?.refresh()
        }
        super.onDestroy()
    }
}

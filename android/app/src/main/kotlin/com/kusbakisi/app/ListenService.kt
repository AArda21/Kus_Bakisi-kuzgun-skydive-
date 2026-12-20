package com.kusbakisi.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.IBinder
import com.kusbakisi.core.NetLog
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

/** Eller serbest: başka uygulamadayken de dinler (bildirimde görünür, oradan durdurulur). */
class ListenService : Service() {
    companion object {
        @Volatile var running = false; private set
        fun start(ctx: Context) = ctx.startForegroundService(Intent(ctx, ListenService::class.java))
        fun stop(ctx: Context) = ctx.stopService(Intent(ctx, ListenService::class.java))
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var job: Job? = null

    override fun onBind(i: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == "stop") { stopSelf(); return START_NOT_STICKY }
        Brain.init(this)
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel("kus_listen", "Kuş Bakışı dinliyor", NotificationManager.IMPORTANCE_LOW))
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val stop = PendingIntent.getService(this, 1, Intent(this, ListenService::class.java).setAction("stop"), PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, "kus_listen").setContentTitle("Kuş Bakışı dinliyor")
            .setContentText("Konuş: “kaydır”, “geri”, “dur”…").setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentIntent(open).addAction(Notification.Action.Builder(null, "Durdur", stop).build()).setOngoing(true).build()
        startForeground(7, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        if (job?.isActive != true) job = scope.launch { loop() }
        running = true
        return START_STICKY
    }

    private suspend fun loop() {
        val cap = VoiceCapture()
        var warned = false
        try {
            while (scope.isActive) {
                val key = Brain.key("groq_key")
                if (key.isBlank()) { Brain.note("Arka planda dinleme için ⚙ Ayarlar'a Groq anahtarı gir."); break }
                Brain.live(if (Brain.busy) null else "Dinliyorum…")
                val wav = cap.nextUtterance(pause = { Brain.speaking }, cancelled = { !scope.isActive }, onStart = { Brain.live("…") }) ?: continue
                Brain.live("Anlıyorum…")
                val text = Whisper.transcribe(wav, key)
                if (text == null) {
                    if (!warned) { Brain.note("Ses yazıya dökülemedi: ${NetLog.last.take(120)}"); warned = true }
                    Brain.live(null); delay(500); continue
                }
                warned = false
                Brain.live(null)
                Brain.heard(text)
                delay(200)
            }
        } catch (e: SecurityException) {
            Brain.note("Mikrofon izni yok.")
        } finally { cap.release(); Brain.live(null) }
        stopSelf()
    }

    override fun onDestroy() { running = false; job?.cancel(); scope.coroutineContext[Job]?.cancel(); super.onDestroy() }
}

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
        /** Tek cümle dinle, sonra kapan (Kuş düğmesi / kısayol). Sürekli dinleme açıksa zaten dinliyordur. */
        fun once(ctx: Context) { if (!running) ctx.startForegroundService(Intent(ctx, ListenService::class.java).setAction("once")) }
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
        val n = Notification.Builder(this, "kus_listen").setContentTitle(if (intent?.action == "once") "Kuş Bakışı seni dinliyor" else "Kuş Bakışı dinliyor")
            .setContentText("Konuş: “kaydır”, “geri”, “dur”…").setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentIntent(open).addAction(Notification.Action.Builder(null, "Durdur", stop).build()).setOngoing(true).build()
        startForeground(7, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        val single = intent?.action == "once"
        if (job?.isActive != true) job = scope.launch { loop(single) }
        running = intent?.action != "once"
        return if (intent?.action == "once") START_NOT_STICKY else START_STICKY
    }

    private suspend fun loop(single: Boolean = false) {
        val cap = VoiceCapture()
        var warned = false
        try {
            while (scope.isActive) {
                val key = Brain.key("groq_key")
                if (key.isBlank()) { Brain.note("Arka planda dinleme için ⚙ Ayarlar'a Groq anahtarı gir."); break }
                Brain.live(if (Brain.busy) null else "Dinliyorum…"); Brain.bubble("listen")
                val wav = cap.nextUtterance(pause = { Brain.speaking }, cancelled = { !scope.isActive }, onStart = { Brain.live("…") }, maxMs = 15_000)
                Brain.bubble("idle")
                if (wav == null) { if (single) break else continue }
                if (!Offline.gate(wav)) { Brain.live(null); if (single) break else continue }   // başkasının sesi ya da ses kaydı
                Brain.live("Anlıyorum…")
                val text = Whisper.transcribe(wav, key)
                if (text == null) {
                    if (!warned) { Brain.note("Ses yazıya dökülemedi: ${NetLog.last.take(120)}"); warned = true }
                    Brain.live(null); delay(500); continue
                }
                warned = false
                Brain.live(null)
                Brain.heard(text)
                if (single) break
                delay(200)
            }
        } catch (e: SecurityException) {
            Brain.note("Mikrofon izni yok.")
        } finally { cap.release(); Brain.live(null); Brain.bubble("idle") }
        stopSelf()
    }

    override fun onDestroy() { running = false; job?.cancel(); scope.coroutineContext[Job]?.cancel(); super.onDestroy() }
}

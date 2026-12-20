package com.kusbakisi.app

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.SystemClock
import android.provider.Settings
import com.kusbakisi.core.Router
import com.kusbakisi.core.TimerQueue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

internal fun deviceTimers(context: Context): TimerQueue {
    val ctx = context.applicationContext
    val store = DeviceStore(ctx, "timers")
    val alarms = ctx.getSystemService(AlarmManager::class.java)
    fun token(id: String): PendingIntent {
        val intent = Intent(ctx, TimerReceiver::class.java).setData(Uri.fromParts("kus-alarm", id, null))
        return PendingIntent.getBroadcast(ctx, 0, intent, PendingIntent.FLAG_IMMUTABLE)
    }
    val queue = TimerQueue(store, { id, seconds ->
        alarms.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, SystemClock.elapsedRealtime() + 1000L * seconds, token(id))
        true
    }, { alarms.cancel(token(it)) })
    // ELAPSED_REALTIME alarmları cihaz yeniden başlatıldığında silinir.
    val boot = Settings.Global.getInt(ctx.contentResolver, Settings.Global.BOOT_COUNT, -1).toString()
    if (store.get("boot") != boot) {
        queue.cancelAll()
        store.put("boot", boot)
    }
    return queue
}

class TimerReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val id = intent.data?.schemeSpecificPart ?: return
        val command = deviceTimers(context).take(id) ?: return
        val completion = goAsync()
        CoroutineScope(Dispatchers.Main.immediate).launch {
            try {
                val platform = PhonePlatform(context.applicationContext, Router())
                val result = platform.run(command)
                if (!result.ok && command.verb != "notify")
                    platform.run(com.kusbakisi.core.Command("notify", "Zamanlanan işlem uygulanamadı."))
            } finally { completion.finish() }
        }
    }
}

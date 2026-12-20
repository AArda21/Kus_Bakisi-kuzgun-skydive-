package com.kusbakisi.app

import android.content.ComponentName
import android.content.Context
import android.media.MediaMetadata
import android.media.session.MediaSessionManager
import android.media.session.PlaybackState
import android.os.SystemClock
import android.service.notification.NotificationListenerService
import android.provider.Settings

/** Yalnızca medya oturumlarını (video konumu/süresi) okumak için gereken bildirim erişimi. Bildirim içeriği OKUNMAZ, saklanmaz. */
class NotifListener : NotificationListenerService()

object MediaWatch {
    fun granted(ctx: Context): Boolean =
        Settings.Secure.getString(ctx.contentResolver, "enabled_notification_listeners")?.contains(ctx.packageName) == true

    /** Çalan videonun (konum, süre) ms; erişim yoksa ya da bilinmiyorsa null. */
    fun playback(ctx: Context, preferPkg: String?): Pair<Long, Long>? {
        if (!granted(ctx)) return null
        return try {
            val msm = ctx.getSystemService(MediaSessionManager::class.java)
            val sessions = msm.getActiveSessions(ComponentName(ctx, NotifListener::class.java))
            val c = sessions.firstOrNull { it.packageName == preferPkg && it.playbackState?.state == PlaybackState.STATE_PLAYING }
                ?: sessions.firstOrNull { it.playbackState?.state == PlaybackState.STATE_PLAYING } ?: return null
            val st = c.playbackState ?: return null
            val dur = c.metadata?.getLong(MediaMetadata.METADATA_KEY_DURATION) ?: 0L
            if (dur <= 0) return null
            val pos = st.position + ((SystemClock.elapsedRealtime() - st.lastPositionUpdateTime) * st.playbackSpeed).toLong()
            pos.coerceAtLeast(0) to dur
        } catch (_: SecurityException) { null } catch (_: Exception) { null }
    }
}

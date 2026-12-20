package com.kusbakisi.app

import android.app.NotificationChannel
import android.app.PendingIntent
import com.kusbakisi.core.LaunchCheck
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioManager
import android.net.Uri
import android.provider.Settings
import android.view.KeyEvent
import com.kusbakisi.core.Command
import com.kusbakisi.core.Apps
import com.kusbakisi.core.FeedPort
import com.kusbakisi.core.ScreenPort
import com.kusbakisi.core.Frame
import com.kusbakisi.core.Item
import com.kusbakisi.core.Platform
import com.kusbakisi.core.Router
import com.kusbakisi.core.StepResult
import com.kusbakisi.core.Text
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

class PhonePlatform(private val ctx: Context, private val router: Router) : Platform, ScreenPort, FeedPort, LaunchCheck {
    override fun activePackage() = foreground()

    override fun offerOpen(app: String): Boolean {
        val pkg = Apps.packages[app] ?: return false
        val intent = ctx.packageManager.getLaunchIntentForPackage(pkg) ?: return false
        if (intent.component?.packageName != pkg || this.app.locked) return false
        val nm = ctx.getSystemService(NotificationManager::class.java)
        if (!nm.areNotificationsEnabled()) return false
        val open = PendingIntent.getActivity(ctx, 8, intent, PendingIntent.FLAG_CANCEL_CURRENT or
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_ONE_SHOT)
        nm.createNotificationChannel(NotificationChannel("launch", "Uygulama açma", NotificationManager.IMPORTANCE_DEFAULT))
        val n = android.app.Notification.Builder(ctx, "launch").setContentTitle("Uygulamayı aç • $app")
            .setContentText("Plan durdu. Dokunursan yalnızca uygulama açılacak.").setContentIntent(open)
            .setSmallIcon(android.R.drawable.ic_menu_view).setAutoCancel(true).setTimeoutAfter(30_000).build()
        return runCatching { nm.notify(OPEN_ID, n); true }.getOrDefault(false)
    }

    companion object { const val OPEN_ID = 7362 }

    private val app get() = ctx.applicationContext as KusApp
    override fun foreground() = if (app.locked) null else KusService.instance?.rootInActiveWindow?.packageName?.toString()
    override fun canListen() = app.wake != null
    override fun manual(app: String) { this.app.manualPackage = app }
    override fun intervalSeconds() = app.prefs.getInt("interval", 12)
    override fun progress() = KusService.instance?.progress()
    override suspend fun advance() = KusService.instance?.swipe("up") == true
    override fun pageForward(expected: Frame) = KusService.instance?.tree?.forward(expected) == true
    override fun snapshot() = KusService.instance?.tree?.snapshot()
    override fun perform(expected: Frame, item: Item, text: String?) =
        KusService.instance?.tree?.perform(expected, item, text) == true
    override suspend fun swipeIn(frame: Frame, next: Boolean): Boolean {
        val s = KusService.instance ?: return false
        return frame == s.tree.snapshot() && s.swipe(if (next) "up" else "down")
    }
    override fun showLocal(text: String) { KusService.instance?.showLocal(text) }

    private val audio get() = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val noService = StepResult(false, "Erişilebilirlik servisi kapalı: Ayarlar > Erişilebilirlik > Kuş Bakışı'nı aç")

    override suspend fun run(cmd: Command): StepResult = withContext(Dispatchers.Main) {
        try { dispatch(cmd) } catch (e: kotlinx.coroutines.CancellationException) { throw e } catch (e: Exception) { StepResult(false, "Hata: ${e.javaClass.simpleName}") }
    }

    private suspend fun dispatch(cmd: Command): StepResult {
        val a = cmd.arg
        return when (cmd.verb) {
            "open_app" -> openApp(a)
            "open_url" -> view(a)
            "chrome_search" -> StepResult(start(Intent(Intent.ACTION_VIEW, Uri.parse(router.searchUrl(a))).setPackage(Apps.CHROME)))
            "directions" -> view("https://www.google.com/maps/dir/?api=1&destination=" + Uri.encode(a))
            "search" -> view(router.searchUrl(a))
            "shorts" -> StepResult(start(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/shorts/")).setPackage(Apps.YOUTUBE)))
            "yt_search" -> {
                val url = router.youtubeSearchUrl(a)
                try { StepResult(start(Intent(Intent.ACTION_VIEW, Uri.parse(url)).setPackage(Apps.YOUTUBE))) }
                catch (_: android.content.ActivityNotFoundException) { view(url) }
            }
            "media" -> media(a)
            "volume" -> volume(a)
            "dnd" -> {
                val nm = ctx.getSystemService(NotificationManager::class.java)
                if (!nm.isNotificationPolicyAccessGranted) StepResult(false, "Rahatsız Etme erişimi gerekli.")
                else {
                    nm.setInterruptionFilter(if (a == "on") NotificationManager.INTERRUPTION_FILTER_PRIORITY else NotificationManager.INTERRUPTION_FILTER_ALL)
                    StepResult(true)
                }
            }
            "scroll" -> KusService.instance?.let {
                val finger = when (a) { "down" -> "up"; "up" -> "down"; else -> a }
                if (it.swipe(finger)) StepResult(true) else StepResult(false, "Kaydırılamadı")
            } ?: noService
            "swipe" -> swipe(a)
            "nav" -> {
                val ok = KusService.instance?.global(a) == true
                if (!ok && a == "home") {
                    try {
                        ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_MAIN)
                            .addCategory(android.content.Intent.CATEGORY_HOME).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK))
                        StepResult(true, "")
                    } catch (e: Exception) { StepResult(false, "Yapılamadı") }
                } else if (KusService.instance == null && a != "home") noService else StepResult(ok, if (ok) "" else "Yapılamadı")
            }
            "notify" -> { notify(a); StepResult(true) }
            else -> StepResult(false, "Desteklenmeyen komut: ${cmd.verb}")
        }
    }

    private fun start(i: Intent): Boolean {
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        (KusService.instance ?: ctx).startActivity(i)
        return true
    }

    private fun view(url: String): StepResult = try { start(Intent(Intent.ACTION_VIEW, Uri.parse(url))); StepResult(true) }
    catch (e: Exception) { StepResult(false, "Adres açılamadı") }

    private fun openApp(name: String): StepResult {
        val want = Text.fold(name)
        if (want in setOf("ayarlar", "ayar")) return StepResult(start(Intent(Settings.ACTION_SETTINGS)))
        if (want == "kamera") return StepResult(start(Intent(android.provider.MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)))
        val pm = ctx.packageManager
        val main = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        val apps = pm.queryIntentActivities(main, 0).map { it to Text.fold(it.loadLabel(pm).toString()) }
        val expected = Apps.packages[want]
        if (expected != null) {
            val launch = pm.getLaunchIntentForPackage(expected)
            if (launch?.component?.packageName == expected) {
                try { return StepResult(start(launch)) }
                catch (_: SecurityException) {
                    val offered = offerOpen(want)
                    return StepResult(false, if (offered) "Açılış engellendi. Bildirimden açabilirsin." else "Açılış engellendi.")
                }
            }
            return StepResult(false, "Uygulama yüklü değil veya başlatılamıyor.")
        }
        val hit = apps.singleOrNull { (_, label) -> label == want }
        if (hit != null) {
            val ai = hit.first.activityInfo
            if (Apps.blocked(ai.packageName)) return StepResult(false, "Uygulama engellendi.")
            start(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setClassName(ai.packageName, ai.name))
            return StepResult(true)
        }
        Router.SITES[Text.normalize(name)]?.let { return view(it) }
        return StepResult(false, "'$name' adlı uygulama bulunamadı")
    }

    private fun media(a: String): StepResult {
        when (a) {
            "mute" -> audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_MUTE, AudioManager.FLAG_SHOW_UI)
            "unmute" -> audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_UNMUTE, AudioManager.FLAG_SHOW_UI)
            else -> {
                val key = when (a) {
                    "next" -> KeyEvent.KEYCODE_MEDIA_NEXT
                    "prev" -> KeyEvent.KEYCODE_MEDIA_PREVIOUS
                    "play" -> KeyEvent.KEYCODE_MEDIA_PLAY
                    "pause" -> KeyEvent.KEYCODE_MEDIA_PAUSE
                    else -> KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
                }
                audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, key))
                audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, key))
            }
        }
        return StepResult(true)
    }

    private fun volume(a: String): StepResult {
        val (kind, n) = a.split(" ").let { it[0] to it[1].toInt() }
        val max = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        if (kind == "set") {
            audio.setStreamVolume(AudioManager.STREAM_MUSIC, (n * max / 100.0).toInt().coerceIn(0, max), AudioManager.FLAG_SHOW_UI)
        } else repeat(n) {
            audio.adjustStreamVolume(AudioManager.STREAM_MUSIC,
                if (kind == "up") AudioManager.ADJUST_RAISE else AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI)
        }
        return StepResult(true)
    }

    private suspend fun swipe(a: String): StepResult {
        val s = KusService.instance ?: return noService
        val (dir, n, sec) = a.split(" ").let { Triple(it[0], it[1].toInt(), it[2].toLong()) }
        repeat(n) { i ->
            if (!s.swipe(if (dir == "next") "up" else "down")) return StepResult(false, "Kaydırma yapılamadı")
            if (i < n - 1 || n == 1) delay(if (n == 1) 0 else sec * 1000)
        }
        return StepResult(true)
    }

    private fun notify(text: String) {
        val nm = ctx.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        nm.createNotificationChannel(NotificationChannel("kus", "Kuş Bakışı", NotificationManager.IMPORTANCE_HIGH))
        val n = android.app.Notification.Builder(ctx, "kus").setContentTitle("Kuş Bakışı").setContentText(text)
            .setSmallIcon(android.R.drawable.ic_popup_reminder).setAutoCancel(true).build()
        nm.notify((System.currentTimeMillis() % 100000).toInt(), n)
    }
}

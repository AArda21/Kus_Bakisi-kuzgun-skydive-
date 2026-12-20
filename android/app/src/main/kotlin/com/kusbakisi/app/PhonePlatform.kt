package com.kusbakisi.app

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioManager
import android.net.Uri
import android.provider.Settings
import android.view.KeyEvent
import com.kusbakisi.core.Command
import com.kusbakisi.core.Platform
import com.kusbakisi.core.Router
import com.kusbakisi.core.StepResult
import com.kusbakisi.core.Text
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext

class PhonePlatform(private val ctx: Context, private val router: Router) : Platform {
    private val audio get() = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val noService = StepResult(false, "Erişilebilirlik servisi kapalı: Ayarlar > Erişilebilirlik > Kuş Bakışı'nı aç")

    override suspend fun screenTexts(): List<String> = withContext(Dispatchers.Main) { KusService.instance?.screenTexts() ?: emptyList() }
    override suspend fun screen(): List<com.kusbakisi.core.UiItem> = withContext(Dispatchers.Main) { KusService.instance?.screenItems() ?: emptyList() }
    override suspend fun awaitSettled(maxMs: Long): Boolean = KusService.instance?.awaitSettled(maxMs) ?: false
    override suspend fun playback(): Pair<Long, Long>? = withContext(Dispatchers.Default) { MediaWatch.playback(ctx, KusService.instance?.currentApp()) }
    override suspend fun currentApp(): String = withContext(Dispatchers.Main) { KusService.instance?.currentApp().orEmpty() }

    override suspend fun run(cmd: Command): StepResult = withContext(Dispatchers.Main) {
        try { dispatch(cmd) } catch (e: Exception) { StepResult(false, "Hata: ${e.javaClass.simpleName}") }
    }

    private suspend fun dispatch(cmd: Command): StepResult {
        val a = cmd.arg
        return when (cmd.verb) {
            "open_app" -> openApp(a)
            "open_url" -> view(a)
            "search" -> view(router.searchUrl(a))
            "yt_search" -> view(router.youtubeSearchUrl(a))
            "media" -> media(a)
            "volume" -> volume(a)
            "scroll" -> KusService.instance?.let { StepResult(it.swipe(when (a) { "down" -> "up"; "up" -> "down"; else -> a }), "Kaydırılamadı") } ?: noService
            "click_nth" -> KusService.instance?.let { StepResult(it.clickIndex(a.toInt()), "Ekrandaki $a. öğeye tıklanamadı") } ?: noService
            "click_item" -> KusService.instance?.let {
                val n = a.substringBefore("|").toIntOrNull() ?: 0; val label = a.substringAfter("|")
                StepResult(it.clickItem(n, label), "'$label' ekranda bulunamadı")
            } ?: noService
            "torch" -> torch(a == "on")
            "alarm" -> alarm(a)
            "swipe" -> swipe(a)
            "nav" -> {
                val ok = KusService.instance?.global(a) == true
                if (!ok && a == "home") {
                    try {
                        ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_MAIN)
                            .addCategory(android.content.Intent.CATEGORY_HOME).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK))
                        StepResult(true, "")
                    } catch (e: Exception) { StepResult(false, "Yapılamadı") }
                } else if (KusService.instance == null && a != "home") noService else StepResult(ok, "Yapılamadı")
            }
            "click_text" -> KusService.instance?.let { StepResult(it.clickText(a), "'$a' yazılı öğe ekranda bulunamadı") } ?: noService
            "type" -> KusService.instance?.let { s -> s.typeText(a)?.let { StepResult(false, it) } ?: StepResult(true) } ?: noService
            "notify" -> { notify(a); StepResult(true) }
            "share_text" -> try {
                val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, a).putExtra(Intent.EXTRA_SUBJECT, "Proje notları")
                runCatching { (ctx.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager).setPrimaryClip(android.content.ClipData.newPlainText("Kuş Bakışı", a)) }
                ctx.startActivity(Intent.createChooser(send, "Paylaş").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); StepResult(true)
            } catch (e: Exception) { StepResult(false, "Paylaşma ekranı açılamadı") }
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

    private var apps: List<Pair<android.content.pm.ResolveInfo, String>>? = null
    private var appsAt = 0L
    private fun appList(): List<Pair<android.content.pm.ResolveInfo, String>> {
        val now = System.currentTimeMillis()
        apps?.takeIf { now - appsAt < 60_000 }?.let { return it }
        val pm = ctx.packageManager
        val main = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        return pm.queryIntentActivities(main, 0).map { it to Text.fold(it.loadLabel(pm).toString()) }.also { apps = it; appsAt = now }
    }

    /** "instagrama", "youtubeu", "whatsappı" gibi ekli adlar için ek düşürülmüş adaylar. */
    private fun variants(want: String): List<String> {
        val out = mutableListOf(want)
        for (suf in listOf("nin", "nın", "nun", "nün", "yi", "yı", "yu", "yü", "ya", "ye", "na", "ne", "da", "de", "a", "e", "i", "ı", "u", "ü"))
            if (want.length > suf.length + 2 && want.endsWith(Text.fold(suf))) out += want.dropLast(suf.length)
        return out.distinct()
    }

    private fun openApp(name: String): StepResult {
        val want0 = Text.fold(name)
        if (want0 in setOf("ayarlar", "ayar")) return StepResult(start(Intent(Settings.ACTION_SETTINGS)))
        if (want0 == "kamera") return StepResult(start(Intent(android.provider.MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)))
        val list = appList()
        for (want in variants(want0)) {
            val hit = list.firstOrNull { it.second == want } ?: list.firstOrNull { it.second.startsWith(want) }
                ?: list.firstOrNull { it.second.replace(" ", "") == want.replace(" ", "") } ?: list.firstOrNull { it.second.contains(want) }
            if (hit != null) {
                val ai = hit.first.activityInfo
                start(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setClassName(ai.packageName, ai.name))
                return StepResult(true)
            }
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

    private fun torch(on: Boolean): StepResult = try {
        val cm = ctx.getSystemService(Context.CAMERA_SERVICE) as android.hardware.camera2.CameraManager
        val id = cm.cameraIdList.firstOrNull {
            cm.getCameraCharacteristics(it).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
        } ?: return StepResult(false, "Bu telefonda fener bulunamadı")
        cm.setTorchMode(id, on); StepResult(true)
    } catch (e: Exception) { StepResult(false, "Fener açılamadı") }

    private fun alarm(hm: String): StepResult = try {
        val (h, m) = hm.split(":").map { it.toInt() }
        start(Intent(android.provider.AlarmClock.ACTION_SET_ALARM)
            .putExtra(android.provider.AlarmClock.EXTRA_HOUR, h).putExtra(android.provider.AlarmClock.EXTRA_MINUTES, m)
            .putExtra(android.provider.AlarmClock.EXTRA_MESSAGE, "Kuş Bakışı").putExtra(android.provider.AlarmClock.EXTRA_SKIP_UI, true))
        StepResult(true, "Alarm $hm için kuruldu.")
    } catch (e: Exception) { StepResult(false, "Alarm kurulamadı") }

    private fun notify(text: String) {
        val nm = ctx.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        nm.createNotificationChannel(NotificationChannel("kus", "Kuş Bakışı", NotificationManager.IMPORTANCE_HIGH))
        val n = android.app.Notification.Builder(ctx, "kus").setContentTitle("Kuş Bakışı").setContentText(text)
            .setSmallIcon(android.R.drawable.ic_popup_reminder).setAutoCancel(true).build()
        nm.notify((System.currentTimeMillis() % 100000).toInt(), n)
    }
}

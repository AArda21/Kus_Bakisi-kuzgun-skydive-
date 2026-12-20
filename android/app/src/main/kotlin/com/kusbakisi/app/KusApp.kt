package com.kusbakisi.app

import android.app.AlertDialog
import android.app.Application
import android.app.KeyguardManager
import android.content.Intent
import android.speech.tts.TextToSpeech
import android.view.ContextThemeWrapper
import android.view.WindowManager
import com.kusbakisi.core.*
import kotlinx.coroutines.*

/** Etkinlik ve dinleme servisi aynı sırayı, aynı durdurmayı ve aynı tek kullanımlık onayı paylaşır. */
class KusApp : Application() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val router = Router()
    private var job: Job? = null
    private var pending: CompletableDeferred<Boolean>? = null
    private var engine: TextToSpeech? = null
    private var localVoice = false
    val prefs by lazy { getSharedPreferences("kus", MODE_PRIVATE) }
    val patterns by lazy { LocalPreferences(DeviceStore(this)) }
    val history = SafeHistory()
    private var approvalNumber = 0L
    val approvalId: Long? get() = if (confirming) approvalNumber else null
    val confirming get() = pending != null
    val locked get() = getSystemService(KeyguardManager::class.java).isDeviceLocked
    val speaking get() = engine?.isSpeaking == true
    var manualPackage: String? = null
    var activity: MainActivity? = null
    var wake: WakeService? = null
    var result = "Komutunu söyle veya yaz."
        private set
    private val planner by lazy {
        CachedPlanner(ChainPlanner(listOf(
            GeminiPlanner({ prefs.getString("gemini_key", "").orEmpty() }),
            LlmPlanner({ prefs.getString("groq_key", "").orEmpty() })
        )))
    }
    private val controller by lazy {
        Controller(router, PhonePlatform(this, router), PrefsNotes(this), scope, ::approve, ::say,
            planner = planner, preferences = patterns, queue = deviceTimers(this), completed = ::completed)
    }

    fun initSpeech() {
        if (engine != null) return
        engine = TextToSpeech(this) { status ->
            val tts = engine
            if (status == TextToSpeech.SUCCESS && tts != null) {
                tts.setOnUtteranceProgressListener(object : android.speech.tts.UtteranceProgressListener() {
                    override fun onStart(id: String?) {}
                    override fun onDone(id: String?) = finished()
                    @Deprecated("Android 5.0 öncesi geri çağrı")
                    override fun onError(id: String?) = finished()
                    private fun finished() {
                        scope.launch { if (!speaking) wake?.restartInput() }
                    }
                })
                val v = tts.voices?.firstOrNull { it.locale.language == "tr" && !it.isNetworkConnectionRequired }
                localVoice = v != null && tts.setVoice(v) == TextToSpeech.SUCCESS
            }
        }
    }

    fun silence() { engine?.stop() }

    fun speakLocal(text: String) {
        if (!prefs.getBoolean("voice", true) || !localVoice || engine?.voice?.isNetworkConnectionRequired != false ||
            Safety.secretReason(text).isNotEmpty() || locked) return
        wake?.restartInput()
        engine?.speak(text.take(600), TextToSpeech.QUEUE_FLUSH, null, "kus")
    }

    fun say(text: String) {
        result = if (Safety.secretReason(text).isEmpty()) text.take(600) else "Hassas içerik gizlendi."
        activity?.refresh()
        speakLocal(result)
    }

    private fun completed(raw: String, plan: List<Command>) {
        history.remember(raw, plan)
        val last = plan.lastOrNull() ?: return
        val label = when (last.verb) {
            "open_app" -> "Uygulama açma isteği iletildi."
            "search", "yt_search", "chrome_search", "open_url", "directions" -> "Adres açma isteği iletildi."
            "swipe", "scroll" -> "Kaydırdım."
            "nav" -> "Gezinme komutu iletildi."
            "media", "volume" -> "Ses komutu iletildi."
            "type" -> "Yazı alanını güncelledim."
            "pick", "click_text", "settings", "choose", "zone", "find_click" -> "Düğmeye bastım."
            "send_message", "ask_app" -> "Gönder düğmesine bastım."
            "app_action" -> if (last.arg.endsWith(" read")) null else "Uygulama komutu iletildi."
            else -> null
        }
        if (label != null) say(label) else activity?.refresh()
    }

    fun submit(text: String) {
        val raw = text.trim()
        if (router.isStop(raw)) { stop(); return }
        if (locked) return
        if (confirming) {
            when (Text.fold(raw)) {
                "evet" -> pending?.complete(true)
                "hayir" -> pending?.complete(false)
            }
            return
        }
        if (router.isNoise(raw)) return
        val manual = manualPackage
        if (manual != null && Text.fold(raw) == "kaydir") {
            if (manual != KusService.instance?.rootInActiveWindow?.packageName?.toString()) {
                manualPackage = null
                say("Uygulama değişti. Kaydırma durdu.")
                return
            }
        } else manualPackage = null
        job?.cancel()
        getSystemService(android.app.NotificationManager::class.java).cancel(PhonePlatform.OPEN_ID)
        engine?.stop()
        KusService.instance?.clearReading()
        job = scope.launch {
            try { controller.handle(raw) }
            catch (e: CancellationException) { throw e }
            catch (_: Exception) { say("İşlem kesildi. Ekranı ve izinleri denetle.") }
        }
    }

    fun setting(reason: String, change: () -> Unit) {
        if (confirming || locked) return
        job?.cancel()
        job = scope.launch {
            if (approve(reason)) {
                try { change(); planner.clear(); activity?.refresh() }
                catch (_: Exception) { say("Bu cihazda izin veya işlem kullanılamıyor.") }
            }
        }
    }

    private suspend fun approve(reason: String): Boolean {
        if (confirming || locked) return false
        val host = activity?.takeUnless { it.isDestroyed || it.isFinishing }
        val context = host ?: KusService.instance?.let {
            ContextThemeWrapper(it, android.R.style.Theme_Material_Light_Dialog_Alert)
        } ?: return false
        val answer = CompletableDeferred<Boolean>()
        approvalNumber++
        pending = answer
        val dialog = AlertDialog.Builder(context)
            .setTitle("Onay gerekli")
            .setMessage("$reason\n\n15 saniye içinde yanıt vermezsen işlem iptal edilir.")
            .setPositiveButton("Evet") { _, _ -> answer.complete(true) }
            .setNegativeButton("Hayır") { _, _ -> answer.complete(false) }
            .setNeutralButton("Dur") { _, _ -> stop() }
            .setOnCancelListener { answer.complete(false) }.create()
        dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        if (host == null) {
            dialog.window?.setType(WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY)
            dialog.window?.addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE)
        }
        return try {
            dialog.show()
            wake?.restartInput()
            speakLocal("Onay gerekli. Evet veya hayır?")
            withTimeoutOrNull(15_000) { answer.await() } == true && !locked
        } catch (_: WindowManager.BadTokenException) {
            false
        } finally {
            pending = null
            wake?.restartInput()
            dialog.dismiss()
        }
    }

    fun stop() {
        manualPackage = null
        pending?.complete(false)
        job?.cancel()
        controller.stop()
        getSystemService(android.app.NotificationManager::class.java).cancel(PhonePlatform.OPEN_ID)
        activity?.stopInput()
        engine?.stop()
        KusService.instance?.clearReading()
        wake?.finishListening()
        stopService(Intent(this, WakeService::class.java))
        result = "Durdum. Bekleyen işlemler iptal edildi."
        activity?.refresh()
    }
}

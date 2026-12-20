package com.kusbakisi.app

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import com.kusbakisi.core.ChainPlanner
import com.kusbakisi.core.Controller
import com.kusbakisi.core.EchoGuard
import com.kusbakisi.core.GeminiPlanner
import com.kusbakisi.core.GroqChat
import com.kusbakisi.core.ClaudeChat
import com.kusbakisi.core.ClaudePlanner
import com.kusbakisi.core.ChainChat
import com.kusbakisi.core.LlmPlanner
import com.kusbakisi.core.Router
import com.kusbakisi.core.Speech
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import java.util.Locale

/** Uygulamanın tek beyni: ekran (Activity) da arka plan dinleme servisi de bunu kullanır. */
object Brain {
    lateinit var app: Context; private set
    val router = Router()
    lateinit var controller: Controller; private set
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val ui = Handler(Looper.getMainLooper())
    private var tts: TextToSpeech? = null
    @Volatile var speaking = false; private set
    private val echo = EchoGuard()
    val log = mutableListOf<Pair<Boolean, String>>()
    var onMessage: ((Boolean, String) -> Unit)? = null
    var onLive: ((String?) -> Unit)? = null
    /** Ekran açıksa onay penceresi gösterir (null: kullanıcı kapattı). */
    var dialogAsker: (suspend (String) -> Boolean?)? = null
    private var pendingConfirm: CompletableDeferred<Boolean>? = null
    private var current: Job? = null
    val prefs get() = app.getSharedPreferences("kus", Context.MODE_PRIVATE)
    fun key(k: String) = prefs.getString(k, "") ?: ""
    val busy get() = current?.isActive == true

    fun init(ctx: Context) {
        if (::app.isInitialized) return
        app = ctx.applicationContext
        tts = TextToSpeech(app) { st ->
            if (st == TextToSpeech.SUCCESS) {
                tts?.language = Locale("tr", "TR")
                tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(id: String?) { speaking = true }
                    override fun onDone(id: String?) { ui.postDelayed({ if (tts?.isSpeaking != true) speaking = false }, 350) }
                    @Deprecated("") override fun onError(id: String?) { speaking = false }
                })
            }
        }
        Offline.init(ctx); Offline.onStop = { hardStop() }
        val claude = ClaudeChat({ key("claude_key") })
        val chat = ChainChat(listOf(claude, GroqChat({ key("groq_key") })))
        controller = Controller(router, PhonePlatform(app, router), PrefsNotes(app), scope, ::ask, ::say,
            speak = ::speak, usage = PrefsUsage(app), workflows = PrefsWorkflows(app),
            planner = ChainPlanner(listOf(ClaudePlanner(claude), GeminiPlanner({ key("gemini_key") }), LlmPlanner({ key("groq_key") }))),
            agentModel = chat, researcher = com.kusbakisi.core.Researcher(com.kusbakisi.core.UrlHttp(), chat), facts = PrefsFacts(app),
            projects = PrefsProjects(app), profile = PrefsProfile(app), github = com.kusbakisi.core.GitHubSync(com.kusbakisi.core.UrlHttp(), { key("github_token") }, { key("github_repo") }))
    }

    private fun post(mine: Boolean, text: String) = ui.post {
        log += mine to text; while (log.size > 150) log.removeAt(0)
        onMessage?.invoke(mine, text)
    }
    fun live(s: String?) = ui.post { onLive?.invoke(s) }
    fun note(s: String) = post(false, s)

    fun say(msg: String) { post(false, msg); if (!msg.startsWith("→") && !msg.startsWith("(")) speak(msg) }

    fun speak(msg: String) = ui.post {
        echo.spoke(msg, System.currentTimeMillis())
        val t = tts ?: return@post
        speaking = true
        val r = t.speak(msg.take(220), TextToSpeech.QUEUE_FLUSH, null, "kus${System.nanoTime()}")
        if (r != TextToSpeech.SUCCESS) speaking = false
        // Güvence: seslendirme takılırsa mikrofon sonsuza kadar sağır kalmasın.
        ui.removeCallbacks(unstick); ui.postDelayed(unstick, 1500L + msg.take(220).length * 80L)
    }
    private val unstick = Runnable { if (tts?.isSpeaking != true) speaking = false }

    fun stopSpeaking() { tts?.stop(); speaking = false }

    /** Mikrofondan gelen yazı: önce süz, yankıysa at, onay bekleniyorsa evet/hayır say. */
    fun heard(raw: String?) = ui.post {
        val t = Speech.clean(raw) ?: return@post
        // Önce: onay cevabı ve "dur" (bunlar az önce söylediğimiz soruya benzese de yankı sayılmaz).
        pendingConfirm?.takeIf { it.isActive }?.let { d -> Speech.yesNo(t)?.let { post(true, t); d.complete(it); return@post } }
        if (!router.isStop(t) && echo.isEcho(t, System.currentTimeMillis())) return@post
        beep()
        if (voiceCommand(t)) { post(true, t); return@post }
        send(t)
    }

    private val tone by lazy { try { android.media.ToneGenerator(android.media.AudioManager.STREAM_NOTIFICATION, 35) } catch (_: Exception) { null } }
    private fun beep() { try { tone?.startTone(android.media.ToneGenerator.TONE_PROP_ACK, 90) } catch (_: Exception) {} }

    /** Her şeyi durdur (yüzen düğmeye uzun basma, bildirim, DUR). */
    fun stopAll() = ui.post { send("dur") }

    /** Çevrimdışı "dur" algılandı: sessizce her şeyi durdur (konuşma yok: kendi sesimizden tekrar tetiklenmesin). */
    fun hardStop() = ui.post { controller.stop(); current?.cancel(); stopSpeaking(); note("(\"dur\" duydum, durdum.)"); bubble("idle") }

    /** Ses ayarı komutları (sesimi öğren / sadece beni dinle / herkesi dinle / sesimi unut). */
    private fun voiceCommand(t: String): Boolean {
        val n = com.kusbakisi.core.Text.normalize(t)
        when {
            n in setOf("sesimi öğren", "sesimi kaydet", "sesimi tanı", "sesimi tanımayı öğren") -> {
                if (!Offline.ready) { say(Offline.status); return true }
                Offline.startEnroll(); say("Tamam. Normal sesinle, her biri birkaç saniye süren üç ayrı cümle söyle. Bunları komut olarak yapmam."); return true
            }
            n in setOf("sadece benim sesimi dinle", "yalnızca benim sesimi dinle", "sadece beni dinle", "yalnızca beni dinle") -> {
                if (Offline.enrolled == null) say("Önce \"sesimi öğren\" de.") else { Offline.speakerLock = true; say("Tamam, yalnızca senin sesini dinlerim. Seni tanımazsa \"sesimi gevşet\" de.") }
                return true
            }
            n in setOf("herkesi dinle", "herkesin sesini dinle", "sesi kilidini kapat") -> { Offline.speakerLock = false; say("Tamam, herkesi dinlerim."); return true }
            n in setOf("sesimi gevşet", "beni tanımıyor") -> { Offline.setStrictness(com.kusbakisi.core.Voiceprint.LOOSE); say("Ses doğrulamayı gevşettim."); return true }
            n in setOf("sesimi sıkılaştır", "başkalarını da dinliyor") -> { Offline.setStrictness(com.kusbakisi.core.Voiceprint.TIGHT); say("Ses doğrulamayı sıkılaştırdım."); return true }
            n in setOf("sesimi unut", "ses kaydımı sil") -> { Offline.clearVoice(); say("Ses kaydın silindi."); return true }
        }
        return false
    }

    /** Kuş düğmesi / erişilebilirlik kısayolu: tek seferlik dinle. */
    fun pushToTalk(ctx: Context) {
        stopSpeaking()
        if (key("groq_key").isNotBlank()) ListenService.once(ctx)
        else ctx.startActivity(android.content.Intent(ctx, MainActivity::class.java).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK).putExtra("listen", true))
    }

    fun bubble(state: String) { KusService.instance?.bubbleState(state) }

    fun send(text: String) {
        val t = text.trim(); if (t.isEmpty()) return
        post(true, t)
        if (router.isStop(t)) { controller.stop(); current?.cancel(); stopSpeaking(); say("Durdum."); return }
        if (busy && controller.agentRunning) { controller.correct(t); note("(Not aldım, işe ekliyorum.)"); return }
        current?.cancel()
        val thinking = Runnable { onLive?.invoke("Düşünüyorum…") }
        ui.postDelayed(thinking, 400)
        current = scope.launch {
            bubble("work")
            try { controller.handle(t) } finally { ui.removeCallbacks(thinking); live(null); bubble("idle") }
        }
    }

    /** Onay: sesli (evet/hayır) ya da ekrandaki pencere; 15 sn cevap yoksa HAYIR. */
    private suspend fun ask(reason: String): Boolean = withContext(Dispatchers.Main) {
        val d = CompletableDeferred<Boolean>()
        pendingConfirm = d
        speak("Onay gerekli: $reason. Evet mi, hayır mı?")
        post(false, "Onay gerekli: $reason — “evet” ya da “hayır” de.")
        val dlg = dialogAsker?.let { a -> launch { a(reason)?.let { if (d.isActive) d.complete(it) } } }
        val r = withTimeoutOrNull(15_000) { d.await() } ?: false
        pendingConfirm = null; dlg?.cancel()
        r
    }
}

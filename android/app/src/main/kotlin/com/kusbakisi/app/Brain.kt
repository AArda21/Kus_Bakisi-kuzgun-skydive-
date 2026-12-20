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
        controller = Controller(router, PhonePlatform(app, router), PrefsNotes(app), scope, ::ask, ::say,
            speak = ::speak, usage = PrefsUsage(app), workflows = PrefsWorkflows(app),
            planner = ChainPlanner(listOf(GeminiPlanner({ key("gemini_key") }), LlmPlanner({ key("groq_key") }))),
            agentModel = GroqChat({ key("groq_key") }))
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
        speaking = true
        tts?.speak(msg.take(220), TextToSpeech.QUEUE_FLUSH, null, "kus${System.nanoTime()}")
    }

    fun stopSpeaking() { tts?.stop(); speaking = false }

    /** Mikrofondan gelen yazı: önce süz, yankıysa at, onay bekleniyorsa evet/hayır say. */
    fun heard(raw: String?) = ui.post {
        val t = Speech.clean(raw) ?: return@post
        if (!router.isStop(t) && echo.isEcho(t, System.currentTimeMillis())) return@post
        pendingConfirm?.takeIf { it.isActive }?.let { d -> Speech.yesNo(t)?.let { post(true, t); d.complete(it); return@post } }
        send(t)
    }

    fun send(text: String) {
        val t = text.trim(); if (t.isEmpty()) return
        post(true, t)
        if (router.isStop(t)) { controller.stop(); current?.cancel(); stopSpeaking(); say("Durdum."); return }
        current?.cancel()
        val thinking = Runnable { onLive?.invoke("Düşünüyorum…") }
        ui.postDelayed(thinking, 400)
        current = scope.launch {
            try { controller.handle(t) } finally { ui.removeCallbacks(thinking); live(null) }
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

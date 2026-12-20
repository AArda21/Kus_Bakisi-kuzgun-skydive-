package com.kusbakisi.app

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Switch
import android.widget.TextView
import com.kusbakisi.core.ChainPlanner
import com.kusbakisi.core.Controller
import com.kusbakisi.core.GeminiPlanner
import com.kusbakisi.core.GroqChat
import com.kusbakisi.core.LlmPlanner
import com.kusbakisi.core.NoteStore
import com.kusbakisi.core.Router
import com.kusbakisi.core.Safety
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONArray
import java.util.Locale

class PrefsNotes(ctx: Context) : NoteStore {
    private val sp = ctx.getSharedPreferences("kus", Context.MODE_PRIVATE)
    override fun all(): List<String> {
        val arr = JSONArray(sp.getString("notes", "[]"))
        return List(arr.length()) { arr.getString(it) }
    }
    override fun add(text: String): Boolean {
        val t = text.trim()
        val cur = all()
        if (t.isEmpty() || t.length > 300 || Safety.secretReason(t).isNotEmpty() || cur.size >= 200) return false
        sp.edit().putString("notes", JSONArray(cur + t).toString()).apply()
        return true
    }
}

class PrefsUsage(ctx: Context) : com.kusbakisi.core.UsageStore {
    private val sp = ctx.getSharedPreferences("kus_usage", Context.MODE_PRIVATE)
    override var enabled: Boolean
        get() = sp.getBoolean("on", false)
        set(v) { sp.edit().putBoolean("on", v).apply() }
    override fun all(): List<com.kusbakisi.core.UsageEntry> {
        val arr = JSONArray(sp.getString("items", "[]"))
        return List(arr.length()) { val o = arr.getJSONArray(it); com.kusbakisi.core.UsageEntry(o.getString(0), o.getInt(1), o.getInt(2)) }
    }
    override fun record(e: com.kusbakisi.core.UsageEntry) {
        if (!enabled) return
        val cur = (all() + e).takeLast(com.kusbakisi.core.MemoryUsage.MAX)
        sp.edit().putString("items", JSONArray(cur.map { JSONArray(listOf(it.app, it.hour, it.dow)) }).toString()).apply()
    }
    override fun clear() { sp.edit().remove("items").apply() }
}

class PrefsWorkflows(ctx: Context) : com.kusbakisi.core.WorkflowStore {
    private val sp = ctx.getSharedPreferences("kus_modes", Context.MODE_PRIVATE)
    override fun names() = sp.all.keys.sorted()
    override fun get(name: String) = sp.getString(name, null)
    override fun put(name: String, text: String) { sp.edit().putString(name, text).apply() }
    override fun remove(name: String): Boolean { val had = sp.contains(name); sp.edit().remove(name).apply(); return had }
}


/** Renkler: koyu, sade; tek vurgu rengi. */
private object C {
    val BG = Color.rgb(13, 15, 20)
    val CARD = Color.rgb(24, 27, 34)
    val LINE = Color.rgb(40, 44, 54)
    val TEXT = Color.rgb(236, 238, 243)
    val DIM = Color.rgb(140, 146, 160)
    val ACCENT = Color.rgb(96, 165, 250)
    val ACCENT_DARK = Color.rgb(37, 99, 235)
    val OK = Color.rgb(52, 211, 153)
    val WARN = Color.rgb(251, 146, 60)
    val STOP = Color.rgb(239, 68, 68)
    val USER = Color.rgb(37, 99, 235)
}

class MainActivity : Activity() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val ui = Handler(Looper.getMainLooper())
    private lateinit var chat: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var statusDot: View
    private lateinit var statusText: TextView
    private lateinit var live: TextView
    private lateinit var input: EditText
    private lateinit var mic: TextView
    private lateinit var handsSwitch: Switch
    private lateinit var controller: Controller
    private val router = Router()
    private var current: Job? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var listening = false
    private var handsFree = false
    private val prefs by lazy { getSharedPreferences("kus", MODE_PRIVATE) }

    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
    private fun round(color: Int, r: Int, stroke: Int? = null) = GradientDrawable().apply {
        setColor(color); cornerRadius = dp(r).toFloat(); stroke?.let { setStroke(dp(1), it) }
    }

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        window.statusBarColor = C.BG; window.navigationBarColor = C.BG
        tts = TextToSpeech(this) { st ->
            if (st == TextToSpeech.SUCCESS) {
                tts?.language = Locale("tr", "TR")
                tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(id: String?) {}
                    override fun onDone(id: String?) { ui.postDelayed({ maybeListen() }, 250) }
                    @Deprecated("") override fun onError(id: String?) { ui.post { maybeListen() } }
                })
            }
        }
        val key = { k: String -> { prefs.getString(k, "") ?: "" } }
        controller = Controller(router, PhonePlatform(applicationContext, router), PrefsNotes(this), scope, ::ask, ::say,
            speak = ::speak,
            usage = PrefsUsage(this), workflows = PrefsWorkflows(this),
            planner = ChainPlanner(listOf(GeminiPlanner(key("gemini_key")), LlmPlanner(key("groq_key")))),
            agentModel = GroqChat(key("groq_key")))
        setContentView(buildUi())
        val perms = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (android.os.Build.VERSION.SDK_INT >= 33) perms += Manifest.permission.POST_NOTIFICATIONS
        requestPermissions(perms.toTypedArray(), 1)
        bot("Merhaba! Ne yapayım? Örnek: “TikTok'a git, ben dur diyene kadar kaydır”, “sağa kaydır”, “YouTube'dan enes batur aç”, “ekranda ne var”.")
    }

    override fun onResume() { super.onResume(); refreshStatus() }
    override fun onDestroy() { scope.cancel(); recognizer?.destroy(); tts?.shutdown(); super.onDestroy() }

    private fun refreshStatus() {
        val on = KusService.instance != null
        val ai = when {
            !(prefs.getString("groq_key", "").isNullOrBlank()) -> " · Yapay zekâ: ekranı görerek (Groq)"
            !(prefs.getString("gemini_key", "").isNullOrBlank()) -> " · Yapay zekâ: Gemini"
            else -> " · Yapay zekâ kapalı"
        }
        statusText.text = (if (on) "Telefon kontrolü açık" else "Kontrol kapalı — dokun ve aç") + ai
        (statusDot.background as GradientDrawable).setColor(if (on) C.OK else C.WARN)
    }

    // ---------------------------------------------------------------- arayüz
    private fun buildUi(): View {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(C.BG); setPadding(dp(16), dp(20), dp(16), dp(12)) }

        // Başlık
        val header = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL }
        header.addView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(TextView(context).apply { text = "Kuş Bakışı"; textSize = 26f; setTextColor(C.TEXT); typeface = Typeface.DEFAULT_BOLD })
            val st = LinearLayout(context).apply { gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(4), 0, 0) }
            statusDot = View(context).apply { background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(C.WARN) } }
            st.addView(statusDot, LinearLayout.LayoutParams(dp(8), dp(8)).apply { rightMargin = dp(6) })
            statusText = TextView(context).apply { textSize = 12f; setTextColor(C.DIM) }
            st.addView(statusText)
            st.setOnClickListener { if (KusService.instance == null) startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
            addView(st)
        }, LinearLayout.LayoutParams(0, -2, 1f))
        header.addView(TextView(this).apply {
            text = "⚙"; textSize = 22f; setTextColor(C.TEXT); gravity = Gravity.CENTER
            background = round(C.CARD, 22); setOnClickListener { settings() }
        }, LinearLayout.LayoutParams(dp(44), dp(44)))
        root.addView(header)

        // Sohbet
        scroll = ScrollView(this).apply { isVerticalScrollBarEnabled = false }
        chat = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(0, dp(12), 0, dp(12)) }
        scroll.addView(chat)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        // Canlı döküm
        live = TextView(this).apply { textSize = 15f; setTextColor(C.ACCENT); setPadding(dp(4), 0, dp(4), dp(6)); visibility = View.GONE }
        root.addView(live)

        // Hızlı komutlar
        val chips = LinearLayout(this)
        for (c in listOf("Ekranda ne var", "Sonraki video", "Dur diyene kadar kaydır", "Sağa kaydır", "Sola kaydır",
                "Ana ekran", "Geri", "Feneri aç", "Saat kaç", "Modlarımı listele", "Ne açayım")) {
            chips.addView(TextView(this).apply {
                text = c; textSize = 13f; setTextColor(C.TEXT); setPadding(dp(14), dp(8), dp(14), dp(8))
                background = round(C.CARD, 18, C.LINE); setOnClickListener { send(c) }
            }, LinearLayout.LayoutParams(-2, -2).apply { rightMargin = dp(8) })
        }
        root.addView(HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false; addView(chips) },
            LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) })

        // Yazı kutusu
        val inRow = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL; background = round(C.CARD, 24, C.LINE); setPadding(dp(16), 0, dp(6), 0) }
        input = EditText(this).apply {
            hint = "Komut yaz…"; setHintTextColor(C.DIM); setTextColor(C.TEXT); background = null; textSize = 16f
            imeOptions = EditorInfo.IME_ACTION_SEND; inputType = InputType.TYPE_CLASS_TEXT; setSingleLine(true)
            setOnEditorActionListener { _, _, _ -> send(text.toString()); text.clear(); true }
        }
        inRow.addView(input, LinearLayout.LayoutParams(0, dp(48), 1f))
        inRow.addView(TextView(this).apply {
            text = "➤"; textSize = 18f; setTextColor(C.ACCENT); gravity = Gravity.CENTER
            setOnClickListener { send(input.text.toString()); input.text.clear() }
        }, LinearLayout.LayoutParams(dp(44), dp(44)))
        root.addView(inRow, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(14) })

        // Alt sıra: eller serbest | mikrofon | dur
        val bottom = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL }
        val hf = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER }
        handsSwitch = Switch(this).apply {
            setOnCheckedChangeListener { _, on ->
                handsFree = on
                if (on) { bot("Eller serbest açık: konuşmanı sürekli dinliyorum. “Dur” deyince durur."); maybeListen() }
                else { recognizer?.cancel(); setListening(false) }
            }
        }
        hf.addView(handsSwitch)
        hf.addView(TextView(this).apply { text = "Eller serbest"; textSize = 11f; setTextColor(C.DIM) })
        bottom.addView(hf, LinearLayout.LayoutParams(0, -2, 1f))
        mic = TextView(this).apply {
            text = "🎤"; textSize = 34f; gravity = Gravity.CENTER
            background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(C.ACCENT_DARK) }
            elevation = dp(6).toFloat()
            setOnClickListener { if (listening) { recognizer?.stopListening() } else listen() }
        }
        bottom.addView(FrameLayout(this).apply { addView(mic, FrameLayout.LayoutParams(dp(84), dp(84), Gravity.CENTER)) },
            LinearLayout.LayoutParams(0, dp(92), 1f))
        bottom.addView(TextView(this).apply {
            text = "DUR"; textSize = 15f; setTextColor(Color.WHITE); typeface = Typeface.DEFAULT_BOLD; gravity = Gravity.CENTER
            background = round(C.STOP, 26); setOnClickListener { send("dur") }
        }, LinearLayout.LayoutParams(0, dp(52), 1f).apply { leftMargin = dp(18) })
        root.addView(bottom)
        return root
    }

    private fun bubble(text: String, mine: Boolean) {
        val tv = TextView(this).apply {
            this.text = text; textSize = 15f; setTextColor(if (mine) Color.WHITE else C.TEXT)
            setPadding(dp(14), dp(10), dp(14), dp(10)); setLineSpacing(0f, 1.15f)
            background = round(if (mine) C.USER else C.CARD, 18)
            maxWidth = (resources.displayMetrics.widthPixels * 0.8).toInt()
        }
        val lp = LinearLayout.LayoutParams(-2, -2).apply { gravity = if (mine) Gravity.END else Gravity.START; topMargin = dp(6) }
        chat.addView(tv, lp)
        while (chat.childCount > 120) chat.removeViewAt(0)
        scroll.post { scroll.fullScroll(ScrollView.FOCUS_DOWN) }
    }

    private fun bot(msg: String) = ui.post { bubble(msg, false) }

    // ---------------------------------------------------------------- konuşma
    private fun say(msg: String) {
        ui.post {
            val step = msg.startsWith("→")
            bubble(msg, false)
            if (!step && !msg.startsWith("(")) speak(msg)
        }
    }

    private fun speak(msg: String) {
        ui.post { tts?.speak(msg.take(200), TextToSpeech.QUEUE_FLUSH, null, "kus${System.nanoTime()}") }
    }

    private fun send(text: String) {
        val t = text.trim()
        if (t.isEmpty()) return
        bubble(t, true)
        if (router.isStop(t)) { controller.stop(); current?.cancel(); tts?.stop(); say("Durdum."); return }
        current?.cancel()
        val thinking = Runnable { live.text = "Düşünüyorum…"; live.visibility = View.VISIBLE }
        ui.postDelayed(thinking, 400)
        current = scope.launch {
            try { controller.handle(t) } finally { ui.removeCallbacks(thinking); if (!listening) live.visibility = View.GONE }
            ui.postDelayed({ maybeListen() }, 600)
        }
    }

    /** Riskli işlerde Evet/Hayır sorar; 15 sn cevap yoksa HAYIR sayılır. */
    private suspend fun ask(reason: String): Boolean = withContext(Dispatchers.Main) {
        speak("Onay gerekli. $reason")
        withTimeoutOrNull(15_000) {
            suspendCancellableCoroutine { cont ->
                val d = AlertDialog.Builder(this@MainActivity).setTitle("Onay gerekli").setMessage("$reason\n\nDevam edilsin mi?")
                    .setPositiveButton("Evet") { _, _ -> if (cont.isActive) cont.resume(true) {} }
                    .setNegativeButton("Hayır") { _, _ -> if (cont.isActive) cont.resume(false) {} }
                    .setOnCancelListener { if (cont.isActive) cont.resume(false) {} }.create()
                d.show()
                cont.invokeOnCancellation { d.dismiss() }
            }
        } ?: false
    }

    // ---------------------------------------------------------------- ayarlar
    private fun settings() {
        fun field(h: String, k: String) = EditText(this).apply {
            hint = if ((prefs.getString(k, "") ?: "").isBlank()) h else "$h — kayıtlı ✓"
            setSingleLine(true); inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
        }
        val g = field("Gemini anahtarı", "gemini_key")
        val q = field("Groq anahtarı", "groq_key")
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(8), dp(20), 0)
            addView(TextView(context).apply {
                textSize = 13f
                text = "• Gemini (aistudio.google.com, ücretsiz): serbest cümleleri anlar. Ona yalnızca söylediğin cümle gider.\n" +
                    "• Groq (console.groq.com, ücretsiz): ekranı görerek adım adım iş yapan ajan. Ekrandaki yazılar yalnızca buna gider (verini eğitimde kullanmayan sağlayıcı); parola alanları hiç okunmaz.\n" +
                    "Boş bırakılan alan değişmez; silmek için tek boşluk yaz."
            })
            addView(g); addView(q)
        }
        AlertDialog.Builder(this).setTitle("Ayarlar").setView(box)
            .setPositiveButton("Kaydet") { _, _ ->
                val e = prefs.edit()
                for ((f, k) in listOf(g to "gemini_key", q to "groq_key")) { val raw = f.text.toString(); if (raw.isNotEmpty()) e.putString(k, raw.trim()) }
                e.apply(); refreshStatus(); bot("Kaydedildi.")
            }
            .setNeutralButton("Erişilebilirlik") { _, _ -> startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
            .setNegativeButton("Kapat", null).show()
    }

    // ---------------------------------------------------------------- dinleme
    private fun setListening(on: Boolean) {
        listening = on
        (mic.background as GradientDrawable).setColor(if (on) C.STOP else C.ACCENT_DARK)
        mic.animate().scaleX(if (on) 1.12f else 1f).scaleY(if (on) 1.12f else 1f).setDuration(180).start()
        if (!on) live.visibility = View.GONE
    }

    /** Eller serbest açıksa, konuşma (TTS) bitince yeniden dinler. Kendi sesimizi duymamak için konuşurken dinlemez. */
    private fun maybeListen() {
        if (!handsFree || listening || isFinishing) return
        if (tts?.isSpeaking == true) return
        listen()
    }

    private fun listen() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            bot("Mikrofon izni gerekli."); requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1); return
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) { bot("Bu telefonda konuşma tanıma yok."); return }
        tts?.stop()
        if (recognizer == null) recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onResults(r: Bundle?) {
                    setListening(false)
                    val text = r?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                    if (text.isNullOrBlank()) ui.postDelayed({ maybeListen() }, 300) else send(text)
                }
                override fun onError(e: Int) { setListening(false); ui.postDelayed({ maybeListen() }, if (e == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 800 else 300) }
                override fun onReadyForSpeech(p: Bundle?) { setListening(true) }
                override fun onPartialResults(p: Bundle?) {
                    p?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.takeIf { it.isNotBlank() }?.let {
                        live.text = "“$it”"; live.visibility = View.VISIBLE
                        if (router.isStop(it) && controller.autoSwiping) { recognizer?.stopListening() }
                    }
                }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(v: Float) { if (listening) { val s = 1.08f + (v.coerceIn(0f, 10f) / 60f); mic.scaleX = s; mic.scaleY = s } }
                override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onEvent(t: Int, p: Bundle?) {}
            })
        }
        recognizer?.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 900L)
        })
    }
}

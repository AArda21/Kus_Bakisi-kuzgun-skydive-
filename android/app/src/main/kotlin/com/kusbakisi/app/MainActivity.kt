package com.kusbakisi.app

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.view.Gravity
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import com.kusbakisi.core.Controller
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

class MainActivity : Activity() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val ui = Handler(Looper.getMainLooper())
    private lateinit var log: TextView
    private lateinit var scroll: ScrollView
    private lateinit var status: TextView
    private lateinit var input: EditText
    private lateinit var mic: Button
    private lateinit var controller: Controller
    private val router = Router()
    private var current: Job? = null
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        tts = TextToSpeech(this) { st -> if (st == TextToSpeech.SUCCESS) tts?.language = Locale("tr", "TR") }
        controller = Controller(router, PhonePlatform(applicationContext, router), PrefsNotes(this), scope, ::ask, ::say,
            usage = PrefsUsage(this), workflows = PrefsWorkflows(this),
            planner = com.kusbakisi.core.ChainPlanner(listOf(
                com.kusbakisi.core.GeminiPlanner({ getSharedPreferences("kus", MODE_PRIVATE).getString("gemini_key", "") ?: "" }),
                LlmPlanner({ getSharedPreferences("kus", MODE_PRIVATE).getString("groq_key", "") ?: "" }))))
        setContentView(buildUi())
        val perms = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (android.os.Build.VERSION.SDK_INT >= 33) perms += Manifest.permission.POST_NOTIFICATIONS
        requestPermissions(perms.toTypedArray(), 1)
        say("Hazır. Mikrofon düğmesine basıp konuş ya da yaz. Örnek: \"YouTube'u aç, sonra sonraki video\".")
    }

    override fun onResume() { super.onResume(); refreshStatus() }

    override fun onDestroy() {
        scope.cancel(); recognizer?.destroy(); tts?.shutdown(); super.onDestroy()
    }

    private fun refreshStatus() {
        val on = KusService.instance != null
        status.text = if (on) "● Erişilebilirlik servisi açık" else "○ Servis kapalı: dokunma/kaydırma/yazma için Erişilebilirlik'ten aç"
        status.setTextColor(if (on) Color.rgb(0, 120, 60) else Color.rgb(180, 60, 0))
    }

    private fun buildUi(): LinearLayout {
        fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16), dp(32), dp(16), dp(16)) }
        root.addView(TextView(this).apply { text = "Kuş Bakışı"; textSize = 26f })
        status = TextView(this).apply { textSize = 14f; setPadding(0, dp(4), 0, dp(8)) }
        root.addView(status)
        root.addView(Button(this).apply {
            text = "Erişilebilirlik ayarlarını aç"
            setOnClickListener { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
        })
        root.addView(Button(this).apply {
            text = "Yapay zekâ anahtarları (Gemini / Groq)"
            setOnClickListener { askKey() }
        })
        scroll = ScrollView(this)
        log = TextView(this).apply { textSize = 15f; setPadding(dp(4), dp(8), dp(4), dp(8)) }
        scroll.addView(log)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        input = EditText(this).apply {
            hint = "Komut yaz…"; imeOptions = EditorInfo.IME_ACTION_SEND; setSingleLine(true)
            setOnEditorActionListener { _, _, _ -> send(text.toString()); text.clear(); true }
        }
        root.addView(input)
        val row = LinearLayout(this).apply { gravity = Gravity.CENTER }
        mic = Button(this).apply { text = "🎤 Konuş"; textSize = 18f; setOnClickListener { listen() } }
        val stop = Button(this).apply { text = "⏹ Dur"; textSize = 18f; setOnClickListener { send("dur") } }
        row.addView(mic, LinearLayout.LayoutParams(0, dp(64), 2f))
        row.addView(stop, LinearLayout.LayoutParams(0, dp(64), 1f))
        root.addView(row)
        return root
    }

    private fun askKey() {
        val sp = getSharedPreferences("kus", MODE_PRIVATE)
        fun field(h: String, k: String) = EditText(this).apply { hint = h; setSingleLine(true); setText(if ((sp.getString(k, "") ?: "").isEmpty()) "" else "") }
        val g = field("Gemini anahtarı (aistudio.google.com, ücretsiz)", "gemini_key")
        val q = field("Groq anahtarı (console.groq.com, ücretsiz)", "groq_key")
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 16, 48, 0); addView(g); addView(q) }
        android.app.AlertDialog.Builder(this)
            .setTitle("Yapay zekâ anahtarları")
            .setMessage("Anlamadığım cümleleri çözmek için yalnızca söylediğin cümle gider; ekran içeriği asla gitmez. Önce Gemini, olmazsa Groq denenir. Boş alan o anahtarı değiştirmez; silmek için tek boşluk yaz.")
            .setView(box)
            .setPositiveButton("Kaydet") { _, _ ->
                val e = sp.edit()
                for ((f, k) in listOf(g to "gemini_key", q to "groq_key")) {
                    val raw = f.text.toString()
                    if (raw.isEmpty()) continue
                    e.putString(k, raw.trim())
                }
                e.apply(); say("Kaydedildi.")
            }
            .setNegativeButton("Vazgeç", null).show()
    }

    private fun say(msg: String) {
        ui.post {
            log.append("• $msg\n")
            scroll.post { scroll.fullScroll(ScrollView.FOCUS_DOWN) }
            tts?.speak(msg.take(200), TextToSpeech.QUEUE_FLUSH, null, "kus")
        }
    }

    private fun send(text: String) {
        val t = text.trim()
        if (t.isEmpty()) return
        log.append("> $t\n")
        if (router.isStop(t)) { controller.stop(); current?.cancel(); tts?.stop(); say("Durdum."); return }
        current = scope.launch { controller.handle(t) }
    }

    /** Riskli işlerde Evet/Hayır sorar; 15 sn cevap yoksa HAYIR sayılır. */
    private suspend fun ask(reason: String): Boolean = withContext(Dispatchers.Main) {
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

    private fun listen() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            say("Mikrofon izni gerekli."); requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1); return
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) { say("Bu telefonda konuşma tanıma yok."); return }
        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onResults(r: Bundle?) {
                    mic.text = "🎤 Konuş"
                    r?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.let { send(it) }
                }
                override fun onError(e: Int) { mic.text = "🎤 Konuş"; say("Anlayamadım, tekrar dene.") }
                override fun onReadyForSpeech(p: Bundle?) { mic.text = "🎤 Dinliyorum…" }
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(v: Float) {}
                override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onPartialResults(p: Bundle?) {}
                override fun onEvent(t: Int, p: Bundle?) {}
            })
            startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
                putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
            })
        }
    }
}

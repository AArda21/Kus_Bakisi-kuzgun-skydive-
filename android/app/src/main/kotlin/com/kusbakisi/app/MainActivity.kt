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
import kotlinx.coroutines.isActive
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

class PrefsFacts(ctx: Context) : com.kusbakisi.core.FactStore {
    private val sp = ctx.getSharedPreferences("kus_facts", Context.MODE_PRIVATE)
    private val mem = com.kusbakisi.core.MemoryFacts().also { m -> val a = JSONArray(sp.getString("f", "[]")); for (i in 0 until a.length()) m.add(a.getString(i)) }
    private fun save() = sp.edit().putString("f", JSONArray(mem.all()).toString()).apply()
    override fun all() = mem.all()
    override fun add(text: String) = mem.add(text).also { if (it) save() }
    override fun remove(query: String) = mem.remove(query).also { if (it > 0) save() }
}

/** Proje notları: filesDir/projeler/<ad>.md (markdown; Obsidian/GitHub'a aktarılabilir). */
class PrefsProjects(private val ctx: Context) : com.kusbakisi.core.ProjectStore {
    private val dir get() = java.io.File(ctx.filesDir, "projeler").also { it.mkdirs() }
    private fun file(name: String) = java.io.File(dir, com.kusbakisi.core.ProjectTalk.slug(name) + ".md")
    override fun names(): List<String> = dir.listFiles { f -> f.extension == "md" }.orEmpty().sortedBy { it.lastModified() }
        .mapNotNull { f -> f.useLines { it.firstOrNull() }?.removePrefix("# ")?.trim() }
    override fun read(name: String): String = file(name).takeIf { it.exists() }?.readText() ?: com.kusbakisi.core.ProjectTalk.markdown(name, emptyList())
    override fun append(name: String, line: String) {
        val f = file(name)
        if (!f.exists()) f.writeText(com.kusbakisi.core.ProjectTalk.markdown(name, emptyList()))
        val stamp = java.text.SimpleDateFormat("d MMM", java.util.Locale("tr", "TR")).format(java.util.Date())
        f.appendText("- $stamp: ${line.replace("\n", " ")}\n")
    }
}

/** "Beni tanı" metni: yalnızca telefonda; ilk açılışta (yoksa) assets/profile.txt içeri alınır. */
class PrefsProfile(private val ctx: Context) : com.kusbakisi.core.ProfileStore {
    private val sp = ctx.getSharedPreferences("kus_profile", Context.MODE_PRIVATE)
    init {
        if (!sp.contains("t") && !sp.getBoolean("imported", false)) {
            try { ctx.assets.open("profile.txt").bufferedReader().use { it.readText() }.takeIf { it.isNotBlank() }?.let { set(it) } } catch (_: Exception) {}
            sp.edit().putBoolean("imported", true).apply()
        }
    }
    override fun get() = sp.getString("t", "") ?: ""
    override fun set(text: String): Boolean {
        val s = text.trim()
        if (s.length > com.kusbakisi.core.MemoryProfile.MAX || com.kusbakisi.core.Safety.secretReason(s).isNotEmpty()) return false
        sp.edit().putString("t", s).apply(); return true
    }
    override fun clear() { sp.edit().remove("t").putBoolean("imported", true).apply() }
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
    private var recognizer: SpeechRecognizer? = null
    private var listening = false
    private var oneShot: Job? = null
    private val prefs get() = Brain.prefs
    private fun hasGroq() = Brain.key("groq_key").isNotBlank()

    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
    private fun round(color: Int, r: Int, stroke: Int? = null) = GradientDrawable().apply {
        setColor(color); cornerRadius = dp(r).toFloat(); stroke?.let { setStroke(dp(1), it) }
    }

    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        Brain.init(this)
        window.statusBarColor = C.BG; window.navigationBarColor = C.BG
        setContentView(buildUi())
        val perms = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (android.os.Build.VERSION.SDK_INT >= 33) perms += Manifest.permission.POST_NOTIFICATIONS
        requestPermissions(perms.toTypedArray(), 1)
        if (Brain.log.isEmpty()) Brain.note("Merhaba! Benimle normal konuşur gibi konuş. Örnek: “TikTok'a gir, ben dur diyene kadar kaydır”, “YouTube'u aç ama önce sesi biraz kıs”, “ekranda ne var”.")
        else Brain.log.forEach { bubble(it.second, it.first) }
    }

    override fun onResume() {
        super.onResume(); refreshStatus()
        Brain.onMessage = { mine, t -> bubble(t, mine) }
        Brain.onLive = { s -> if (s == null) { if (!listening) live.visibility = View.GONE } else { live.text = s; live.visibility = View.VISIBLE } }
        Brain.dialogAsker = ::dialog
        handsSwitch.isChecked = ListenService.running || handsFreeLocal
        if (intent?.getBooleanExtra("listen", false) == true) { intent.removeExtra("listen"); ui.postDelayed({ micPressed() }, 300) }
    }

    override fun onNewIntent(i: Intent?) { super.onNewIntent(i); setIntent(i) }

    override fun onPause() {
        super.onPause()
        Brain.onMessage = null; Brain.onLive = null; Brain.dialogAsker = null
    }

    override fun onDestroy() { scope.cancel(); recognizer?.destroy(); super.onDestroy() }

    private fun refreshStatus() {
        val on = KusService.instance != null
        val ai = when {
            hasGroq() -> " · En iyi mod: Whisper + ekranı gören yapay zekâ"
            Brain.key("gemini_key").isNotBlank() -> " · Yapay zekâ: Gemini"
            else -> " · Yapay zekâ kapalı (⚙)"
        }
        statusText.text = (if (on) "Telefon kontrolü açık" else "Kontrol kapalı — dokun ve aç") + ai
        (statusDot.background as GradientDrawable).setColor(if (on) C.OK else C.WARN)
    }

    // ---------------------------------------------------------------- arayüz
    private fun buildUi(): View {
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(C.BG); setPadding(dp(16), dp(20), dp(16), dp(12)) }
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

        scroll = ScrollView(this).apply { isVerticalScrollBarEnabled = false }
        chat = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(0, dp(12), 0, dp(12)) }
        scroll.addView(chat)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        live = TextView(this).apply { textSize = 15f; setTextColor(C.ACCENT); setPadding(dp(4), 0, dp(4), dp(6)); visibility = View.GONE }
        root.addView(live)

        val chips = LinearLayout(this)
        for (c in listOf("Ekranda ne var", "Sonraki video", "Dur diyene kadar kaydır", "Sağa kaydır", "Sola kaydır",
                "Ana ekran", "Geri", "Feneri aç", "Saat kaç", "Modlarımı listele", "Ne açayım")) {
            chips.addView(TextView(this).apply {
                text = c; textSize = 13f; setTextColor(C.TEXT); setPadding(dp(14), dp(8), dp(14), dp(8))
                background = round(C.CARD, 18, C.LINE); setOnClickListener { Brain.send(c) }
            }, LinearLayout.LayoutParams(-2, -2).apply { rightMargin = dp(8) })
        }
        root.addView(HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false; addView(chips) },
            LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) })

        val inRow = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL; background = round(C.CARD, 24, C.LINE); setPadding(dp(16), 0, dp(6), 0) }
        input = EditText(this).apply {
            hint = "Bir şey yaz ya da konuş…"; setHintTextColor(C.DIM); setTextColor(C.TEXT); background = null; textSize = 16f
            imeOptions = EditorInfo.IME_ACTION_SEND; inputType = InputType.TYPE_CLASS_TEXT; setSingleLine(true)
            setOnEditorActionListener { _, _, _ -> Brain.send(text.toString()); text.clear(); true }
        }
        inRow.addView(input, LinearLayout.LayoutParams(0, dp(48), 1f))
        inRow.addView(TextView(this).apply {
            text = "➤"; textSize = 18f; setTextColor(C.ACCENT); gravity = Gravity.CENTER
            setOnClickListener { Brain.send(input.text.toString()); input.text.clear() }
        }, LinearLayout.LayoutParams(dp(44), dp(44)))
        root.addView(inRow, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(14) })

        val bottom = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL }
        val hf = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER }
        handsSwitch = Switch(this).apply { setOnCheckedChangeListener { _, on -> setHandsFree(on) } }
        hf.addView(handsSwitch)
        hf.addView(TextView(this).apply { text = "Eller serbest"; textSize = 11f; setTextColor(C.DIM) })
        bottom.addView(hf, LinearLayout.LayoutParams(0, -2, 1f))
        mic = TextView(this).apply {
            text = "🎤"; textSize = 34f; gravity = Gravity.CENTER
            background = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(C.ACCENT_DARK) }
            elevation = dp(6).toFloat()
            setOnClickListener { micPressed() }
        }
        bottom.addView(FrameLayout(this).apply { addView(mic, FrameLayout.LayoutParams(dp(84), dp(84), Gravity.CENTER)) },
            LinearLayout.LayoutParams(0, dp(92), 1f))
        bottom.addView(TextView(this).apply {
            text = "DUR"; textSize = 15f; setTextColor(Color.WHITE); typeface = Typeface.DEFAULT_BOLD; gravity = Gravity.CENTER
            background = round(C.STOP, 26); setOnClickListener { Brain.send("dur") }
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
        chat.addView(tv, LinearLayout.LayoutParams(-2, -2).apply { gravity = if (mine) Gravity.END else Gravity.START; topMargin = dp(6) })
        while (chat.childCount > 120) chat.removeViewAt(0)
        scroll.post { scroll.fullScroll(ScrollView.FOCUS_DOWN) }
    }

    private suspend fun dialog(reason: String): Boolean? = suspendCancellableCoroutine { cont ->
        val d = AlertDialog.Builder(this).setTitle("Onay gerekli").setMessage("$reason\n\nDevam edilsin mi? (Sesle “evet” / “hayır” da diyebilirsin.)")
            .setPositiveButton("Evet") { _, _ -> if (cont.isActive) cont.resume(true) {} }
            .setNegativeButton("Hayır") { _, _ -> if (cont.isActive) cont.resume(false) {} }
            .setOnCancelListener { if (cont.isActive) cont.resume(false) {} }.create()
        d.show()
        cont.invokeOnCancellation { ui.post { d.dismiss() } }
    }

    // ---------------------------------------------------------------- ayarlar
    private fun settings() {
        fun field(h: String, k: String) = EditText(this).apply {
            hint = if (Brain.key(k).isBlank()) h else "$h — kayıtlı ✓"
            setSingleLine(true); inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
        }
        val q = field("Groq anahtarı (önerilen)", "groq_key")
        val g = field("Gemini anahtarı", "gemini_key")
        val cl = field("Claude API anahtarı (isteğe bağlı, ücretli)", "claude_key")
        val me = EditText(this).apply {
            hint = "Beni tanı: kendini anlatan metin (telefonda kalır)"; setText(PrefsProfile(this@MainActivity).get())
            minLines = 4; maxLines = 8; gravity = android.view.Gravity.TOP; inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
        }
        val ght = field("GitHub anahtarı (proje notlarını yollamak için)", "github_token")
        val ghr = field("GitHub deposu: kullanıcı/depo", "github_repo")
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(8), dp(20), 0)
            addView(TextView(context).apply {
                textSize = 13f
                text = "• Groq (console.groq.com, ücretsiz) — ÖNERİLEN: sesini Whisper ile çok daha doğru yazıya döker, arka planda dinler, ekranı görerek her uygulamada iş yapar. Groq verini eğitimde kullanmaz.\n" +
                    "• Gemini (aistudio.google.com, ücretsiz): yedek olarak serbest cümleleri anlar; ona yalnızca söylediğin cümle gider, ekran asla gitmez.\n" +
                    "• Claude API (console.anthropic.com, ÜCRETLİ, isteğe bağlı): en iyi anlama. Claude.ai aboneliğin API yerine geçmez; ayrı API anahtarı gerekir, kullandıkça az bir ücret kesilir. Boş bırakırsan hiç kullanılmaz.\n" +
                    "• GitHub (isteğe bağlı): \"notları githuba yolla\" dediğinde proje notları depona Projeler/ klasörüne yazılır. github.com/settings/personal-access-tokens'ten SADECE o depoya \"Contents: Read and write\" izinli bir anahtar oluştur. Her yollamada onay sorulur.\n" +
                    "• Beni tanı: kendini anlatan metin. Yalnızca sohbet/proje/ekranı gören yapay zekâ (Claude, Groq) görür; Gemini'ye hiç gitmez. Parola, kart ya da kimlik numarası içeriyorsa kaydedilmez.\n" +
                    "Boş bırakılan alan değişmez; silmek için tek boşluk yaz."
            })
            addView(q); addView(g); addView(cl); addView(ght); addView(ghr); addView(me)
        }
        val scroll = android.widget.ScrollView(this).apply { addView(box) }
        AlertDialog.Builder(this).setTitle("Ayarlar").setView(scroll)
            .setPositiveButton("Kaydet") { _, _ ->
                val e = prefs.edit()
                for ((f, k) in listOf(g to "gemini_key", q to "groq_key", cl to "claude_key", ght to "github_token", ghr to "github_repo")) { val raw = f.text.toString(); if (raw.isNotEmpty()) e.putString(k, raw.trim()) }
                e.apply(); refreshStatus()
                val txt = me.text.toString().trim(); val store = PrefsProfile(this)
                if (txt != store.get()) { if (txt.isEmpty()) store.clear() else if (!store.set(txt)) Brain.note("Tanıma metni kaydedilmedi: çok uzun (en çok ${com.kusbakisi.core.MemoryProfile.MAX} karakter) ya da parola/kart/kimlik benzeri içerik var.") }
                Brain.note("Kaydedildi.")
            }
            .setNeutralButton("Diğer izinler…") { _, _ -> permissions() }
            .setNegativeButton("Kapat", null).show()
    }

    private fun permissions() {
        val bubbleOn = prefs.getBoolean("bubble", true)
        val items = arrayOf(
            (if (KusService.instance != null) "✓ " else "• ") + "Telefon kontrolü (Erişilebilirlik)",
            (if (MediaWatch.granted(this)) "✓ " else "• ") + "Video bitişi (bildirim erişimi — yalnızca video konumu okunur)",
            (if (bubbleOn) "✓ " else "• ") + "Ekranda yüzen Kuş düğmesi (dokun: dinle, uzun bas: dur)",
            "Xiaomi/MIUI: arka planda çalışma izinleri")
        AlertDialog.Builder(this).setTitle("İzinler ve ayarlar").setItems(items) { _, w ->
            when (w) {
                0 -> startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                1 -> startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
                2 -> { prefs.edit().putBoolean("bubble", !bubbleOn).apply(); KusService.instance?.showBubble(!bubbleOn); Brain.note(if (bubbleOn) "Yüzen düğme kapatıldı." else "Yüzen düğme açıldı.") }
                3 -> {
                    Brain.note("Xiaomi'de: Uygulama bilgisi → Otomatik başlatma: AÇIK; Pil tasarrufu: Kısıtlama yok; Diğer izinler → \"Arka planda açılır pencere göster\": AÇIK. Son uygulamalarda Kuş Bakışı'nı aşağı çekip kilitle.")
                    startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.parse("package:$packageName")))
                }
            }
        }.setNegativeButton("Kapat", null).show()
    }

    // ---------------------------------------------------------------- dinleme
    private var handsFreeLocal = false

    private fun micOk(): Boolean {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) return true
        Brain.note("Mikrofon izni gerekli."); requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1); return false
    }

    private fun setHandsFree(on: Boolean) {
        if (on && !micOk()) { handsSwitch.isChecked = false; return }
        if (hasGroq()) {
            handsFreeLocal = false
            if (on && !ListenService.running) { ListenService.start(this); Brain.note("Eller serbest açık: başka uygulamadayken de dinliyorum. Videonun ve kendi sesimi süzüyorum. Bildirimden ya da burada kapatabilirsin.") }
            if (!on && ListenService.running) ListenService.stop(this)
        } else {
            handsFreeLocal = on
            if (on) { Brain.note("Eller serbest (basit mod): bu ekran açıkken dinliyorum. Arka planda ve daha doğru dinleme için ⚙'den Groq anahtarı gir."); maybeListen() }
            else { recognizer?.cancel(); setListening(false) }
        }
    }

    private fun setListening(on: Boolean) {
        listening = on
        (mic.background as GradientDrawable).setColor(if (on) C.STOP else C.ACCENT_DARK)
        mic.animate().scaleX(if (on) 1.12f else 1f).scaleY(if (on) 1.12f else 1f).setDuration(180).start()
        if (!on) live.visibility = View.GONE
    }

    private fun micPressed() {
        if (listening) { oneShot?.cancel(); recognizer?.stopListening(); setListening(false); return }
        if (!micOk()) return
        Brain.stopSpeaking()
        if (hasGroq() && !ListenService.running) whisperOnce() else if (!ListenService.running) recognizeOnce()
        else Brain.note("Zaten dinliyorum (eller serbest açık).")
    }

    /** Tek seferlik: yankı engelleyici mikrofon + Whisper. */
    private fun whisperOnce() {
        setListening(true); live.text = "Dinliyorum…"; live.visibility = View.VISIBLE
        oneShot = scope.launch {
            val cap = VoiceCapture()
            var cancelled = false
            val text = withContext(Dispatchers.IO) {
                try {
                    val wav = cap.nextUtterance(pause = { false }, cancelled = { cancelled || !isActive }, onStart = { Brain.live("…") }, maxMs = 20_000)
                    if (wav == null || !Offline.gate(wav)) null else { Brain.live("Anlıyorum…"); Whisper.transcribe(wav, Brain.key("groq_key")) }
                } finally { cap.release() }
            }
            setListening(false); live.visibility = View.GONE
            if (text == null && com.kusbakisi.core.NetLog.last.startsWith("Ses")) Brain.note(com.kusbakisi.core.NetLog.last.take(140))
            Brain.heard(text)
            cancelled = true
        }
    }

    private fun maybeListen() {
        if (!handsFreeLocal || listening || isFinishing) return
        if (Brain.speaking || Brain.busy) { ui.postDelayed({ maybeListen() }, 400); return }
        recognizeOnce()
    }

    /** Anahtar yoksa: telefonun kendi (çevrimiçi) tanıması. */
    private fun recognizeOnce() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) { Brain.note("Bu telefonda konuşma tanıma yok."); return }
        if (recognizer == null) recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onResults(r: Bundle?) {
                    setListening(false)
                    Brain.heard(r?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull())
                    ui.postDelayed({ maybeListen() }, 700)
                }
                override fun onError(e: Int) { setListening(false); ui.postDelayed({ maybeListen() }, if (e == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) 800 else 300) }
                override fun onReadyForSpeech(p: Bundle?) { setListening(true) }
                override fun onPartialResults(p: Bundle?) {
                    p?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.takeIf { it.isNotBlank() }?.let {
                        live.text = "“$it”"; live.visibility = View.VISIBLE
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
            putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 1200L)
        })
    }
}

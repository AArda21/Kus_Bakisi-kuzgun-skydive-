package com.kusbakisi.app

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.*
import com.kusbakisi.core.NoteStore
import com.kusbakisi.core.Safety
import org.json.JSONArray

class PrefsNotes(ctx: Context) : NoteStore {
    private val sp = ctx.getSharedPreferences("kus", Context.MODE_PRIVATE)
    override fun all(): List<String> {
        val arr = JSONArray(sp.getString("notes", "[]"))
        return List(arr.length()) { arr.getString(it) }.filter { Safety.secretReason(it).isEmpty() }
    }

    override fun add(text: String): Boolean {
        val t = text.trim()
        val cur = all()
        if (t.isEmpty() || t.length > 300 || Safety.secretReason(t).isNotEmpty() || cur.size >= 200) return false
        sp.edit().putString("notes", JSONArray(cur + t).toString()).apply()
        return true
    }
}

class MainActivity : Activity() {
    private val app get() = application as KusApp
    private val input by lazy { SpeechInput(this) }
    private val dark by lazy { resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK == Configuration.UI_MODE_NIGHT_YES }
    private val canvas by lazy { Color.parseColor(if (dark) "#151B19" else "#F3F6F3") }
    private val paper by lazy { Color.parseColor(if (dark) "#23302B" else "#FFFFFF") }
    private val ink by lazy { Color.parseColor(if (dark) "#F2F6F1" else "#19281F") }
    private val muted by lazy { Color.parseColor(if (dark) "#B8C8C2" else "#485E55") }
    private val green = Color.rgb(0, 117, 89)
    private lateinit var page: LinearLayout
    private lateinit var status: TextView
    private lateinit var live: TextView
    private lateinit var answer: TextView
    private lateinit var mic: Button
    private var current = 0
    private var afterPermission: (() -> Unit)? = null
    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
    private fun shape(color: Int, radius: Int) = GradientDrawable().apply { setColor(color); cornerRadius = dp(radius).toFloat() }
    private fun col() = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
    private fun label(s: String, size: Int = 16, color: Int = ink) = TextView(this).apply {
        text = s
        textSize = size.toFloat()
        setTextColor(color)
        setPadding(dp(6), dp(6), dp(6), dp(6))
    }

    private fun button(s: String, bg: Int = paper, fg: Int = ink, click: () -> Unit) = Button(this).apply {
        text = s
        isAllCaps = false
        textSize = 15f
        setTextColor(fg)
        setTypeface(typeface, Typeface.BOLD)
        background = shape(bg, 18)
        setPadding(dp(10), dp(10), dp(10), dp(10))
        minHeight = dp(50)
        setOnClickListener { click() }
    }

    private fun LinearLayout.line(v: View) = addView(v, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) })
    private fun row(vararg views: View) = LinearLayout(this).apply {
        views.forEach { addView(it, LinearLayout.LayoutParams(0, -2, 1f).apply { setMargins(dp(2), 0, dp(2), 0) }) }
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        window.statusBarColor = canvas
        window.navigationBarColor = canvas
        if (Build.VERSION.SDK_INT >= 30) {
            val light = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS or
                android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS
            window.insetsController?.setSystemBarsAppearance(if (dark) 0 else light, light)
        } else if (!dark) {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        }
        app.initSpeech()
        val root = col().apply { setBackgroundColor(canvas); setPadding(dp(16), dp(10), dp(16), dp(14)) }
        root.addView(label("Kuş Bakışı   ·   Astra", 24).apply { typeface = Typeface.DEFAULT_BOLD })
        status = label("", 14, muted)
        root.line(status)
        page = col()
        val scroller = ScrollView(this).apply { addView(page) }
        root.addView(scroller, LinearLayout.LayoutParams(-1, 0, 1f))
        val tabs = arrayOf("Komut", "Geçmiş", "Ayarlar")
        root.line(row(*tabs.mapIndexed { index, title -> button(title) { show(index); scroller.scrollTo(0, 0) } }.toTypedArray()))
        root.addView(button("■   Dur", Color.rgb(177, 49, 45), Color.WHITE) { app.stop() })
        setContentView(root)
        show(0)
    }

    override fun onResume() { super.onResume(); app.activity = this; refresh() }
    override fun onPause() {
        stopInput()
        if (app.activity === this) app.activity = null
        super.onPause()
    }

    fun refresh() {
        val access = if (KusService.instance == null) "Erişilebilirlik kapalı" else "Erişilebilirlik açık"
        status.text = getString(R.string.status_line, access, if (app.wake == null) "Bas ve konuş" else "Kuş dinliyor")
        if (::answer.isInitialized) answer.text = app.result
        if (current != 0) show(current)
    }

    private fun show(index: Int) {
        current = index
        page.removeAllViews()
        when (index) {
            0 -> home()
            1 -> {
                page.line(label("Son komutlar", 22))
                page.line(label("Yalnız bu oturumdaki kısa komutlar. Tekrar etmek için dokun.", 15, muted))
                if (app.history.rows.isEmpty()) page.line(label("Henüz tekrarlanacak komut yok."))
                app.history.rows.forEach { raw -> page.line(button("↻   $raw") { show(0); app.submit(raw) }) }
                page.line(button("Geçmişi temizle") { app.setting("Oturum geçmişi silinsin mi?") { app.history.clear() } })
            }
            2 -> settings()
        }
    }

    private fun home() {
        live = label("“YouTube’da kedi ara, ikinci videoyu aç”", 18, muted).apply { gravity = Gravity.CENTER; minLines = 2 }
        page.line(live)
        mic = button("Konuş", green, Color.WHITE) { permissions { listen() } }.apply {
            background = shape(green, 100)
            textSize = 20f
            setCompoundDrawablesWithIntrinsicBounds(0, android.R.drawable.ic_btn_speak_now, 0, 0)
            compoundDrawablePadding = dp(6)
            contentDescription = "Mikrofonu aç ve komut ver"
        }
        page.addView(mic, LinearLayout.LayoutParams(dp(146), dp(146)).apply {
            gravity = Gravity.CENTER_HORIZONTAL
            setMargins(0, dp(8), 0, dp(16))
        })
        answer = label(app.result, 17).apply {
            background = shape(paper, 20)
            setPadding(dp(18), dp(14), dp(18), dp(14))
        }
        page.line(answer)
        val text = EditText(this).apply {
            hint = "Komut yaz"
            setTextColor(ink)
            setHintTextColor(muted)
            setSingleLine()
            imeOptions = EditorInfo.IME_ACTION_SEND or EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            isSaveEnabled = false
        }
        fun send() {
            val raw = text.text.toString()
            text.text.clear()
            app.submit(raw)
        }
        text.setOnEditorActionListener { _, action, _ -> if (action == EditorInfo.IME_ACTION_SEND) { send(); true } else false }
        page.line(text)
        page.line(button("Uygula") { send() })
    }

    fun transcript(text: String) {
        if (::live.isInitialized) live.text = if (Safety.secretReason(text).isEmpty()) text.take(140) else "Hassas içerik gizlendi."
    }

    fun stopInput() {
        input.close()
        if (::mic.isInitialized) mic.setText(R.string.talk)
    }

    private fun listen() {
        app.silence()
        if (app.wake != null) { app.wake?.direct(); return }
        mic.setText(R.string.listening)
        input.start(false, ::transcript) { raw, _ ->
            mic.setText(R.string.talk)
            if (raw != null) { transcript(raw); app.submit(raw) }
            else transcript("Ses gelmedi. Tekrar dokunabilirsin.")
        }
    }

    private fun permissions(ready: () -> Unit) {
        val needed = mutableListOf(Manifest.permission.RECORD_AUDIO)
        if (Build.VERSION.SDK_INT >= 33) needed += Manifest.permission.POST_NOTIFICATIONS
        val missing = needed.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
        if (missing.isEmpty()) ready()
        else { afterPermission = ready; requestPermissions(missing.toTypedArray(), 4) }
    }

    override fun onRequestPermissionsResult(code: Int, names: Array<out String>, grants: IntArray) {
        super.onRequestPermissionsResult(code, names, grants)
        val action = afterPermission
        afterPermission = null
        window.decorView.post {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) action?.invoke()
            else app.say("Mikrofon izni yok. Komutunu yazabilirsin.")
        }
    }

    private fun settings() {
        page.line(label("Ayarlar", 22))
        page.line(label("Riskli işlemlerde her zaman onay istenir. 15 saniye sessizlik, hayır sayılır.", 15, muted))
        fun option(title: String, task: () -> Unit) = page.line(button(title, click = task))
        option("Erişilebilirlik izni") {
            app.setting("Erişilebilirlik ayarları açılsın mı?") { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
        }
        option(if (app.wake == null) "“Kuş” ile dinlemeyi başlat" else "Dinlemeyi durdur") {
            if (app.wake != null) app.stop()
            else if (!SpeechInput.onDevice(this)) app.say("Yerel tanıma yok. Konuş düğmesini kullanabilirsin.")
            else permissions {
                app.setting("Mikrofonu bildirimle açık tutup cihazda “Kuş” sözcüğünü dinleyeyim mi?") {
                    stopInput()
                    startForegroundService(Intent(this, WakeService::class.java))
                }
            }
        }
        val voice = app.prefs.getBoolean("voice", true)
        option(if (voice) "Sesli yanıtı kapat" else "Sesli yanıtı aç") {
            app.setting("Cihazdaki Türkçe sesi kullanma ayarı değişsin mi?") {
                app.prefs.edit().putBoolean("voice", !voice).apply()
            }
        }
        option("Video geçiş aralığı • " + app.prefs.getInt("interval", 12) + " sn") {
            val seconds = listOf(3, 5, 8, 12, 20, 30, 60)
            AlertDialog.Builder(this).setTitle("Video süresi görünmüyorsa")
                .setItems(seconds.map { "$it saniye" }.toTypedArray()) { _, index ->
                    app.setting("Kaydırma aralığı değişsin mi?") { app.prefs.edit().putInt("interval", seconds[index]).apply() }
                }.show()
        }
        option("Gemini ve Groq anahtarları") { keys() }
        option(if (app.patterns.learning) "Öğrenmeyi kapat" else "Öğrenmeyi aç") {
            app.submit(if (app.patterns.learning) "öğrenmeyi kapat" else "öğrenmeyi aç")
        }
        option("Öğrendiklerini göster") { show(0); app.submit("öğrendiklerini göster") }
        option("Öğrenilenleri sil") { app.submit("öğrendiklerini sil") }
        option("Rahatsız Etme erişimi") {
            app.setting("Bildirim ilkesi ayarları açılsın mı?") { startActivity(Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS)) }
        }
        option("Uygulama ve pil ayarları") {
            app.setting("Uygulama bilgisi açılsın mı?") {
                startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
            }
        }
        page.line(label("Xiaomi veya MIUI uygulamayı kapatırsa otomatik başlatma ve pil kısıtlarını incele. Dinleme kendiliğinden açılmaz.", 14, muted))
        page.line(label(app.result, 15))
    }

    private fun keys() {
        fun keyField(name: String) = EditText(this).apply {
            hint = name
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
            imeOptions = EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
            isSaveEnabled = false
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
        }
        val gemini = keyField("Gemini")
        val groq = keyField("Groq")
        val box = col().apply { setPadding(dp(18), 0, dp(18), 0); addView(gemini); addView(groq) }
        AlertDialog.Builder(this).setTitle("İsteğe bağlı planlayıcı")
            .setMessage("Çözülemeyen uygun komutlar önce Gemini’ye, gerekirse Groq’a gider. Ekran iletilmez. Boş alan eski anahtarı korur.")
            .setView(box).setPositiveButton("Kaydet") { _, _ ->
                app.setting("Yeni anahtarlar bu cihazda saklansın mı?") {
                    val e = app.prefs.edit()
                    for ((field, key) in listOf(gemini to "gemini_key", groq to "groq_key")) {
                        val value = field.text.toString().trim()
                        if (value.isNotEmpty()) e.putString(key, value)
                        field.text.clear()
                    }
                    e.apply()
                }
            }.setNeutralButton("İkisini sil") { _, _ ->
                app.setting("İki anahtar da silinsin mi?") { app.prefs.edit().remove("groq_key").remove("gemini_key").apply() }
            }.setNegativeButton("Vazgeç", null).create().apply {
                window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
                show()
            }
    }
}

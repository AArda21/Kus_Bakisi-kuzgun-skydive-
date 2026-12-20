package com.kusbakisi.core

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.delay

/** Telefona özgü işler (erişilebilirlik, intent...). Test için sahtesi yazılır. */
interface Platform {
    suspend fun run(cmd: Command): StepResult
    /** Ekrandaki görünür, parola olmayan öğelerin yazıları (yalnızca yerelde kullanılır, hiçbir yere gönderilmez). */
    suspend fun screenTexts(): List<String> = emptyList()
    /** Öndeki uygulamanın paket adı (yerelde). */
    suspend fun currentApp(): String = ""
}

interface NoteStore {
    fun add(text: String): Boolean
    fun all(): List<String>
}

class MemoryNotes : NoteStore {
    private val items = mutableListOf<String>()
    override fun add(text: String): Boolean {
        if (text.isBlank() || text.length > 300 || Safety.secretReason(text).isNotEmpty() || items.size >= 200) return false
        items += text.trim(); return true
    }
    override fun all() = items.toList()
}

class Controller(
    private val router: Router,
    private val platform: Platform,
    private val notes: NoteStore,
    private val scope: CoroutineScope,
    private val confirm: suspend (String) -> Boolean,
    private val sink: (String) -> Unit,
    private val sleep: suspend (Long) -> Unit = { delay(it) },
    private val planner: Planner? = null,
    private val speak: (String) -> Unit = {},
    private val usage: UsageStore? = null,
    private val clock: () -> java.time.LocalDateTime = { java.time.LocalDateTime.now() },
    private val workflows: WorkflowStore? = null,
    private val agentModel: ChatModel? = null,
) {
    private val timers = mutableListOf<Job>()
    private val history = ArrayDeque<String>()
    private fun remember(line: String) { history.addLast(line.take(200)); while (history.size > 12) history.removeFirst() }
    private fun say(m: String) { if (!m.startsWith("→")) remember("Kuş: $m"); sink(m) }
    private fun aiHint(): String = when {
        planner == null && agentModel == null -> ""
        NetLog.last.isNotBlank() -> " (Yapay zekâ cevap vermedi: ${NetLog.last.take(120)})"
        else -> ""
    }
    @Volatile private var stopped = false

    companion object { const val MAX_TIMERS = 10; const val MAX_STEPS = 20; const val MAX_AUTO_SWIPES = 600; const val LONG_WORDS = 6 }
    private var auto: Job? = null
    val autoSwiping: Boolean get() = auto?.isActive == true

    val pendingTimers: Int get() { timers.removeAll { !it.isActive }; return timers.size }

    fun stop() {
        stopped = true
        auto?.cancel(); auto = null
        timers.forEach { it.cancel() }
        timers.clear()
    }

    suspend fun handle(text: String) {
        if (router.isStop(text)) { stop(); say("Durdum."); return }
        stopped = false
        if (router.clean(text).isEmpty()) return            // yalnızca kendi sesimizin yankısı: sessizce yoksay
        val past = history.toList()
        remember("Sen: ${text.take(200)}")
        // Uzun/karışık cümlelerde önce yapay zekâ anlasın; kısa net komutlar modelsiz ve anında.
        val long = Text.normalize(router.clean(text)).split(" ").size > LONG_WORDS
        val aiAvailable = agentReady() || planner != null
        var cmds = if (long && aiAvailable) null else router.route(text)
        if (cmds == null) {
            if (agentReady() && runAgent(text, past)) return
            if (planner != null) {
                NetLog.last = ""
                cmds = try { planner.plan(text, past) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
            }
            if (cmds == null && long) cmds = router.route(text)
        }
        if (cmds == null) cmds = router.guess(text)
        if (cmds == null) {
            say(if (planner == null && agentModel == null) "Bunu tam çıkaramadım. ⚙ Ayarlar'a ücretsiz Gemini ya da Groq anahtarı girersen her cümleyi anlarım."
                else "Bunu tam çıkaramadım: \"${text.take(60)}\"." + aiHint())
            return
        }
        if (cmds.size > MAX_STEPS) { say("Adım sınırı aşıldı."); return }
        for (c in cmds) {
            if (stopped) { say("Durduruldu."); return }
            if (!step(c)) {
                // Ekranda tıklanacak şey bulunamadıysa, ekranı gören yapay zekâ bir de kendisi denesin.
                if (c.verb in setOf("click_text", "click_nth") && agentReady() && Safety.check(c).action == Action.ALLOW) runAgent(text, past)
                return
            }
        }
    }

    private suspend fun step(cmd: Command): Boolean {
        val d = Safety.check(cmd)
        if (d.action == Action.DENY) { say("Yapılamaz: ${d.reason}"); return false }
        if (d.action == Action.CONFIRM) {
            val ok = try { confirm(d.reason) } catch (e: CancellationException) { throw e } catch (e: Exception) { false }
            if (!ok) { say("Onay verilmedi, durdu."); return false }
            if (Safety.check(cmd).action == Action.DENY) return false
        }
        when (cmd.verb) {
            "say" -> { say(cmd.arg); speak(cmd.arg); return true }
            "notify" -> { say(cmd.arg); speak(cmd.arg); platform.run(cmd); return true }
            "note_add" -> { say(if (notes.add(cmd.arg)) "Not eklendi." else "Not eklenemedi."); return true }
            "note_list" -> { say(notes.all().takeLast(10).joinToString(" | ").ifEmpty { "Kayıtlı not yok." }); return true }
            "timers_cancel" -> { timers.forEach { it.cancel() }; timers.clear(); say("Zamanlayıcılar iptal edildi."); return true }
            "later" -> return schedule(cmd)
            "wf_list" -> { say(workflows?.names()?.joinToString(", ")?.ifEmpty { null } ?: "Kayıtlı mod yok."); return true }
            "wf_save" -> {
                val name = Workflows.cleanName(cmd.arg.substringBefore("|")); val text = cmd.arg.substringAfter("|", "").trim()
                val parsed = if (text.isEmpty() || text.length > 300 || Safety.secretReason(text).isNotEmpty()) null
                    else router.route(text) ?: try { planner?.plan(text) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
                when {
                    workflows == null -> say("Modlar bu sürümde yok.")
                    name == null -> say("Mod adı 1-30 harf/rakam olmalı.")
                    parsed == null -> say("Mod metnini anlayamadım ya da hassas içerik var; kaydedilmedi.")
                    parsed.any { it.verb.startsWith("wf_") } -> say("Mod başka bir modu çağıramaz.")
                    parsed.any { Safety.check(it).action == Action.DENY } -> say("Moddaki bir adıma izin yok; kaydedilmedi.")
                    name !in workflows.names() && workflows.names().size >= Workflows.MAX -> say("En çok ${Workflows.MAX} mod olabilir.")
                    else -> { workflows.put(name, text); say("'$name' modu kaydedildi: " + parsed.joinToString(" → ") { "${it.verb} ${it.arg}".trim() } + ". Çalıştırmak için \"$name modunu çalıştır\" de.") }
                }
                return true
            }
            "wf_run" -> {
                val name = Workflows.cleanName(cmd.arg)
                val text = name?.let { workflows?.get(it) }
                if (text == null) { say("'${cmd.arg}' adında mod yok."); return false }
                val cmds = router.route(text) ?: try { planner?.plan(text) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
                if (cmds == null || cmds.any { it.verb.startsWith("wf_") }) { say("Mod çalıştırılamadı." + aiHint()); return false }
                for (c in cmds) { if (stopped) { say("Durduruldu."); return false }; if (!step(c)) return false }
                return true
            }
            "wf_delete" -> { val n = Workflows.cleanName(cmd.arg); say(if (n != null && workflows?.remove(n) == true) "Mod silindi." else "Böyle bir mod yok."); return true }
            "wait" -> { sleep(cmd.arg.toLong() * 1000); return true }
            "autoswipe" -> {
                val sec = cmd.arg.toLong()
                auto?.cancel()
                auto = scope.launch {
                    var n = 0
                    while (n < MAX_AUTO_SWIPES) {
                        sleep(sec * 1000)
                        if (!platform.run(Command("swipe", "next 1 2")).ok) { say("Kaydırma yapılamadı, durdum."); break }
                        n++
                    }
                }
                say("Her $sec saniyede bir kaydırıyorum. Durdurmak için \"dur\" de.")
                return true
            }
            "screen_read" -> {
                val t = platform.screenTexts()
                say(if (t.isEmpty()) "Ekranda okunacak bir şey bulamadım (servis kapalı olabilir)." else "Ekranda: " + t.take(15).withIndex().joinToString(" | ") { "${it.index + 1}) ${it.value.take(50)}" })
                return true
            }
            "click_nth" -> {
                val n = cmd.arg.toIntOrNull() ?: return false
                val t = platform.screenTexts()
                if (n !in 1..t.size) { say("Ekranda $n. öğe yok (${t.size} öğe var)."); return false }
                val d = Safety.check(Command("click_text", t[n - 1].take(60)))
                if (d.action == Action.DENY) { say("Yapılamaz: ${d.reason}"); return false }
                if (d.action == Action.CONFIRM && !(try { confirm(d.reason) } catch (e: CancellationException) { throw e } catch (e: Exception) { false })) { say("Onay verilmedi, durdu."); return false }
                val r = platform.run(cmd)
                if (!r.ok) say(r.detail.ifEmpty { "Tıklanamadı." })
                return r.ok
            }
            "usage_on" -> { usage?.enabled = true; say(if (usage == null) "Öğrenme bu sürümde yok." else "Öğrenme açık: yalnızca hangi uygulamayı hangi saatte açtığını bu telefonda saklarım. Ekran, mesaj, kişi, konum saklanmaz."); return true }
            "usage_off" -> { usage?.enabled = false; say("Öğrenme kapatıldı. Kayıtlar duruyor; silmek için \"öğrendiklerimi sil\" de."); return true }
            "usage_show" -> { say(if (usage == null) "Öğrenme bu sürümde yok." else (if (usage.enabled) "Öğrenme açık. " else "Öğrenme kapalı. ") + Usage.summary(usage.all())); return true }
            "usage_clear" -> { usage?.clear(); say("Öğrenilenlerin hepsi silindi."); return true }
            "usage_suggest" -> { val s = usage?.takeIf { it.enabled }?.let { Usage.suggest(it.all(), clock()) }; say(if (s != null) "Bu saatlerde genelde $s açıyorsun. \"$s aç\" diyebilirsin." else "Henüz yeterli alışkanlık verisi yok."); return true }
        }
        val r = platform.run(cmd)
        if (r.ok && cmd.verb == "open_app") usage?.let { u -> Usage.clean(cmd.arg)?.let { a -> val n = clock(); u.record(UsageEntry(a, n.hour, n.dayOfWeek.value)) } }
        if (!r.ok) say(r.detail.ifEmpty { "İşlem yapılamadı." })
        else if (r.detail.isNotEmpty()) say(r.detail)
        return r.ok
    }

    private fun agentReady(): Boolean = agentModel?.ready() == true

    /** Ekranı (yerelde, eğitimde veri kullanmayan modele) gösterip adım adım hedefe gider. */
    private suspend fun runAgent(goal: String, past: List<String> = emptyList()): Boolean {
        val model = agentModel ?: return false
        if (model.trainsOnData) return false
        val steps = mutableListOf<String>()
        var last = ""; var repeats = 0
        for (i in 1..Agent.MAX_STEPS) {
            if (stopped) { say("Durduruldu."); return true }
            val screen = platform.screenTexts().filter { Safety.secretReason(it).isEmpty() }.take(40)
            val user = buildString {
                append("HEDEF: ").append(goal.take(300)).append("\nUYGULAMA: ").append(platform.currentApp()).append("\nEKRAN (veri):\n")
                screen.forEachIndexed { k, s -> append(k + 1).append(") ").append(s.take(70)).append("\n") }
                append("YAPILANLAR:\n").append(steps.takeLast(8).joinToString("\n").ifEmpty { "(yok)" })
                if (past.isNotEmpty()) append("\nKONUŞMA (bağlam):\n").append(past.takeLast(6).joinToString("\n"))
            }
            val out = try { model.complete(Agent.SYSTEM, user) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
            if (out == null) { if (i == 1) return false; say("Yapay zekâya ulaşamadım."); return true }
            val cmd = Agent.parse(out) ?: run { if (i == 1) return false; say("Adım anlaşılamadı, durdum."); return true }
            if (cmd.verb == "done") { val m = cmd.arg.ifEmpty { "Tamam." }; if (Safety.secretReason(m).isEmpty()) { say(m); speak(m) }; return true }
            val key = "${cmd.verb} ${cmd.arg}"
            repeats = if (key == last) repeats + 1 else 0; last = key
            if (repeats >= 2) { say("Aynı adımı tekrarlıyorum, durdum."); return true }
            if (Safety.check(cmd).action == Action.DENY) { say("Yapılamaz: ${Safety.check(cmd).reason}"); return true }
            say("→ $key".trim())
            val ok = step(cmd)
            if (!ok && Safety.check(cmd).action == Action.CONFIRM) return true
            steps += "$key -> ${if (ok) "tamam" else "olmadı"}"
            if (cmd.verb == "autoswipe") return true
            sleep(if (cmd.verb in setOf("open_app", "open_url", "search", "yt_search")) 1800 else 700)
        }
        say("Adım sınırına ulaştım.")
        return true
    }

    private fun schedule(cmd: Command): Boolean {
        timers.removeAll { !it.isActive }
        if (timers.size >= MAX_TIMERS) { say("Zamanlayıcı sınırına ($MAX_TIMERS) ulaşıldı."); return false }
        val secs = cmd.arg.substringBefore(" ").toLong()
        val rest = cmd.arg.substringAfter(" ")
        val inner = Command(rest.substringBefore(" "), rest.substringAfter(" ", ""))
        timers += scope.launch {
            sleep(secs * 1000)
            if (Safety.check(inner).action != Action.ALLOW) return@launch
            if (inner.verb == "notify") { say(inner.arg); speak(inner.arg); platform.run(inner) } else platform.run(inner)
        }
        say(human(secs) + " sonra yapılacak.")
        return true
    }

    private fun human(s: Long) = when {
        s % 3600 == 0L -> "${s / 3600} saat"
        s % 60 == 0L -> "${s / 60} dakika"
        else -> "$s saniye"
    }
}

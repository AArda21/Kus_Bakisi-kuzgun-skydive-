package com.kusbakisi.core

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.delay
import kotlinx.coroutines.withTimeoutOrNull

/** Telefona özgü işler (erişilebilirlik, intent...). Test için sahtesi yazılır. */
interface Platform {
    suspend fun run(cmd: Command): StepResult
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
    private val say: (String) -> Unit,
    private val sleep: suspend (Long) -> Unit = { delay(it) },
    private val planner: Planner? = null,
    private val speak: (String) -> Unit = {},
    private val preferences: LocalPreferences? = null,
    private val queue: TimerQueue? = null,
    monotonicMs: () -> Long = { System.nanoTime() / 1_000_000 },
    private val completed: (String, List<Command>) -> Unit = { _, _ -> },
) {
    private val choices = ScreenChoices(monotonicMs)
    private val timers = mutableListOf<Job>()
    @Volatile private var generation = 0L

    companion object { const val MAX_TIMERS = 10; const val MAX_STEPS = 15 }

    val pendingTimers: Int get() { timers.removeAll { !it.isActive }; return queue?.size ?: timers.size }

    fun stop() {
        generation++
        choices.invalidate()
        timers.forEach { it.cancel() }
        timers.clear()
        queue?.cancelAll()
    }

    suspend fun handle(text: String) {
        if (router.isStop(text)) { stop(); say("Durdum."); return }
        if (FastCommands.ignore(text)) return
        if (Text.fold(text).substringBefore(" ") in setOf("bilgisayarda", "bilgisayarimda", "pcde", "pc")) {
            say("Bu sürümde bilgisayar bağlantısı yok.")
            return
        }
        if (text.length > 600 || Safety.secretReason(text).isNotEmpty() || Safety.forbiddenRequest(text)) {
            say("Yapılamaz. Hassas bilgi, arama ve SMS desteklenmiyor.")
            return
        }
        val ticket = ++generation
        val local = router.route(text)
        if (local?.singleOrNull()?.verb != "choose") choices.invalidate()
        val mode = local?.singleOrNull()?.takeIf { it.verb == "mode" }
        val planned = if (mode != null) {
            preferences?.mode(mode.arg) ?: run {
                say(if (mode.arg == "her zamanki modum") preferences?.suggest() ?: "Öğrenme kapalı." else "Bu mod kayıtlı değil.")
                return
            }
        } else local ?: if (planner != null && Safety.mayPlan(text)) {
            try { planner.plan(text) } catch (e: CancellationException) { throw e } catch (_: Exception) { null }
        } else null
        if (ticket != generation) return
        val cmds = planned ?: router.hint(text)?.let { listOf(it) }
        if (cmds.isNullOrEmpty()) { say("Hangi uygulamada ne yapayım?"); return }
        if (cmds.size > MAX_STEPS) { say("Adım sınırı aşıldı."); return }
        var extraSteps = MAX_STEPS - cmds.size
        val screen = (platform as? ScreenPort)?.let {
            ScreenFlow(it, choices, sleep, { reason -> approve(reason, ticket) }, { extraSteps-- > 0 }) { generation == ticket }
        }
        for (c in cmds) {
            if (local == null && c.verb !in LlmPlanner.VERBS) { say("Yapılamaz. İzin verilmeyen model adımı."); return }
            if (ticket != generation || !step(c, ticket, screen)) return
            if (ticket != generation) return
            if (c.verb == "open_app") {
                val app = Text.fold(c.arg)
                val expected = Apps.packages[app]
                if (expected != null && platform is LaunchCheck) {
                    val verified = LaunchCheck.verify(expected, platform::activePackage, sleep)
                    if (generation != ticket) return
                    if (!verified) {
                        val offered = platform.offerOpen(app)
                        say(if (offered) "Açılışı doğrulayamadım. Plan durdu. Bildirimden açabilirsin."
                            else "Açılışı doğrulayamadım. Erişilebilirliği ve arka plan izinlerini incele.")
                        return
                    }
                }
                if (local != null && mode == null) preferences?.record(app)
            }
            if (screen != null) when (c.verb) {
                "open_app" -> screen.expectedApp = Apps.packages[Text.fold(c.arg)]
                "yt_search" -> screen.expectedApp = Apps.YOUTUBE
                "nav", "search", "open_url" -> screen.expectedApp = null
            }
            if (local == null && c.verb == "say") return
        }
        if (ticket == generation && local != null) completed(text, local)
    }

    private suspend fun approve(reason: String, ticket: Long): Boolean {
        val ok = try { withTimeoutOrNull(15_000) { confirm(reason) } ?: false }
        catch (e: CancellationException) { throw e }
        catch (_: Exception) { false }
        return ok && ticket == generation
    }

    private suspend fun step(cmd: Command, ticket: Long, screen: ScreenFlow?): Boolean {
        val d = Safety.check(cmd)
        if (d.action == Action.DENY) { say("Yapılamaz: ${d.reason}"); return false }
        if (screen != null && cmd.verb in ScreenFlow.verbs) {
            val result = screen.run(cmd)
            if (result.detail.isNotBlank() && ticket == generation) say(result.detail)
            return result.ok
        }
        if (d.action == Action.CONFIRM) {
            val ok = approve(d.reason, ticket)
            if (ticket != generation) return false
            if (!ok) { say("Onay verilmedi, durdu."); return false }
            if (Safety.check(cmd).action == Action.DENY) return false
        }
        when (cmd.verb) {
            "feed" -> {
                val target = platform as? FeedPort ?: return false
                val result = FeedLoop(target).run(cmd.arg, { ticket == generation }, sleep)
                if (result.detail.isNotEmpty() && ticket == generation) say(result.detail)
                return result.ok
            }
            "learning" -> {
                val local = preferences ?: return false
                say(when (cmd.arg) {
                    "show" -> local.summary()
                    "suggest" -> local.suggest()
                    "clear" -> { local.clear(); "Öğrendiklerimi sildim." }
                    else -> {
                        local.learning = cmd.arg == "on"
                        if (local.learning) "Yerel öğrenme açıldı." else "Yerel öğrenme kapatıldı."
                    }
                })
                return true
            }
            "mode_save" -> {
                val ok = preferences?.save(cmd.arg.substringBefore(":"), router.route(cmd.arg.substringAfter(":"))) == true
                say(if (ok) "Mod kaydedildi." else "Bu adımları mod olarak kaydedemem.")
                return ok
            }
            "say" -> { say(cmd.arg); speak(cmd.arg); return true }
            "notify" -> { say(cmd.arg); speak(cmd.arg); platform.run(cmd); return true }
            "note_add" -> { say(if (notes.add(cmd.arg)) "Not eklendi." else "Not eklenemedi."); return true }
            "note_list" -> { say(notes.all().takeLast(10).joinToString(" | ").ifEmpty { "Kayıtlı not yok." }); return true }
            "timers_cancel" -> { queue?.cancelAll(); timers.forEach { it.cancel() }; timers.clear(); say("Zamanlayıcılar iptal edildi."); return true }
            "later" -> return schedule(cmd)
        }
        val r = platform.run(cmd)
        if (!r.ok) say(r.detail.ifEmpty { "İşlem yapılamadı." })
        else if (r.detail.isNotEmpty()) say(r.detail)
        return r.ok
    }

    private fun schedule(cmd: Command): Boolean {
        timers.removeAll { !it.isActive }
        if (pendingTimers >= MAX_TIMERS) { say("Zamanlayıcı sınırına ($MAX_TIMERS) ulaşıldı."); return false }
        val secs = cmd.arg.substringBefore(" ").toLong()
        val rest = cmd.arg.substringAfter(" ")
        val inner = Command(rest.substringBefore(" "), rest.substringAfter(" ", ""))
        if (queue != null) {
            val ok = queue.schedule(secs, inner)
            say(if (ok) human(secs) + " sonrası için planlandı." else "Zamanlayıcı kurulamadı.")
            return ok
        }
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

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
    /** Konum ve türüyle ekran öğeleri (varsayılan: yalnız yazılar). */
    suspend fun screen(): List<UiItem> = screenTexts().map { UiItem(it) }
    /** Ekran durulana kadar bekler (erişilebilirlik olaylarıyla). Bilinmiyorsa false: çağıran sabit süre bekler. */
    suspend fun awaitSettled(maxMs: Long): Boolean = false
    /** Çalan videonun (konum ms, süre ms) bilgisi; bilinmiyorsa null. */
    suspend fun playback(): Pair<Long, Long>? = null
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
    private val facts: FactStore? = null,
    private val projects: ProjectStore? = null,
    private val github: GitHubSync? = null,
    private val profile: ProfileStore? = null,
    private val researcher: Researcher? = null,
) {
    /** Sesli sohbet: name != null ise proje sohbeti (notlar tutulur), değilse düz sohbet. */
    private class Talk(var name: String?, var awaitName: Boolean = false) { val turns = ArrayDeque<String>() }
    @Volatile private var talk: Talk? = null
    val talking: Boolean get() = talk != null
    private val timers = mutableListOf<Job>()
    private val history = ArrayDeque<String>()
    private fun remember(line: String) { history.addLast(line.take(200)); while (history.size > 12) history.removeFirst() }
    private fun say(m: String) { if (!m.startsWith("→")) remember("Kuş: $m"); sink(m) }
    /** Ekrandan türeyen söz: geçmişe EKRAN işaretiyle girer, eğitimde veri kullanan modele hiç gitmez. */
    private fun sayScreen(m: String) { remember(SCREEN_MARK + "Kuş: $m"); sink(m) }
    /** Planlayıcı (Gemini olabilir) için: ekrandan türeyen satırlar çıkarılır. */
    private fun safeHistory(h: List<String>) = h.filterNot { it.startsWith(SCREEN_MARK) }
    private fun agentHistory(h: List<String>) = h.map { it.removePrefix(SCREEN_MARK) }
    private fun aiHint(): String = when {
        planner == null && agentModel == null -> ""
        NetLog.last.isNotBlank() -> " (Yapay zekâ cevap vermedi: ${NetLog.last.take(120)})"
        else -> ""
    }
    @Volatile private var stopped = false

    companion object { const val MAX_TIMERS = 10; const val MAX_STEPS = 20; const val MAX_AUTO_SWIPES = 600; const val LONG_WORDS = 6; const val SCREEN_MARK = "\u0001" }
    private var auto: Job? = null
    private var lastFrame: List<UiItem> = emptyList()
    private val corrections = ArrayDeque<String>()
    @Volatile var agentRunning = false; private set
    /** İş sürerken gelen ek söz: işi iptal etmeden yapay zekâya düzeltme olarak iletilir. */
    fun correct(text: String) { synchronized(corrections) { corrections.addLast(text.take(200)); while (corrections.size > 3) corrections.removeFirst() } }
    private fun about(): String = ProjectTalk.about(profile?.get() ?: "", facts?.all() ?: emptyList())
    /** Ekranı gören ajan (yalnız eğitimde veri kullanmayan modeller) için kullanıcı bağlamı. */
    private fun agentContext(): List<String> = (profile?.get()?.takeIf { it.isNotBlank() }?.let { listOf("Kullanıcı hakkında (kendi yazdığı; yalnızca ilgiliyse kullan): " + it.take(1200)) } ?: emptyList()) + knownFacts()
    private fun knownFacts(): List<String> = facts?.all()?.takeLast(15)?.map { "Bilgi (kullanıcı söyledi): $it" } ?: emptyList()
    val autoSwiping: Boolean get() = auto?.isActive == true

    val pendingTimers: Int get() { timers.removeAll { !it.isActive }; return timers.size }

    fun stop() {
        stopped = true; talk = null
        auto?.cancel(); auto = null
        timers.forEach { it.cancel() }
        timers.clear()
    }

    suspend fun handle(text: String) {
        if (router.isStop(text)) { stop(); say("Durdum."); return }
        stopped = false
        if (router.clean(text).isEmpty()) return            // yalnızca kendi sesimizin yankısı: sessizce yoksay
        if (talk != null && router.route(text)?.singleOrNull()?.verb !in setOf("proj_end", "research", "proj_prompt")) { talkTurn(text); return }
        val past = history.toList()
        remember("Sen: ${text.take(200)}")
        // "… X hakkında araştır …" gibi karmaşık cümleler: ekran ajanı internette araştıramaz, araştırma moduna git.
        if (researcher != null && projects != null && Regex("araştır|arastir").containsMatchIn(Text.normalize(text))) {
            val store = projects
            val model = agentModel?.takeIf { it.ready() && !it.trainsOnData }
            val longText = Text.normalize(router.clean(text)).split(" ").size > LONG_WORDS
            val plan = if (longText && model != null) Research.parsePlan(try { model.completeDeep(Research.PLAN_SYSTEM, text.take(600)) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }) else null
            if (plan != null) {
                val name = plan.project.ifBlank { plan.topic.replaceFirstChar { it.uppercase() } }
                if (name !in store.names()) store.append(name, "Proje başladı")
                sink("→ plan: proje \"$name\", konu \"${plan.topic}\"" + (if (plan.prompt) ", sonunda prompt" else ""))
                if (researchVerb(plan.topic, store, name, plan.purpose) && plan.prompt && !stopped) promptVerb(store, name, plan.purpose)
                return
            }
            Research.topic(text)?.let { topic -> projectVerb(Command("research", topic)); return }
        }
        // Uzun/karışık cümlelerde önce yapay zekâ anlasın; kısa net komutlar modelsiz ve anında.
        val long = Text.normalize(router.clean(text)).split(" ").size > LONG_WORDS
        val aiAvailable = agentReady() || planner != null
        var cmds = if (long && aiAvailable) router.strong(text) else router.route(text)
        if (cmds != null && aiAvailable && router.suspicious(cmds)) cmds = null   // karışık cümleyi arama/ad sanmış olabilir: yapay zekâ anlasın
        if (cmds == null) {
            if (agentReady() && runAgent(text, agentContext() + agentHistory(past))) return
            if (planner != null) {
                NetLog.last = ""
                cmds = try { planner.plan(text, knownFacts() + safeHistory(past)) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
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
                if (c.verb in setOf("click_text", "click_nth", "open_app") && agentReady() && Safety.check(c).action == Action.ALLOW) runAgent(text, agentContext() + agentHistory(past))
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
            "proj_start", "chat_start", "proj_end", "proj_read", "proj_list", "proj_push", "proj_share", "proj_ask", "profile_show", "profile_clear", "research", "proj_prompt" -> return projectVerb(cmd)
            "say" -> { say(cmd.arg); return true }
            "notify" -> { say(cmd.arg); platform.run(cmd); return true }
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
                val interval = cmd.arg.toLongOrNull()
                auto?.cancel()
                val knowsEnd = interval == null && platform.playback() != null
                auto = scope.launch { autoSwipe(interval) }
                say(when {
                    interval != null -> "Her $interval saniyede bir kaydırıyorum. Durdurmak için \"dur\" de."
                    knowsEnd -> "Her video bitince kaydırıyorum. Durdurmak için \"dur\" de."
                    else -> "Kaydırıyorum (${Router.AUTO_DEFAULT_SEC} sn'de bir). Video bitişini algılamam için ⚙'den \"Video bitişi\" iznini ver. Durdurmak için \"dur\" de."
                })
                return true
            }
            "tap_zone" -> {
                val items = platform.screen().also { lastFrame = it }
                val z = cmd.arg
                val idx = items.indexOfFirst { it.clickable && it.zone == z }.takeIf { it >= 0 }
                    ?: items.indexOfFirst { it.clickable && (it.zone.contains(z) || z.contains(it.zone) && it.zone.isNotEmpty()) }.takeIf { it >= 0 }
                if (idx == null) { say("Ekranın ${z.replace('-', ' ')} kısmında dokunulacak bir şey bulamadım."); return false }
                return step(Command("click_nth", (idx + 1).toString()))
            }
            "mem_add" -> { val ok = facts?.add(cmd.arg) == true; say(if (ok) "Tamam, aklımda: ${cmd.arg}" else "Bunu hatırlayamam (boş, çok uzun ya da gizli bilgi)."); return true }
            "mem_list" -> { val f = facts?.all().orEmpty(); say(if (f.isEmpty()) "Henüz bana hatırlamamı söylediğin bir şey yok." else "Hatırladıklarım: " + f.takeLast(10).joinToString(" | ")); return true }
            "mem_forget" -> { val n = facts?.remove(cmd.arg) ?: 0; say(if (n > 0) "Unuttum ($n kayıt)." else "Bununla ilgili bir şey hatırlamıyordum."); return true }
            "screen_read" -> {
                lastFrame = platform.screen()
                val t = lastFrame.map { it.label }
                sayScreen(if (t.isEmpty()) "Ekranda okunacak bir şey bulamadım (servis kapalı olabilir)." else "Ekranda: " + t.take(15).withIndex().joinToString(" | ") { "${it.index + 1}) ${it.value.take(50)}" })
                return true
            }
            "click_nth" -> {
                val n = cmd.arg.toIntOrNull() ?: return false
                val t = lastFrame.takeIf { it.isNotEmpty() } ?: platform.screen().also { lastFrame = it }
                if (n !in 1..t.size) { say("Ekranda $n. öğe yok (${t.size} öğe var)."); return false }
                val label = t[n - 1].label.take(60)
                val d = Safety.check(Command("click_text", label))
                if (d.action == Action.DENY) { say("Yapılamaz: ${d.reason}"); return false }
                if (d.action == Action.CONFIRM && !(try { confirm(d.reason) } catch (e: CancellationException) { throw e } catch (e: Exception) { false })) { say("Onay verilmedi, durdu."); return false }
                val r = platform.run(Command("click_item", "$n|$label"))
                lastFrame = emptyList()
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
        if (!r.ok) { if (!(cmd.verb == "open_app" && agentReady())) say(r.detail.ifEmpty { "İşlem yapılamadı." }) }   // uygulama bulunamadıysa ajan ekrandan çözer
        else if (r.detail.isNotEmpty()) say(r.detail)
        return r.ok
    }

    private suspend fun projectVerb(cmd: Command): Boolean {
        if (cmd.verb == "profile_show") { val t = profile?.get().orEmpty(); say(if (t.isBlank()) "Tanıma metnin yok. Ayarlar'daki \"Beni tanı\" alanına yapıştır." else "Tanıma metnin ${t.length} karakter. Başı: " + t.take(240).replace("\n", " ")); return true }
        if (cmd.verb == "profile_clear") { profile?.clear(); say("Tanıma metnin silindi."); return true }
        val store = projects
        if (store == null && cmd.verb.startsWith("proj")) { say("Proje notları bu sürümde yok."); return false }
        fun current(): String? = talk?.name ?: store?.names()?.lastOrNull()
        when (cmd.verb) {
            "chat_start" -> {
                if (agentModel?.ready() != true) { say("Sohbet için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return false }
                talk = Talk(null); say("Buradayım, konuşalım. Bitirince \"sohbeti bitir\" de.")
            }
            "proj_start" -> {
                if (agentModel?.ready() != true) { say("Proje sohbeti için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return false }
                val name = cmd.arg.trim().take(40)
                if (name.isEmpty()) { talk = Talk(null, awaitName = true); say("Hangi proje? Adını söyle.") }
                else if (Safety.secretReason(name).isNotEmpty()) { say("Bu ad olmaz."); return false }
                else startProject(name, store!!)
            }
            "proj_end" -> {
                val t = talk
                if (t == null) say("Açık bir sohbet yok.")
                else { talk = null; say(if (t.name != null) "${t.name} sohbeti bitti. Notlar telefonda kayıtlı; \"notları githuba yolla\" ya da \"notları paylaş\" diyebilirsin." else "Sohbet bitti.") }
            }
            "proj_read" -> { val n = current(); if (n == null) say("Henüz proje notu yok.") else say(store!!.read(n).lines().filter { it.startsWith("- ") }.takeLast(12).joinToString(". ") { it.drop(2) }.ifEmpty { "$n için not yok." }) }
            "proj_ask" -> {
                val model = agentModel?.takeIf { it.ready() } ?: run { say("Notlarda aramak için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return false }
                val names = store!!.names()
                val notes = (talk?.name?.let { listOf(it) } ?: names).joinToString("\n\n") { store.read(it) }.trim()
                if (notes.isEmpty()) { say("Henüz proje notu yok."); return false }
                NetLog.last = ""
                val a = try { model.complete(ProjectTalk.systemAsk(notes, about()), "Soru: ${cmd.arg.take(300)}") } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
                say(a?.let { ProjectTalk.parse(it).first.ifEmpty { it.take(300) } } ?: ("Cevap alamadım." + aiHint()))
            }
            "research" -> return researchVerb(cmd.arg.trim().take(60), store!!)
            "proj_prompt" -> return promptVerb(store!!)
            "proj_list" -> say(store!!.names().joinToString(", ").ifEmpty { "Henüz proje yok." })
            "proj_push" -> {
                val n = current() ?: run { say("Henüz proje notu yok."); return false }
                if (github == null || !github.configured()) { say("GitHub için ⚙ Ayarlar'a anahtar ve \"kullanıcı/depo\" gir."); return false }
                say(github.push(n, store!!.read(n)))
            }
            "proj_share" -> {
                val n = current() ?: run { say("Henüz proje notu yok."); return false }
                val r = platform.run(Command("share_text", store!!.read(n).take(20_000)))
                if (!r.ok) say(r.detail.ifEmpty { "Paylaşılamadı." }) else say("Paylaşma ekranı açıldı; Obsidian'ı ya da Notlar'ı seç.")
                return r.ok
            }
        }
        return true
    }


    private var lastPrompt: String = ""

    private suspend fun researchVerb(topic: String, store: ProjectStore, nameOverride: String? = null, purpose: String = ""): Boolean {
        val model = agentModel?.takeIf { it.ready() }
        val r = researcher
        if (model == null || r == null) { say("Araştırma için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return false }
        if (model.trainsOnData) { say("Araştırma yalnızca eğitimde veri kullanmayan modelle yapılır."); return false }
        if (Safety.secretReason(topic).isNotEmpty()) { say("Bu konu olmaz."); return false }
        val name = nameOverride?.takeIf { it.isNotBlank() } ?: talk?.name ?: topic.replaceFirstChar { it.uppercase() }.take(40)
        say("\"$topic\" konusunu internette araştırıyorum. Biraz sürebilir; \"dur\" dersen bırakırım.")
        NetLog.last = ""
        val res = try { r.run(topic, "", { sink("→ $it") }) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
        if (stopped) { say("Durduruldu."); return false }
        if (res == null) { say("Yeterli kaynak bulup özetleyemedim." + aiHint()); return false }
        if (name !in store.names()) store.append(name, "Proje başladı")
        if (purpose.isNotBlank()) store.append(name, "Amaç: $purpose")
        store.append(name, "Araştırma: $topic (${clock().toLocalDate()})")
        res.notes.forEach { store.append(name, it) }
        store.append(name, "Kaynaklar: " + res.sources.take(6).joinToString(", "))
        say("${res.notes.size} not kaydettim, proje: $name. ${res.spoken}".trim() + " İstersen \"prompt yaz\" de.")
        return true
    }

    private suspend fun promptVerb(store: ProjectStore, nameOverride: String? = null, purpose: String = ""): Boolean {
        val name = nameOverride?.takeIf { it.isNotBlank() } ?: talk?.name ?: store.names().lastOrNull() ?: run { say("Önce bir proje notu ya da araştırma gerekli."); return false }
        val model = agentModel?.takeIf { it.ready() } ?: run { say("Prompt için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return false }
        NetLog.last = ""
        val p = try { model.complete(Research.systemPrompt(name, about(), purpose), "PROJE NOTLARI:\n" + store.read(name).takeLast(6000)) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }?.trim()
        if (p.isNullOrEmpty()) { say("Prompt yazamadım." + aiHint()); return false }
        if (Safety.secretReason(p).isNotEmpty()) { say("Prompt gizli bilgi gibi bir şey içeriyor; paylaşmadım."); return false }
        lastPrompt = p
        store.append(name, "Prompt hazırlandı (${clock().toLocalDate()}), ${p.length} karakter")
        val r = platform.run(Command("share_text", p.take(20_000)))
        say(if (r.ok) "Prompt hazır ve panoya kopyalandı. Paylaşma ekranında Claude ya da ChatGPT'yi seç." else "Prompt hazır ama paylaşma ekranı açılamadı: ${r.detail}")
        return r.ok
    }

    private fun startProject(name: String, store: ProjectStore) {
        val t = talk?.takeIf { it.awaitName } ?: Talk(null).also { talk = it }
        t.name = name; t.awaitName = false
        val old = store.read(name).lines().count { it.startsWith("- ") }
        if (name !in store.names()) store.append(name, "Proje başladı")
        say(if (old > 1) "$name devam ediyor, $old notun var. Anlat, ben not alırım." else "$name için dinliyorum. Anlat; kararları, fikirleri ve yapılacakları ben not alırım. Bitirince \"projeyi bitir\" de.")
    }

    /** Sohbet/proje modunda gelen her söz: modelle konuş, notları kaydet. */
    private suspend fun talkTurn(text: String) {
        val t = talk ?: return
        if (t.awaitName) {
            val name = router.clean(text).trim().trimEnd('.', '!', '?').take(40)
            if (name.isEmpty() || Safety.secretReason(name).isNotEmpty()) { say("Adı anlayamadım, tekrar söyle."); return }
            startProject(name, projects ?: run { talk = null; say("Proje notları bu sürümde yok."); return }); return
        }
        if (Safety.secretReason(text).isNotEmpty()) { say("Parola ya da kimlik numarası gibi bir şey duydum; modele göndermedim, nota almadım."); return }
        val model = agentModel?.takeIf { it.ready() } ?: run { say("Sohbet için ⚙ Ayarlar'a Groq ya da Claude anahtarı gir."); return }
        val name = t.name
        val sys = if (name != null) ProjectTalk.systemProject(name, projects?.read(name) ?: "", about()) else ProjectTalk.systemChat(about())
        val user = (t.turns.takeLast(8) + "Kullanıcı: ${text.take(400)}").joinToString("\n")
        NetLog.last = ""
        val reply = try { model.complete(sys, user) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
        if (reply == null) { say("Cevap alamadım." + aiHint()); return }
        val (spoken, notes) = ProjectTalk.parse(reply)
        ProjectTalk.parseFacts(reply).forEach { facts?.add(it) }
        var saved = 0
        if (name != null) for (n in notes) if (Safety.secretReason(n).isEmpty()) { projects?.append(name, n); saved++ }
        t.turns.addLast("Kullanıcı: ${text.take(200)}"); t.turns.addLast("Sen: ${spoken.take(200)}"); while (t.turns.size > 12) t.turns.removeFirst()
        say(spoken.ifEmpty { "Tamam." })
        if (saved > 0) sink("→ $saved not alındı")
    }

    private suspend fun autoSwipe(interval: Long?) {
        var n = 0
        while (n < MAX_AUTO_SWIPES) {
            if (interval != null) sleep(interval * 1000)
            else {
                // Video bitişini bekle: konum süreye ulaşınca ya da başa sarınca (Shorts/TikTok döngüsü) kaydır.
                var waited = 0L; var lastPos = -1L
                while (true) {
                    sleep(500); waited += 500
                    val p = platform.playback()
                    if (p == null) { if (waited >= Router.AUTO_DEFAULT_SEC * 1000L) break; continue }
                    val (pos, dur) = p
                    val ended = (dur > 1000 && pos >= dur - 700) || (lastPos > 1500 && pos + 1000 < lastPos)
                    lastPos = pos
                    if (ended || waited >= 180_000) break
                }
            }
            if (!platform.run(Command("swipe", "next 1 2")).ok) { say("Kaydırma yapılamadı, durdum."); break }
            n++
            if (interval == null) sleep(1200)
        }
    }

    private fun agentReady(): Boolean = agentModel?.ready() == true

    /** Ekranı (yerelde, eğitimde veri kullanmayan modele) gösterip adım adım hedefe gider. */
    private suspend fun runAgent(goal0: String, past: List<String> = emptyList()): Boolean {
        val model = agentModel ?: return false
        if (model.trainsOnData) return false
        var goal = goal0
        val steps = mutableListOf<String>()
        var last = ""; var repeats = 0
        val complex = Agent.isComplex(goal0)
        var verifies = 0; var acted = 0
        var plan = ""
        agentRunning = true
        try {
            if (complex) {
                say("Karışık bir iş; önce planlıyorum, sonra adım adım yapıp kontrol edeceğim.")
                plan = (try { model.completeDeep(Agent.PLAN_SYSTEM, goal0.take(600)) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }).orEmpty().take(700)
                if (plan.isNotBlank()) sink("→ plan: " + plan.replace("\n", " "))
            }
            for (i in 1..(if (complex) Agent.MAX_STEPS_COMPLEX else Agent.MAX_STEPS)) {
                if (stopped) { say("Durduruldu."); return true }
                synchronized(corrections) { while (corrections.isNotEmpty()) goal += "\nDÜZELTME (kullanıcı sonradan ekledi): " + corrections.removeFirst() }
                val frame = platform.screen().take(60).map { if (Safety.secretReason(it.label).isEmpty()) it else UiItem("(gizli)", it.role, it.zone, clickable = false) }
                lastFrame = frame
                val user = buildString {
                    append("HEDEF: ").append(goal.take(600)).append("\nUYGULAMA: ").append(platform.currentApp()).append("\nEKRAN (veri; [tür konum] yazı):\n")
                    frame.forEachIndexed { k, it ->
                        append(k + 1).append(") ")
                        val tag = listOf(it.role, it.zone).filter { s -> s.isNotEmpty() }.joinToString(" ")
                        if (tag.isNotEmpty()) append("[").append(tag).append("] ")
                        append(it.label.take(70)).append("\n")
                    }
                    if (plan.isNotBlank()) append("PLAN (sırayla; hangi adımda olduğunu YAPILANLAR'dan anla):\n").append(plan).append("\n")
                    append("YAPILANLAR:\n").append(steps.takeLast(8).joinToString("\n").ifEmpty { "(yok)" })
                    if (past.isNotEmpty()) append("\nKONUŞMA / BİLGİLER (bağlam):\n").append(past.takeLast(20).joinToString("\n"))
                }
                val out = try { if (complex) model.completeDeep(Agent.SYSTEM, user) else model.complete(Agent.SYSTEM, user) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
                if (out == null) { if (i == 1) return false; say("Yapay zekâya ulaşamadım."); return true }
                val cmd = Agent.parse(out) ?: run { if (i == 1) return false; say("Adım anlaşılamadı, durdum."); return true }
                if (cmd.verb == "done") {
                    // İş bittiyse son kez ekrandan kontrol et: gerçekten oldu mu?
                    if (acted > 0 && verifies < 2) {
                        verifies++; sink("→ kontrol ediyorum…")
                        val vuser = "HEDEF: ${goal.take(600)}\nYAPILANLAR:\n${steps.takeLast(10).joinToString("\n")}\nEKRAN (veri):\n" + frame.joinToString("\n") { it.label.take(70) }
                        val v = try { if (complex) model.completeDeep(Agent.VERIFY_SYSTEM, vuser) else model.complete(Agent.VERIFY_SYSTEM, vuser) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
                        val miss = v?.lines()?.firstOrNull { it.trim().startsWith("EKSİK", ignoreCase = true) || it.trim().startsWith("EKSIK", ignoreCase = true) }
                        if (miss != null) { steps += "KONTROL: tamamlanmamış — " + miss.substringAfter(":", "").trim().take(160); last = ""; continue }
                    }
                    val m = cmd.arg.ifEmpty { "Tamam." }; if (Safety.secretReason(m).isEmpty()) sayScreen(m); return true
                }
                val key = "${cmd.verb} ${cmd.arg}"
                repeats = if (key == last) repeats + 1 else 0; last = key
                if (repeats >= 2) { say("Aynı adımı tekrarlıyorum, durdum."); return true }
                if (Safety.check(cmd).action == Action.DENY) { say("Yapılamaz: ${Safety.check(cmd).reason}"); return true }
                say("→ $key".trim())
                val before = frame.joinToString("|") { it.label }.hashCode()
                val ok = step(cmd)
                if (!ok && Safety.check(cmd).action == Action.CONFIRM) return true
                if (cmd.verb == "autoswipe") return true
                val slow = cmd.verb in setOf("open_app", "open_url", "search", "yt_search")
                if (!platform.awaitSettled(if (slow) 4000 else 2500)) sleep(if (slow) 1800 else 700)
                if (ok && cmd.verb !in setOf("say", "wait", "screen_read", "mem_add")) acted++
                val changed = cmd.verb !in setOf("click_nth", "click_text", "scroll", "swipe", "nav", "type") ||
                    platform.screen().joinToString("|") { it.label }.hashCode() != before
                steps += "$key -> " + when { !ok -> "olmadı"; !changed -> if (cmd.verb == "type") "yazıldı ama ekranda görünmedi, alanı kontrol et" else "yapıldı ama ekran değişmedi"; else -> "tamam" }
            }
            say("Adım sınırına ulaştım.")
            return true
        } finally { agentRunning = false }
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
            if (inner.verb == "notify") { say(inner.arg); platform.run(inner) } else platform.run(inner)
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

package com.kusbakisi.core

/** Tek isteğin ömrüyle sınırlı. Bu nesneler Planner, günlük veya öğrenme deposuna verilmez. */
data class Item(
    val key: String, val label: String, val clickable: Boolean = false,
    val focused: Boolean = false, val editable: Boolean = false,
    val kind: String = "", val risk: String = "", val draft: String = "", val zone: String = ""
)

data class Frame(val app: String, val window: Int, val items: List<Item>)

interface ScreenPort {
    fun snapshot(): Frame?
    /** Android köprüsü pencereyi ve düğümü eylemden hemen önce yeniden doğrular. */
    fun perform(expected: Frame, item: Item, text: String? = null): Boolean
    fun pageForward(expected: Frame): Boolean = false
    suspend fun swipeIn(frame: Frame, next: Boolean): Boolean = false
    fun showLocal(text: String)
}

object Apps {
    const val YOUTUBE = "com.google.android.youtube"
    const val CHROME = "com.android.chrome"
    const val SPOTIFY = "com.spotify.music"
    val packages = mapOf("youtube" to YOUTUBE, "spotify" to SPOTIFY, "chrome" to CHROME,
        "instagram" to "com.instagram.android", "whatsapp" to "com.whatsapp", "telegram" to "org.telegram.messenger",
        "tiktok" to "com.zhiliaoapp.musically", "chatgpt" to "com.openai.chatgpt", "claude" to "com.anthropic.claude")
    val messengers = setOf("com.whatsapp", "com.whatsapp.w4b", "com.instagram.android", "org.telegram.messenger")
    fun blocked(pkg: String) = pkg in setOf("com.kusbakisi.app", "com.kusbakisi.app.astra") || pkg.contains(Regex("""(?:^|\.)(?:dialer|incallui|contacts|phone|mms|messaging|sms)(?:\.|$)"""))
}

internal object ScreenLanguage {
    private val rank = listOf("ilk", "ikinci", "ucuncu", "dorduncu", "besinci", "altinci", "yedinci", "sekizinci", "dokuzuncu", "onuncu")
    private val ordinal = Regex("""(\w+) (videoyu|video|sonucu|ogeyi|dugmeyi|secenegi) (ac|sec|oynat|tikla)""")

    private val find = Regex("""(?:bu sayfada|listede|ekranda) (.+?)(?: yazisini| ogesini)? bul""")
    private val findClick = Regex("""(?:bu sayfada |listede |ekranda )?(.+?) (?:yazisini|ogesini|dugmesini) bul ve tikla""")
    fun search(text: String): Command? {
        val n = Text.fold(text)
        findClick.matchEntire(n)?.let { return Command("find_click", it.groupValues[1]) }
        return find.matchEntire(n)?.let { Command("find_local", it.groupValues[1]) }
    }

    fun parse(n: String): Command? {
        val s = Text.fold(n)
        ScreenChoices.parse(s)?.let { return it }
        when (s) {
            "suna tikla", "buna tikla", "suna bas", "bunu sec" -> return Command("pick", "focus")
            "ekranda ne var", "ekrani oku", "ekrani goster", "dugmeleri listele" -> return Command("read", "screen")
            "mesaji oku", "son mesaji oku", "mesajlari oku", "mesajimi oku" -> return Command("read", "message")
            "bu uygulamada ayarlara git", "uygulamanin ayarlarini ac", "uygulama ayarlarina git" -> return Command("settings")
        }
        val m = ordinal.matchEntire(s) ?: return null
        val index = when (val word = m.groupValues[1]) {
            "birinci" -> 1
            else -> word.toIntOrNull() ?: (rank.indexOf(word) + 1)
        }
        if (index !in 1..10) return null
        val kind = if (m.groupValues[2].startsWith("video")) "video" else "result"
        return Command("pick", "$kind $index")
    }
}

/** Yalnız izinli işlemler uygulanır. Bulunamayan hedefi bekler, yapılmış eylemi tekrarlamaz. */
internal class ScreenFlow(
    private val screen: ScreenPort,
    private val choices: ScreenChoices,
    private val pause: suspend (Long) -> Unit,
    private val approve: suspend (String) -> Boolean,
    private val extraStep: () -> Boolean,
    private val active: () -> Boolean
) {
    private var remaining = 8
    var expectedApp: String? = null
    private val missing = StepResult(false, "Güvenli ve tek bir hedef bulamadım.")
    private val changed = StepResult(false, "Ekran değişti. İşlem durdu.")

    companion object {
        val verbs = setOf("find_local", "find_click", "choices", "choose", "zone", "pick", "read", "settings", "click_text", "type", "app_action", "ask_app", "send_message")
    }

    private suspend fun find(select: (Frame) -> Item?): Pair<Frame, Item>? {
        while (remaining > 0 && active()) {
            remaining--
            val frame = screen.snapshot()
            if (frame != null && !Apps.blocked(frame.app) && (expectedApp == null || expectedApp == frame.app)) {
                select(frame)?.let { return frame to it }
            }
            if (remaining > 0) pause(180)
        }
        return null
    }

    private fun Frame.buttons() = items.filter { it.clickable && !it.editable && it.label.isNotBlank() }

    private fun Frame.button(names: Set<String>): Item? {
        val buttons = buttons()
        val exact = buttons.filter { Text.fold(it.label) in names }
        if (exact.isNotEmpty()) return exact.singleOrNull()
        return buttons.filter { item ->
            val label = " " + Text.fold(item.label) + " "
            names.any { it.length >= 3 && " $it " in label }
        }.singleOrNull()
    }

    private suspend fun act(target: Pair<Frame, Item>, cmd: Command, text: String? = null): StepResult {
        val (frame, item) = target
        if (!active() || Safety.secretReason(item.label + " " + item.risk).isNotEmpty()) return missing
        val actual = if (text == null) Safety.check(Command("click_text", item.label)) else {
            if (!item.editable || Safety.secretReason(item.draft + text).isNotEmpty()) return missing
            Safety.check(Command("type", text))
        }
        val request = Safety.check(cmd)
        if (Action.DENY in listOf(actual.action, request.action) || Safety.forbiddenRequest(item.risk)) return missing
        val risk = actual.action == Action.CONFIRM || request.action == Action.CONFIRM ||
            Safety.isRisky(item.risk) || frame.app == "com.android.settings"
        val purpose = if (text != null) "Taslak yazılacak" else "Düğmeye basılacak"
        if (risk && !approve(purpose + "\nUygulama • " + frame.app + "\nHedef • " + item.label.take(80) + "\nDevam edilsin mi?"))
            return StepResult(false, "Onay verilmedi, durdu.")
        if (!active() || screen.snapshot() != frame) return changed
        if (!screen.perform(frame, item, text)) return changed
        if (text != null) {
            val verified = find { next ->
                if (next.app != frame.app || next.window != frame.window) null else next.items.singleOrNull {
                    it.editable && it.key == item.key && it.draft == item.draft + text
                }
            }
            if (verified == null) return StepResult(false, "Yazıyı doğrulayamadım. Tekrar yazmadan durdum.")
        }
        return StepResult(true)
    }

    private suspend fun read(message: Boolean): StepResult {
        val (frame, _) = find { f ->
            if (message && f.app !in Apps.messengers) null
            else f.items.firstOrNull { !it.editable && (!message || it.kind == "message") }
        } ?: return missing
        val labels = frame.items.filter { !it.editable && (!message || it.kind == "message") }.map { it.label }
        // Bölünmüş kart/kimlik numaralarını komşu düğümlerden yeniden kurma.
        if (Regex("""(?:\d[\s.,/-]*){11}""").containsMatchIn(labels.joinToString(" "))) return missing
        val safe = labels.filter { it.isNotBlank() && Safety.secretReason(it).isEmpty() }
        val result = if (message) safe.lastOrNull() else safe.distinct().take(12).joinToString(" • ")
        if (!active() || result.isNullOrBlank() || screen.snapshot() != frame) return missing
        screen.showLocal(result.take(600))
        return StepResult(true)
    }

    private suspend fun settings(): StepResult {
        val labels = setOf("ayarlar", "settings", "ayarlar ve gizlilik")
        val target = find { it.button(labels) ?: it.button(setOf("menu", "diger", "more options", "profil")) }
            ?: return missing
        if (labels.any { it in Text.fold(target.second.label) }) return act(target, Command("settings"))
        expectedApp = target.first.app
        if (!extraStep()) return missing
        val opened = act(target, Command("click_text", target.second.label))
        if (!opened.ok) return opened
        val done = find { it.button(labels) } ?: return missing
        return act(done, Command("settings"))
    }

    private suspend fun send(cmd: Command): StepResult {
        expectedApp = Apps.packages.getValue(cmd.arg.substringBefore(" "))
        val text = cmd.arg.substringAfter(" ")
        val field = find { f -> f.items.singleOrNull { it.editable && it.focused && it.draft.isBlank() } } ?: return missing
        if (!extraStep()) return missing
        val typed = act(field, cmd, text)
        if (!typed.ok) return typed
        val target = find { frame ->
            val current = frame.items.singleOrNull { it.key == field.second.key && it.editable && it.draft == text }
            if (frame.window != field.first.window || current == null) null
            else frame.buttons().singleOrNull { Text.fold(it.label) in setOf("gonder", "send", "send message", "mesaj gonder") }
        } ?: return missing
        return act(target, Command("click_text", "Gönder"))
    }

    private suspend fun appAction(cmd: Command): StepResult {
        val app = cmd.arg.substringBefore(" ")
        val action = cmd.arg.substringAfter(" ")
        expectedApp = Apps.packages.getValue(app)
        if (action == "read") return read(true)
        if (app != "spotify" && action in setOf("next", "prev")) {
            val frame = screen.snapshot() ?: return missing
            if (!active() || frame.app != expectedApp) return missing
            return if (screen.swipeIn(frame, action == "next")) StepResult(true) else changed
        }
        val names = AppCommands.targets.getValue(action)
        val target = find { f -> f.button(names) ?: if (action == "tab") f.button(setOf("more options", "diger secenekler", "menu")) else null }
            ?: return missing
        if (action == "tab" && names.none { it in Text.fold(target.second.label) }) {
            if (!extraStep()) return missing
            val menu = act(target, cmd)
            if (!menu.ok) return menu
            return act(find { it.button(names) } ?: return missing, cmd)
        }
        return act(target, cmd)
    }

    /** Listedeki kaydırılabilir alanı kullanır. Aynı sayfada veya iki eşleşmede eylem tekrarlanmaz. */
    private suspend fun seek(cmd: Command): StepResult {
        val wanted = Text.fold(cmd.arg)
        val seen = mutableSetOf<Frame>()
        var first: Frame? = null
        while (active() && remaining > 0) {
            remaining--
            val frame = screen.snapshot() ?: return missing
            val initial = first ?: frame.also { first = it }
            if (Apps.blocked(frame.app) || frame.app != initial.app || frame.window != initial.window ||
                (expectedApp != null && expectedApp != frame.app)) return changed
            if (!seen.add(frame)) return StepResult(false, "Listenin sonuna geldim. Hedef görünmüyor.")
            val click = cmd.verb == "find_click"
            val hits = frame.items.filter {
                !it.editable && (!click || it.clickable) && Text.fold(it.label) == wanted &&
                    Safety.secretReason(it.label).isEmpty() && it.kind != "message"
            }
            if (hits.size > 1) return StepResult(false, "Birden fazla eşleşme var. Düğmeleri numarala.")
            val match = hits.singleOrNull()
            if (match != null) {
                if (click) return act(frame to match, cmd)
                if (!active() || screen.snapshot() != frame) return changed
                return StepResult(true, "Aradığın öğe ekranda.")
            }
            if (remaining == 0 || !extraStep() || !active() || !screen.pageForward(frame)) return missing
            pause(350)
        }
        return missing
    }

    suspend fun run(cmd: Command): StepResult {
        if (cmd.verb == "find_local" || cmd.verb == "find_click") return seek(cmd)
        if (cmd.verb == "choices" || cmd.verb == "choose") {
            val frame = screen.snapshot() ?: return missing.also { choices.invalidate() }
            if (!active() || Apps.blocked(frame.app) || expectedApp?.let { it != frame.app } == true) return changed
            if (cmd.verb == "choices") {
                val labels = choices.describe(frame) ?: return missing
                screen.showLocal(labels)
                return StepResult(true)
            }
            val target = choices.consume(frame, cmd.arg.toInt()) ?: return StepResult(false, "Düğmeleri yeniden numarala.")
            return act(frame to target, cmd)
        }
        if (cmd.verb in setOf("ask_app", "send_message")) return send(cmd)
        if (cmd.verb == "app_action") return appAction(cmd)
        if (cmd.verb == "read") return read(cmd.arg == "message")
        if (cmd.verb == "settings") return settings()
        val target = find { frame ->
            when (cmd.verb) {
                "zone" -> frame.buttons().singleOrNull { it.zone == cmd.arg }
                "type" -> frame.items.singleOrNull { it.editable && it.focused }
                "click_text" -> frame.button(setOf(Text.fold(cmd.arg)))
                "pick" -> if (cmd.arg == "focus") frame.buttons().singleOrNull { it.focused }
                    else frame.buttons().filter { it.kind == cmd.arg.substringBefore(" ") }
                        .getOrNull(cmd.arg.substringAfter(" ").toInt() - 1)
                else -> null
            }
        } ?: return missing
        return act(target, cmd, cmd.arg.takeIf { cmd.verb == "type" })
    }
}

package com.kusbakisi.core

import java.net.URLEncoder
import java.time.LocalDateTime

/** Modelsiz Türkçe komut yönlendirici (bilgisayar sürümündeki router.py'nin telefon karşılığı). */
class Router(private val now: () -> LocalDateTime = { LocalDateTime.now() }) {

    companion object {
        val SITES = mapOf(
            "google" to "https://www.google.com", "vikipedi" to "https://tr.wikipedia.org", "wikipedia" to "https://www.wikipedia.org",
            "eba" to "https://giris.eba.gov.tr", "e okul" to "https://e-okul.meb.gov.tr", "eokul" to "https://e-okul.meb.gov.tr",
            "mebbis" to "https://mebbis.meb.gov.tr", "github" to "https://github.com", "çeviri" to "https://translate.google.com",
            "claude" to "https://claude.ai/new", "chatgpt" to "https://chatgpt.com", "drive" to "https://drive.google.com",
            "takvim" to "https://calendar.google.com", "harita" to "https://www.google.com/maps", "haritalar" to "https://www.google.com/maps",
        )
        private val DAYS = listOf("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
        private val MONTHS = listOf("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
        private val MEDIA = mapOf(
            "duraklat" to "pause", "videoyu duraklat" to "pause", "videoyu durdur" to "pause", "müziği durdur" to "pause",
            "müziği duraklat" to "pause", "şarkıyı durdur" to "pause", "şarkıyı duraklat" to "pause",
            "devam et" to "play", "devam" to "play", "oynat" to "play", "videoyu oynat" to "play", "müziği çal" to "play",
            "müziği aç" to "play", "videoyu devam ettir" to "play",
            "sonraki şarkı" to "next", "sonraki parça" to "next", "şarkıyı geç" to "next", "sıradaki şarkı" to "next", "bir sonraki şarkı" to "next",
            "önceki şarkı" to "prev", "önceki parça" to "prev", "bir önceki şarkı" to "prev",
            "sesi kapat" to "mute", "sessize al" to "mute", "sesi aç" to "unmute",
        )
        private val SWIPE_NEXT = setOf("sonraki video", "sıradaki video", "sonraki short", "bir sonraki video", "sonrakine geç", "diğer video")
        private val SWIPE_PREV = setOf("önceki video", "bir önceki video", "önceki short")
        private val VOLUME = mapOf(
            "sesi artır" to "up 5", "sesi yükselt" to "up 5", "sesi biraz artır" to "up 3", "sesi kıs" to "down 5",
            "sesi azalt" to "down 5", "sesi biraz kıs" to "down 3",
        )
        private val NAV = mapOf(
            "geri" to "back", "geri dön" to "back", "geri git" to "back", "ana ekran" to "home", "ana ekrana git" to "home",
            "ana ekrana dön" to "home", "ana sayfa" to "home", "son uygulamalar" to "recents", "açık uygulamalar" to "recents",
            "uygulamaları göster" to "recents", "bildirimleri aç" to "notifications", "bildirimleri göster" to "notifications",
            "bildirim paneli" to "notifications", "ekran görüntüsü al" to "screenshot",
        )
        private val WAKE = Regex("""^(?:hey\s+)?(?:kuş|kus)(?:\s*[,!:]\s*|\s+|$)""", RegexOption.IGNORE_CASE)
        private val OPEN_VERBS = setOf("aç", "git", "gir", "başlat", "çalıştır")
        private val UNITS = mapOf("saniye" to 1, "sn" to 1, "dakika" to 60, "dk" to 60, "saat" to 3600)
        private val MATH_WORDS = mapOf("artı" to "+", "eksi" to "-", "çarpı" to "*", "kere" to "*", "bölü" to "/", "üssü" to "^")
        private val TYPE = Regex("^(?:yaz|şunu yaz|yazı yaz)\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val NOTE_ADD = Regex("^(?:nota ekle|not al|not ekle|not düş)\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val CLOCK = Regex("^(?:saat )?(\\d{1,2})[:.](\\d{2})\\s*['’]?\\s*(?:de|da|te|ta)?\\s+(?:bana |beni )?(?:hatırlat|uyar)(?:\\s*[:,]\\s*(.+))?$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val TIMER = Regex("^(\\d{1,3})\\s+(saniye|sn|dakika|dk|saat)\\s+sonra\\s+(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val REMIND = Regex("^(?:bana |beni )?(?:hatırlat|uyar)(?:\\s*[:,]\\s*(.+))?$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val CALC_TAIL = Regex("\\s+(?:kaç eder|kaçtır|kaç yapar|eşittir|kaç)\\s*\\??$", RegexOption.IGNORE_CASE)
        private val SWIPE_N = Regex("^(\\d{1,2}) (?:tane )?(?:video )?kaydır(?: (\\d{1,2}) saniyede bir)?$")
        private val VOL_PCT = Regex("^sesi yüzde (\\d{1,3}) yap$")
        private val SPLIT_PUNCT = Regex("[,;]")
        private val FILLERS = setOf("lütfen", "bana", "hemen", "şimdi", "bi", "artık", "hey")
        private val QSITES = mapOf("youtube" to "yt", "yt" to "yt", "spotify" to "sp", "tiktok" to "tt", "vikipedi" to "wiki")
        private val QVERBS = setOf("aç", "ara", "izle", "oynat", "dinle", "çal", "bul", "göster")
        private val QFILL = setOf("video", "videoları", "videolarını", "videoyu", "videosu", "videolar", "izle", "aç", "ara", "oynat", "dinle", "çal", "bul", "göster", "için", "uygulamasını", "uygulaması", "uygulama")
        private val PARTICLES = setOf("da", "de", "ta", "te", "dan", "den", "tan", "ten")
        private val APP_WORDS = setOf("music", "müzik", "studio", "kids", "tv", "lite", "go")
        private val LEAD = Regex("^(?:ardından|ve sonra|sonra) ")
        private val SPLIT_WORDS = Regex("\\s+(?:ardından|ve sonra|sonra)\\s+|(?<=\\s(?:aç|git|ara|izle|çal|oynat|kapat|bul|artır|kıs|tıkla|bas)) ve\\s+")
    }

    fun isNoise(text: String) = FastCommands.ignore(text)

    fun isStop(text: String): Boolean {
        val n = Text.normalize(WAKE.replaceFirst(text.trim(), ""))
        return "dur" in FeedLanguage.stopText(n).split(" ") || n in setOf("dur", "dur dur", "bekle", "iptal", "iptal et", "durdur", "hepsini durdur", "vazgeç", "yeter")
    }

    /** Yalnızca tüm cümleyi kapsayan, düşük riskli son çare. */
    fun hint(text: String): Command? {
        val n = Text.fold(text)
        if (Safety.isRisky(n) || !Safety.mayPlan(n)) return null
        val plain = n.replace(Regex("^(?:ya |acaba |su |lutfen |bir )+"), "")
            .replace(Regex("(?: misin| musun| acaba| lutfen)+$"), "")
        return when (plain) {
            "sesi biraz kisabilir", "sesi azicik kis" -> Command("volume", "down 3")
            "sesi biraz acabilir", "sesi azicik artir" -> Command("volume", "up 3")
            "geri donebilir" -> Command("nav", "back")
            "ana ekrana gecebilir" -> Command("nav", "home")
            else -> FastCommands.gesture(plain)
        }
    }

    fun route(text: String): List<Command>? {
        val raw = Spoken.quantities(WAKE.replaceFirst(text.trim(), ""))
        if (raw.length > 600 || FastCommands.ignore(raw)) return null
        if (raw.isEmpty()) return null
        LocalPreferences.command(raw)?.let { return listOf(it) }
        AppCommands.outgoing(raw)?.let { return listOf(it) }
        TYPE.matchEntire(raw)?.let { return listOf(Command("type", it.groupValues[1].trim())) }
        NOTE_ADD.matchEntire(raw)?.let { return listOf(Command("note_add", it.groupValues[1].trim())) }
        FeedLanguage.parse(raw)?.let { return it }
        val low = Text.normalize(raw)
        when (low) {
            "notlarımı oku", "notlarımı listele", "notlarımı göster", "notları oku" -> return listOf(Command("note_list"))
            "zamanlayıcıları iptal et", "hatırlatıcıları iptal et", "zamanlayıcıyı iptal et" -> return listOf(Command("timers_cancel"))
            "saat kaç", "saat kaç oldu", "şu an saat kaç" -> return listOf(Command("say", "Saat %02d:%02d".format(now().hour, now().minute)))
            "bugün günlerden ne", "bugünün tarihi ne", "bugün ayın kaçı", "tarih ne" -> {
                val n = now()
                return listOf(Command("say", "Bugün ${n.dayOfMonth} ${MONTHS[n.monthValue - 1]} ${n.year} ${DAYS[n.dayOfWeek.value - 1]}"))
            }
            "pomodoro başlat", "25 dakika odaklan", "odaklanmaya başla", "pomodoro" -> return listOf(
                Command("later", "1500 notify Mola zamanı, 5 dakika dinlen"), Command("later", "1800 notify Mola bitti, çalışmaya dön"),
            )
        }
        calc(raw)?.let { return listOf(Command("say", it)) }
        CLOCK.matchEntire(raw)?.let { m ->
            val h = m.groupValues[1].toInt(); val mi = m.groupValues[2].toInt()
            if (h < 24 && mi < 60) {
                val n = now()
                var secs = java.time.Duration.between(n, n.withHour(h).withMinute(mi).withSecond(0).withNano(0)).seconds
                if (secs <= 0) secs += 86400
                val msg = m.groupValues[3].trim().ifEmpty { "Süre doldu" }
                return listOf(Command("later", "$secs notify $msg"))
            }
        }
        TIMER.matchEntire(raw)?.let { m ->
            val secs = m.groupValues[1].toInt() * UNITS.getValue(Text.lower(m.groupValues[2]))
            val rest = m.groupValues[3].trim()
            REMIND.matchEntire(rest)?.let { r -> return listOf(Command("later", "$secs notify ${r.groupValues[1].trim().ifEmpty { "Süre doldu" }}")) }
            val inner = route(rest)
            if (inner != null && inner.size == 1 && inner[0].verb in setOf("media", "nav", "open_app", "open_url", "volume")) {
                return listOf(Command("later", "$secs ${inner[0].verb} ${inner[0].arg}".trim()))
            }
            return null
        }
        val out = mutableListOf<Command>()
        for (part in raw.split(SPLIT_PUNCT)) {
            val seek = ScreenLanguage.search(LEAD.replace(Text.normalize(part), ""))
            if (seek != null) { out += seek; continue }
            for (piece0 in Text.normalize(part).split(SPLIT_WORDS)) {
                val piece = LEAD.replace(piece0, "")
                if (piece.isBlank()) continue
                out += clause(piece) ?: return null
            }
        }
        return out.ifEmpty { null }
    }

    private fun clause(n0: String): List<Command>? {
        val plain = n0.split(" ").filter { it !in FILLERS }.joinToString(" ")
        when (Text.fold(plain)) {
            "rahatsiz etme ac", "rahatsiz etme modunu ac" -> return listOf(Command("dnd", "on"))
            "rahatsiz etme kapat", "rahatsiz etme modunu kapat" -> return listOf(Command("dnd", "off"))
        }
        AppCommands.shortcut(plain)?.let { return listOf(it) }
        if (Text.fold(plain) == "ikincisini ac") return listOf(Command("pick", "video 2"))
        if (plain.endsWith(" son videosunu bul")) return listOf(Command("yt_search", plain.removeSuffix(" son videosunu bul")))
        ScreenLanguage.parse(plain)?.let { return listOf(it) }
        Spoken.spotify(plain)?.let { return listOf(it) }
        FastCommands.gesture(plain)?.let { return listOf(it) }
        val n = FastCommands.correctSite(plain)
        if (n.isEmpty()) return null
        MEDIA[n]?.let { return listOf(Command("media", it)) }
        if (n in SWIPE_NEXT) return listOf(Command("swipe", "next 1 2"))
        if (n in SWIPE_PREV) return listOf(Command("swipe", "prev 1 2"))
        VOLUME[n]?.let { return listOf(Command("volume", it)) }
        VOL_PCT.matchEntire(n)?.let { m -> m.groupValues[1].toInt().takeIf { it <= 100 }?.let { return listOf(Command("volume", "set $it")) } }
        NAV[n]?.let { return listOf(Command("nav", it)) }
        SWIPE_N.matchEntire(n)?.let { m -> return listOf(Command("swipe", "next ${m.groupValues[1].toInt()} ${m.groupValues[2].ifEmpty { "6" }}")) }
        val t = n.split(" ")
        when {
            n in setOf("aşağı kaydır", "kaydır", "aşağı in") -> return listOf(Command("scroll", "down"))
            n in setOf("yukarı kaydır", "yukarı çık") -> return listOf(Command("scroll", "up"))
        }
        if (t.size >= 3 && t.last() in setOf("aç", "tıkla", "seç", "bas") && t[t.size - 2] in setOf("yazanı", "yazana", "yazan")) {
            return listOf(Command("click_text", t.dropLast(2).joinToString(" ")))
        }
        if (t.size >= 4 && t.last() in setOf("aç", "tıkla") && t[t.size - 3] == "başlıklı" && t[t.size - 2].startsWith("video")) {
            return listOf(Command("click_text", t.dropLast(3).joinToString(" ")))
        }
        if (t.size >= 2 && t.last() in setOf("tıkla", "bas")) {
            val name = t.dropLast(1).filterNot { it in setOf("düğmesine", "butonuna", "düğmeye", "butona", "şuna") }.joinToString(" ")
            if (name.isNotEmpty()) return listOf(Command("click_text", name))
        }
        if (t.size >= 2 && t.last() == "ara") {
            var q = t.dropLast(1)
            val site = q.first()
            if (site in setOf("youtube", "yt")) {
                q = q.drop(1).let { if (it.firstOrNull() in setOf("da", "de", "ta", "te")) it.drop(1) else it }
                if (q.isNotEmpty()) return listOf(Command("yt_search", q.joinToString(" ")))
            } else {
                if (site == "google") q = q.drop(1).let { if (it.firstOrNull() in setOf("da", "de", "ta", "te")) it.drop(1) else it }
                if (q.isNotEmpty()) return listOf(Command("search", q.joinToString(" ")))
            }
        }
        // "youtube'dan enes batur aç", "spotify'da tarkan çal", "gumball videoları aç"
        if (t.size >= 3 && t.last() in QVERBS && t[0] in QSITES) {
            val rest = t.drop(1).let { if (it.firstOrNull() in PARTICLES) it.drop(1) else it }
            val q = rest.filter { it !in QFILL }.joinToString(" ")
            if (q.isNotEmpty() && q !in APP_WORDS) {
                val enc = java.net.URLEncoder.encode(q, "UTF-8")
                return listOf(when (QSITES.getValue(t[0])) {
                    "yt" -> Command("yt_search", q)
                    "sp" -> Command("open_url", "https://open.spotify.com/search/$enc")
                    "tt" -> Command("open_url", "https://www.tiktok.com/search?q=$enc")
                    else -> Command("open_url", "https://tr.wikipedia.org/w/index.php?search=$enc")
                })
            }
        }
        if (t.size >= 2 && t.last() in setOf("aç", "izle", "oynat") && t.any { it.startsWith("video") } || (t.size >= 2 && t.last() == "izle")) {
            val q = t.filter { it !in QFILL }.joinToString(" ")
            if (q.isNotEmpty()) return listOf(Command("yt_search", q))
        }
        if (t.size >= 2 && t.last() == "çal") {
            val q = t.dropLast(1).joinToString(" ")
            return listOf(Command("open_url", "https://open.spotify.com/search/" + java.net.URLEncoder.encode(q, "UTF-8")))
        }
        if (t.size >= 2 && t.last() in OPEN_VERBS) {
            var name = t.dropLast(1).joinToString(" ").removeSuffix(" uygulamasını").removeSuffix(" uygulaması").removeSuffix(" uygulamasi")
            name = Spoken.appName(name.trim())
            if (name.isNotEmpty() && name.split(" ").size <= 3) return listOf(Command("open_app", name))
        }
        return null
    }

    // ---- hesap makinesi (güvenli özyinelemeli ayrıştırıcı)
    private fun calc(text: String): String? {
        var body = CALC_TAIL.replace(text.trim().lowercase(), "")
        body = " $body "
        for ((w, o) in MATH_WORDS) body = body.replace(" $w ", " $o ")
        if (Regex("[\\d\\s.,+\\-*/()x]+").matches(body)) body = body.replace(Regex("(?<=\\d),(?=\\d)"), ".").replace("x", " * ")
        if (!Regex("[\\d\\s.+\\-*/()^]+").matches(body) || !Regex("\\d\\s*[+\\-*/^]\\s*\\(?\\s*\\d").containsMatchIn(body)) return null
        val shown = body.trim().split(Regex("\\s+")).joinToString(" ")
        val v = try { Parser(body).parse() } catch (e: ArithmeticException) { return e.message } catch (e: IllegalArgumentException) { return null }
        if (kotlin.math.abs(v) > 1e15) return "Sayı çok büyük"
        val out = if (v == Math.floor(v)) v.toLong().toString() else (Math.round(v * 10000) / 10000.0).toString().replace('.', ',')
        return "$shown = $out"
    }

    private class Parser(private val s: String) {
        private var i = 0
        fun parse(): Double { val v = expr(); skip(); require(i == s.length) { "x" }; return v }
        private fun skip() { while (i < s.length && s[i].isWhitespace()) i++ }
        private fun peek(): Char? { skip(); return s.getOrNull(i) }
        private fun expr(): Double {
            var v = term()
            while (true) { when (peek()) { '+' -> { i++; v += term() } '-' -> { i++; v -= term() } else -> return v } }
        }
        private fun term(): Double {
            var v = factor()
            while (true) {
                when (peek()) {
                    '*' -> { i++; v *= factor() }
                    '/' -> { i++; val d = factor(); if (d == 0.0) throw ArithmeticException("Sıfıra bölünemez"); v /= d }
                    else -> return v
                }
            }
        }
        private fun factor(): Double {
            val base = unary()
            if (peek() == '^') {
                i++
                val e = factor()
                if (kotlin.math.abs(e) > 100 || kotlin.math.abs(base) > 1e6) throw ArithmeticException("Sayı çok büyük")
                return Math.pow(base, e)
            }
            return base
        }
        private fun unary(): Double = when (peek()) {
            '-' -> { i++; -unary() }
            '+' -> { i++; unary() }
            '(' -> { i++; val v = expr(); require(peek() == ')') { "x" }; i++; v }
            else -> number()
        }
        private fun number(): Double {
            skip(); val st = i
            while (i < s.length && (s[i].isDigit() || s[i] == '.')) i++
            require(i > st) { "x" }
            return s.substring(st, i).toDouble()
        }
    }

    fun searchUrl(q: String) = "https://www.google.com/search?q=" + URLEncoder.encode(q, "UTF-8")
    fun youtubeSearchUrl(q: String) = "https://www.youtube.com/results?search_query=" + URLEncoder.encode(q, "UTF-8")
}

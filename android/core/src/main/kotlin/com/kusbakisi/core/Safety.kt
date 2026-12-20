package com.kusbakisi.core

/** Güvenlik kapısı: bilinmeyen komut = reddedilir. Parola/kart/kimlik asla yazılmaz. */
object Safety {
    private val privateWords = Regex("""\b(?:pin|cvv|cvc|otp|passcode|kart(?:im|in|i|lar)?|tc|t c|tckn|kimlig\w*|kimlik\w*|tek kullanimlik kod|iban|dogrulama kodu|guvenlik kodu|api anahtar\w*)\b""")
    private val forbidden = Regex("""\b(?:sms|mms|telefon|dialer|dial|call|calling|mesajlar|arama yap|arama baslat|numarayi cevir|sesli ara\w*|goruntulu ara\w*)\b""")
    private val restrictedContext = Regex("""\b(?:ekran|mesaj|bildirim|yazi|pano|sohbet|parola|sifre|konum|bilgisayar|numara|kisi|ogrendik|aliskanlik|rutin|oku|paylas|gonder|sor)\w*""")
    private val card = Regex("(?<!\\d)(?:\\d[ -]?){12,18}\\d(?!\\d)")
    private val tckn = Regex("(?<!\\d)[1-9]\\d{10}(?!\\d)")
    private val secretWords = listOf("parola", "sifre", "password", "cvv", "pin kodu")
    private val riskyStems = listOf(
        "satin", "ode", "gonder", "sil", "kaldir", "onayla", "indir", "siparis", "paylas", "yayinla",
        "hesap", "hesab", "account", "yayimla", "imzala", "allow", "checkout", "transfer", "giris", "cikis", "oturum", "login", "logout", "sign", "register", "kayit", "kaydet",
        "para", "transfer", "havale", "eft", "abon", "begen", "like", "settings", "install", "save", "publish", "subscribe", "izin",
        "ayar", "kabul", "izin", "yukle", "send", "delete", "buy", "pay", "download", "remove", "purchase", "share", "post", "confirm",
    )
    private val downloadExt = listOf(".apk", ".exe", ".msi", ".zip", ".rar", ".7z", ".bat")
    const val MAX_TIMER_SECONDS = 43200

    fun secretReason(text: String): String {
        val folded = Text.fold(text.replace(Regex("[’'‘.]+"), " "))
        if (privateWords.containsMatchIn(folded) || text.count { it.isDigit() } >= 11)
            return "hassas bilgi kullanılamaz"
        if (Regex("""\b(?:s\s*i\s*f\s*r\s*e|p\s*a\s*r\s*o\s*l\s*a)\w*""").containsMatchIn(folded))
            return "hassas bilgi kullanılamaz"
        val digits = folded.replace(Regex("(?<=\\d)[\\s.,:;/()_–—-]+(?=\\d)"), "")
        if (card.containsMatchIn(digits) || tckn.containsMatchIn(digits) || Regex("\\d{13,}").containsMatchIn(digits)) {
            return "kart/kimlik numarası yazılmaz"
        }
        if (secretWords.any { folded.contains(it) }) return "parola ve gizli bilgiler yazılmaz"
        return ""
    }

    fun isRisky(label: String): Boolean {
        val clean = Text.fold(label).replace(':', ' ').replace('.', ' ')
        if ("log in" in clean || "log out" in clean || "rahatsiz etme" in clean) return true
        val words = clean.split(" ")
        return words.any { w -> riskyStems.any { w.startsWith(it) } }
    }

    fun forbiddenRequest(text: String): Boolean {
        val n = Text.fold(text)
        return forbidden.containsMatchIn(n) || Regex("""\b(?:\d+|annemi|babami|beni) ara\b""").containsMatchIn(n)
    }

    fun mayPlan(text: String): Boolean {
        val n = Text.fold(text)
        return text.length in 1..300 && n.isNotEmpty() && secretReason(text).isEmpty() &&
            !forbiddenRequest(text) && !restrictedContext.containsMatchIn(n) &&
            n !in setOf("anlayamadim durdum", "anlayamadim", "durdum", "evet", "hayir")
    }

    private fun address(a: String): Decision {
        val uri = runCatching { java.net.URI(a) }.getOrNull() ?: return deny("geçersiz adres")
        if (uri.scheme?.lowercase() !in setOf("http", "https") || uri.host.isNullOrBlank() || uri.userInfo != null)
            return deny("yalnızca http/https adresleri açılır")
        val decoded = listOfNotNull(uri.host, uri.path, uri.query, uri.fragment).joinToString(" ")
        if (secretReason(decoded).isNotEmpty() || '%' in decoded || forbiddenRequest(decoded)) return deny("adres güvenli değil")
        return if (downloadExt.any { uri.path.orEmpty().lowercase().endsWith(it) } || isRisky(decoded))
            Decision(Action.CONFIRM, "Adres onay gerektiriyor • ${uri.host}") else allow()
    }

    fun check(cmd: Command): Decision {
        val a = cmd.arg.trim()
        if (secretReason(a).isNotEmpty()) return deny("Hassas bilgi kullanılamaz.")
        return when (cmd.verb) {
            "open_app" -> when {
                a.isEmpty() || a.length > 40 -> deny("uygulama adı geçersiz")
                forbiddenRequest(a) -> deny("Arama ve SMS desteklenmiyor.")
                isRisky(a) && Text.fold(a) != "hesap makinesi" -> Decision(Action.CONFIRM, "Uygulama açılacak • $a")
                else -> allow()
            }
            "open_url" -> address(a)
            "search", "yt_search" -> if (a.isEmpty() || a.length > 120) deny("arama metni geçersiz")
                else secretReason(a).let { if (it.isNotEmpty()) deny(it) else allow() }
            "media" -> if (a in setOf("next", "prev", "play", "pause", "toggle", "mute", "unmute")) allow() else deny("geçersiz medya komutu")
            "volume" -> if (Regex("(?:up|down) (?:[1-9]|1[0-5])|set (?:\\d|[1-9]\\d|100)").matches(a)) allow() else deny("ses: up|down 1-15, set 0-100")
            "scroll" -> if (a in setOf("up", "down", "left", "right")) allow() else deny("scroll up|down|left|right")
            "swipe" -> {
                val m = Regex("(next|prev) (\\d{1,2}) (\\d{1,2})").matchEntire(a)
                if (m != null && m.groupValues[2].toInt() in 1..50 && m.groupValues[3].toInt() in 2..60) allow() else deny("swipe next|prev <1-50> <2-60 sn>")
            }
            "nav" -> if (a in setOf("back", "home", "recents", "notifications", "screenshot")) allow() else deny("geçersiz gezinme")
            "shorts" -> if (a.isEmpty()) allow() else deny("geçersiz kısayol")
            "feed" -> if (FeedLanguage.valid(a)) allow() else deny("kaydırma aralığı geçersiz")
            "learning" -> when (a) {
                "on", "off" -> Decision(Action.CONFIRM, "Yerel uygulama, gün ve saat kaydı " + if (a == "on") "açılsın mı?" else "kapatılsın mı?")
                "clear" -> Decision(Action.CONFIRM, "Öğrenilmiş uygulama sayaçları silinsin mi?")
                "show", "suggest" -> allow()
                else -> deny("geçersiz öğrenme işlemi")
            }
            "mode_save" -> Decision(Action.CONFIRM, "Bu mod kaydedilsin mi?")
            "dnd" -> if (a in setOf("on", "off")) Decision(Action.CONFIRM, "Rahatsız Etme ayarı değişsin mi?") else deny("geçersiz ayar")
            "app_action" -> when {
                !AppCommands.allowed(a.substringBefore(" "), a.substringAfter(" ")) -> deny("geçersiz uygulama işlemi")
                a.endsWith(" like") -> Decision(Action.CONFIRM, "Beğenilecek")
                else -> allow()
            }
            "chrome_search", "directions" -> if (a.length in 1..120) allow() else deny("geçersiz hedef")
            "send_message", "ask_app" -> {
                val allowed = if (cmd.verb == "ask_app") AppCommands.assistants else AppCommands.chat
                if (a.substringBefore(" ") !in allowed || a.substringAfter(" ", "").length !in 1..300)
                    deny("geçersiz mesaj hedefi")
                else Decision(Action.CONFIRM, "Açık sohbete taslak yazılacak")
            }
            "read" -> if (a in setOf("screen", "message")) allow() else deny("okuma türü geçersiz")
            "settings" -> Decision(Action.CONFIRM, "Uygulama ayarları açılacak")
            "find_local", "find_click" -> if (a.length in 1..60 && !forbiddenRequest(a)) allow() else deny("geçersiz hedef")
            "choices" -> if (a.isEmpty()) allow() else deny("liste geçersiz")
            "choose" -> if (a.toIntOrNull() in 1..10) allow() else deny("sıra geçersiz")
            "zone" -> if (a in setOf("sag ust", "sol ust", "sag alt", "sol alt", "orta")) allow() else deny("konum geçersiz")
            "pick" -> if (a == "focus" || Regex("(video|result) ([1-9]|10)").matches(a)) allow() else deny("geçersiz seçim")
            "click_text" -> when {
                a.isEmpty() || a.length > 60 -> deny("tıklanacak yazı geçersiz")
                forbiddenRequest(a) || "ara" in Text.fold(a).split(" ") -> deny("Arama ve SMS desteklenmiyor.")
                isRisky(a) -> Decision(Action.CONFIRM, "Düğme • $a")
                else -> allow()
            }
            "type" -> when {
                a.isEmpty() || a.length > 300 -> deny("yazı boş ya da çok uzun")
                else -> secretReason(a).let { if (it.isNotEmpty()) deny(it) else allow() }
            }
            "later" -> {
                val m = Regex("(\\d{1,5}) (media|nav|open_app|open_url|notify|volume)(?: (.*))?", RegexOption.DOT_MATCHES_ALL).matchEntire(a)
                if (m == null || m.groupValues[1].toInt() !in 1..MAX_TIMER_SECONDS) {
                    deny("zamanlama: en çok 12 saat; yalnızca medya, gezinme, uygulama/adres açma, ses ve uyarı")
                } else {
                    val inner = check(Command(m.groupValues[2], m.groupValues[3].trim()))
                    if (inner.action != Action.ALLOW) deny("zamanlanan işlem onay gerektiriyor ya da izin verilmiyor") else allow()
                }
            }
            "notify" -> if (a.isEmpty() || a.length > 120 || secretReason(a).isNotEmpty()) deny("hatırlatma metni geçersiz") else allow()
            "note_add" -> if (a.isEmpty() || a.length > 300 || secretReason(a).isNotEmpty()) deny("not geçersiz ya da hassas") else allow()
            "say" -> if (a.length in 1..300) allow() else deny("geçersiz yanıt")
            "note_list", "timers_cancel", "stop" -> allow()
            else -> deny("desteklenmeyen komut")
        }
    }

    private fun allow() = Decision(Action.ALLOW)
    private fun deny(r: String) = Decision(Action.DENY, r)
}

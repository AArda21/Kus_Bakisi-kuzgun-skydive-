package com.kusbakisi.core

/** Güvenlik kapısı: bilinmeyen komut = reddedilir. Parola/kart/kimlik asla yazılmaz. */
object Safety {
    private val card = Regex("(?<!\\d)(?:\\d[ -]?){12,18}\\d(?!\\d)")
    private val tckn = Regex("(?<!\\d)[1-9]\\d{10}(?!\\d)")
    private val secretWords = listOf("parola", "sifre", "password", "cvv", "pin kodu")
    private val riskyStems = listOf(
        "satin", "ode", "gonder", "sil", "kaldir", "onayla", "indir", "siparis", "paylas", "yayinla",
        "ayar", "kabul", "izin", "yukle", "send", "delete", "buy", "pay", "download", "remove", "purchase", "share", "post", "confirm",
    )
    private val downloadExt = listOf(".apk", ".exe", ".msi", ".zip", ".rar", ".7z", ".bat")
    const val MAX_TIMER_SECONDS = 43200

    fun secretReason(text: String): String {
        val folded = Text.fold(text)
        val digits = folded.replace(Regex("(?<=\\d)[\\s.,:;/()_–—-]+(?=\\d)"), "")
        if (card.containsMatchIn(digits) || tckn.containsMatchIn(digits) || Regex("\\d{13,}").containsMatchIn(digits)) {
            return "kart/kimlik numarası yazılmaz"
        }
        if (secretWords.any { folded.contains(it) }) return "parola ve gizli bilgiler yazılmaz"
        return ""
    }

    fun isRisky(label: String): Boolean {
        val words = Text.fold(label).split(" ")
        return words.any { w -> riskyStems.any { w.startsWith(it) } }
    }

    fun check(cmd: Command): Decision {
        val a = cmd.arg.trim()
        return when (cmd.verb) {
            "open_app" -> when {
                a.isEmpty() || a.length > 40 -> deny("uygulama adı geçersiz")
                Text.fold(a) in setOf("ayarlar", "ayar") -> allow()   // yalnızca uygulamayı açar; içindeki riskli tıklamalar (ayar etiketleri) yine onay ister
                else -> allow()
            }
            "open_url" -> {
                val m = Regex("^(https?)://([^/\\s]+)(/\\S*)?$", RegexOption.IGNORE_CASE).find(a)
                when {
                    m == null -> deny("yalnızca http/https adresleri açılır")
                    downloadExt.any { a.lowercase().substringBefore("?").endsWith(it) } -> Decision(Action.CONFIRM, "indirme olabilir: $a")
                    secretReason(a).isNotEmpty() -> deny("adreste hassas içerik var")
                    else -> allow()
                }
            }
            "search", "yt_search" -> if (a.isEmpty() || a.length > 120) deny("arama metni geçersiz")
                else secretReason(a).let { if (it.isNotEmpty()) deny(it) else allow() }
            "media" -> if (a in setOf("next", "prev", "play", "pause", "toggle", "mute", "unmute")) allow() else deny("geçersiz medya komutu")
            "volume" -> if (Regex("(?:up|down) (?:[1-9]|1[0-5])|set (?:\\d|[1-9]\\d|100)").matches(a)) allow() else deny("ses: up|down 1-15, set 0-100")
            "scroll" -> if (a in setOf("up", "down", "left", "right")) allow() else deny("scroll up|down|left|right")
            "swipe" -> {
                val m = Regex("(next|prev) (\\d{1,2}) (\\d{1,2})").matchEntire(a)
                if (m != null && m.groupValues[2].toInt() in 1..50 && m.groupValues[3].toInt() in 2..60) allow() else deny("swipe next|prev <1-50> <2-60 sn>")
            }
            "nav" -> when (a) {
                in setOf("back", "home", "recents", "notifications", "screenshot", "quick_settings", "lock") -> allow()
                "enter" -> Decision(Action.CONFIRM, "Enter tuşu (bazı uygulamalarda mesajı gönderebilir)")
                else -> deny("geçersiz gezinme")
            }
            "autoswipe" -> if (a == "end" || a.toIntOrNull() in 2..600) allow() else deny("otomatik kaydırma: end ya da 2-600 sn")
            "tap_zone" -> if (a in setOf("sol-üst", "üst", "sağ-üst", "sol", "orta", "sağ", "sol-alt", "alt", "sağ-alt")) allow() else deny("geçersiz konum")
            "mem_add" -> if (a.isEmpty() || a.length > 200 || secretReason(a).isNotEmpty()) deny("bu bilgi hatırlanamaz (gizli ya da geçersiz)") else allow()
            "mem_list", "mem_forget" -> allow()
            "wait" -> if (a.toIntOrNull() in 1..10) allow() else deny("bekleme 1-10 sn")
            "torch" -> if (a == "on" || a == "off") allow() else deny("fener: on|off")
            "alarm" -> if (Regex("([01]\\d|2[0-3]):[0-5]\\d").matches(a)) allow() else deny("alarm saati geçersiz")
            "click_text" -> when {
                a.isEmpty() || a.length > 60 -> deny("tıklanacak yazı geçersiz")
                isRisky(a) -> Decision(Action.CONFIRM, "riskli düğme: $a")
                else -> allow()
            }
            "wf_delete" -> Decision(Action.CONFIRM, "mod silinecek: $a")
            "click_nth" -> if (a.toIntOrNull() in 1..30) allow() else deny("sıra 1-30 olmalı")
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
            "note_list", "say", "timers_cancel", "stop", "screen_read", "wf_list", "wf_run", "wf_save", "usage_on", "usage_off", "usage_show", "usage_clear", "usage_suggest", "proj_start", "proj_end", "proj_read", "proj_list", "proj_share", "chat_start", "proj_ask", "profile_show", "research", "proj_prompt" -> allow()
            "profile_clear" -> Decision(Action.CONFIRM, "tanıma metnin silinecek")
            "proj_push" -> Decision(Action.CONFIRM, "proje notları GitHub deponuza yazılacak")
            else -> deny("desteklenmeyen komut: ${cmd.verb}")
        }
    }

    private fun allow() = Decision(Action.ALLOW)
    private fun deny(r: String) = Decision(Action.DENY, r)
}

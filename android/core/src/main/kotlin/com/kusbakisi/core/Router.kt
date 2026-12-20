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
            "sesi kapat" to "mute", "sessize al" to "mute", "sesi geri aç" to "unmute",
        )
        private val SWIPE_NEXT = setOf("geç", "videoyu geç", "bunu geç", "sonraki", "kaydır sonrakine", "sonraki video", "sıradaki video", "sonraki short", "bir sonraki video", "sonrakine geç", "diğer video")
        private val SWIPE_PREV = setOf("önceki video", "bir önceki video", "önceki short")
        private val VOLUME = mapOf(
            "sesi artır" to "up 5", "sesi aç" to "up 5", "sesi çok aç" to "up 8", "sesi yükselt biraz" to "up 3", "sesi biraz aç" to "up 3", "sesi yükselt" to "up 5", "sesi biraz artır" to "up 3", "sesi kıs" to "down 5",
            "sesi azalt" to "down 5", "sesi biraz kıs" to "down 3",
        )
        private val NAV = mapOf(
            "geri" to "back", "geri dön" to "back", "geri git" to "back", "ana ekran" to "home", "ana ekrana git" to "home",
            "ana ekrana dön" to "home", "ana sayfa" to "home", "son uygulamalar" to "recents", "açık uygulamalar" to "recents",
            "uygulamaları göster" to "recents", "bildirimleri aç" to "notifications", "bildirimleri göster" to "notifications",
            "bildirim paneli" to "notifications", "ekran görüntüsü al" to "screenshot",
            "ekran görüntüsü" to "screenshot", "ekranın fotoğrafını çek" to "screenshot", "geri gel" to "back", "geriye dön" to "back",
            "ana ekrana gel" to "home", "ana menü" to "home", "masaüstüne dön" to "home", "son açılanlar" to "recents",
            "bildirimler" to "notifications", "bildirimlere bak" to "notifications",
        )
        private val OPEN_VERBS = setOf("aç", "git", "gir", "başlat", "çalıştır")
        /** Türkçe karakter olmadan yazılan/tanınan sözcükleri düzeltir ("saga kaydir" -> "sağa kaydır"). */
        private val ASCII_FIX = mapOf(
            "ac" to "aç", "acar" to "açar", "kaydir" to "kaydır", "saga" to "sağa", "asagi" to "aşağı", "yukari" to "yukarı",
            "onceki" to "önceki", "kis" to "kıs", "artir" to "artır", "yukselt" to "yükselt", "sarki" to "şarkı", "sarkiyi" to "şarkıyı",
            "muzik" to "müzik", "muzigi" to "müziği", "tikla" to "tıkla", "calistir" to "çalıştır", "cal" to "çal", "ekrani" to "ekranı",
            "goruntusu" to "görüntüsü", "don" to "dön", "uygulamalari" to "uygulamaları", "ogren" to "öğren", "ogrenmeyi" to "öğrenmeyi",
            "ogrendiklerini" to "öğrendiklerini", "ogrendiklerimi" to "öğrendiklerimi", "yuzde" to "yüzde", "ayarlari" to "ayarları",
            "notlarimi" to "notlarımı", "kac" to "kaç", "hatirlat" to "hatırlat", "ardindan" to "ardından", "videolari" to "videoları",
            "baslat" to "başlat", "sec" to "seç", "ucuncu" to "üçüncü", "dorduncu" to "dördüncü", "besinci" to "beşinci",
            "altinci" to "altıncı", "ogeyi" to "öğeyi", "oge" to "öğe", "simdi" to "şimdi", "lutfen" to "lütfen", "hizli" to "hızlı",
            "sesini" to "sesini", "dusur" to "düşür", "gec" to "geç", "siradaki" to "sıradaki", "bugun" to "bugün", "gunlerden" to "günlerden",
            "zamanlayici" to "zamanlayıcı", "zamanlayicilari" to "zamanlayıcıları", "iptal" to "iptal", "vazgec" to "vazgeç",
            "kur" to "kur", "aksam" to "akşam", "ogle" to "öğle", "yarin" to "yarın", "fener" to "fener", "flasi" to "flaşı", "isigi" to "ışığı",
            "isik" to "ışık", "yazisina" to "yazısına", "yazisi" to "yazısı", "tusuna" to "tuşuna", "giris" to "giriş",
            "dokun" to "dokun", "tiklat" to "tıklat", "otomasyon" to "otomasyon", "olustur" to "oluştur", "kapa" to "kapat", "gir" to "gir", "dakikasonra" to "dakika sonra", "bildirimleri" to "bildirimleri",
            "goster" to "göster", "oku" to "oku", "neler" to "neler", "ne" to "ne", "modunu" to "modunu", "modlarimi" to "modlarımı",
            "sil" to "sil", "kaydet" to "kaydet", "acin" to "açın", "kapatin" to "kapatın", "izle" to "izle", "dinle" to "dinle",
            "cok" to "çok", "az" to "az", "sesi" to "sesi", "kilitle" to "kilitle", "bas" to "bas", "dugmesine" to "düğmesine",
        ).filter { it.key != it.value }
        private val ASCII_RE = Regex("(?<![\\p{L}])(" + ASCII_FIX.keys.sortedByDescending { it.length }.joinToString("|") + ")(?![\\p{L}])", RegexOption.IGNORE_CASE)
        /** Uygulamanın kendi sesli yanıtları mikrofona geri dönünce gelen yankı sözcükleri. */
        private val ECHO = Regex("^(?:(?:anlayamadım|anlayamadim|tekrar dene|durdum|durduruldu|yapılamadı|yapilamadi|hazır|tamam|tek)\\b\\s*)+", RegexOption.IGNORE_CASE)
        private val VERB_ENDS = OPEN_VERBS + setOf("kaydır", "tıkla", "bas", "ara", "izle", "çal", "oynat", "kapat", "kıs", "artır",
            "dön", "al", "yap", "geç", "duraklat", "durdur", "in", "çık", "seç", "oku", "göster", "kilitle")
        private val APP_ALIAS = mapOf(
            "wp" to "whatsapp", "vatsap" to "whatsapp", "watsap" to "whatsapp", "whatsap" to "whatsapp", "insta" to "instagram",
            "instegram" to "instagram", "face" to "facebook", "yt" to "youtube", "yutup" to "youtube", "youtup" to "youtube",
            "gpt" to "chatgpt", "çet gpt" to "chatgpt", "chat gpt" to "chatgpt", "hesap makinası" to "hesap makinesi",
            "mesajlar" to "mesajlar", "galeri" to "galeri", "fotoğraflar" to "galeri", "x" to "x", "twitter" to "x",
            "tik tok" to "tiktok", "telgraf" to "telegram", "harita" to "haritalar", "google haritalar" to "haritalar",
            "saat uygulaması" to "saat", "takvim" to "takvim", "dosyalar" to "dosyalar", "play store" to "play store", "spotify" to "spotify",
        )
        private val AUTO_HINT = Regex("dur diyene kadar|ben durdurana kadar|durmadan|sürekli|otomatik|teker teker|tek tek|bitene kadar|bitince|sonuna kadar|sırayla|arka arkaya|\\bhep\\b")
        private val SEC_EVERY = Regex("(\\d{1,3}) (?:saniye|sn)")
        const val AUTO_DEFAULT_SEC = 12
        const val SHORTS_URL = "https://www.youtube.com/shorts"
        private val ALARM = Regex("^(?:yarın )?(sabah|akşam|öğlen|öğle|gece)?\\s*(?:saat )?(\\d{1,2})(?:[:.](\\d{2}))?\\s*(?:ye|ya|e|a|de|da|te|ta)?\\s*(?:için )?alarm (?:kur|ayarla|koy)$")
        private val UNITS = mapOf("saniye" to 1, "sn" to 1, "dakika" to 60, "dk" to 60, "saat" to 3600)
        private val MATH_WORDS = mapOf("artı" to "+", "eksi" to "-", "çarpı" to "*", "kere" to "*", "bölü" to "/", "üssü" to "^")
        private val TYPE = Regex("^(?:yaz|şunu yaz|yazı yaz)\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val MEM_ADD = Regex("^(?:bunu |şunu )?(?:hatırla|unutma|aklında tut|aklında olsun)\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val MEM_ADD2 = Regex("^(.+?)\\s*[,.]?\\s*(?:bunu )?(?:hatırla|unutma|aklında tut)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val MEM_FORGET = Regex("^(?:unut|şunu unut)\\s*[:,]\\s*(.+)$|^(.+?) (?:bilgisini |kısmını )?unut$", RegexOption.IGNORE_CASE)
        private val WF_SAVE = Regex("^(.{1,40}?)\\s+modunu\\s+kaydet\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val WF_RUN = Regex("^(.{1,40}?)\\s+modunu\\s+(?:çalıştır|başlat)$", RegexOption.IGNORE_CASE)
        private val WF_DEL = Regex("^(.{1,40}?)\\s+modunu\\s+sil$", RegexOption.IGNORE_CASE)
        private val NOTE_ADD = Regex("^(?:nota ekle|not al|not ekle|not düş)\\s*[:,]\\s*(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val SETTING_TOGGLE = Regex("wifi|wi fi|bluetooth|mobil veri|hotspot|uçak|rahatsız|titreşim|parlak|karanlık|gece modu|nfc|konum|döndür|etmeyi|ayarı|ayarını")
        private val WAIT_RE = Regex("^(\\d{1,2}) (?:saniye|sn) bekle$")
        private val MAPS_DIR = Regex("^(.{2,40}?) yol tarif(?: et)?$")
        private val NEAREST = Regex("^en yakın ([\\p{L} ]{3,30}?)(?: nerede| neresi| bul| göster)?$")
        private val POSITIONAL = Regex("^(?:en )?(?:sağdaki|soldaki|üstteki|alttaki|ortadaki|üsttekı|yukarıdaki|aşağıdaki|ilk|son)\\b")
        private val PRONOUNS = setOf("şunu", "bunu", "onu", "şu", "bu", "o")
        private val SITE_SUFFIX = Regex("^(spotify|youtube|tiktok|yt|vikipedi)(?:['’]?(?:da|de|dan|den|ta|te|tan|ten|ya|ye|yi|yı|ı|i))$")
        private val GENERIC_MUSIC = setOf("şarkı", "şarkıyı", "şarkısı", "şarkılar", "müzik", "müziği", "müzikler", "parça", "parçayı", "bir", "bi", "herhangi", "rastgele", "bişey", "bir şey")
        private val PLAY_SOMETHING = listOf(Command("open_app", "spotify"), Command("wait", "3"), Command("media", "play"))
        private val PROJ_NAMED = Regex("^(.{2,40}?) (?:projesi|projemi|projem|projesini) (?:için |hakkında |ile ilgili )?(?:not tut|notları tut|notlarını tut|konuşalım|konuş|başlat|aç)$")
        private val PROJ_ASK = Regex("^(?:notlarda (.{2,60}) (?:ara|bul|var mı)|(.{2,60}) (?:ne karar vermiştik|ne karar verdik|neye karar vermiştik|neydi|ne demiştik|ne yazmıştık))$")
        private val ALARM2 = Regex("^alarm (?:kur|ayarla|koy) (?:yarın )?(sabah|akşam|öğlen|öğle|gece)?\\s*(?:saat )?(\\d{1,2})(?:[:.](\\d{2}))?$")
        private val CLOCK = Regex("^(?:saat )?(\\d{1,2})[:.](\\d{2})\\s*['’]?\\s*(?:de|da|te|ta)?\\s+(?:bana |beni )?(?:hatırlat|uyar)(?:\\s*[:,]\\s*(.+))?$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val TIMER = Regex("^(\\d{1,3})\\s+(saniye|sn|dakika|dk|saat)\\s+sonra\\s+(.+)$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val REMIND = Regex("^(?:bana |beni )?(?:hatırlat|uyar|uyandır)(?:\\s*[:,]\\s*(.+))?$", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
        private val CALC_TAIL = Regex("\\s+(?:kaç eder|kaçtır|kaç yapar|eşittir|kaç)\\s*\\??$", RegexOption.IGNORE_CASE)
        private val SWIPE_N = Regex("^(\\d{1,2}) (?:tane )?(?:video )?kaydır(?: (\\d{1,2}) saniyede bir)?$")
        private val VOL_PCT = Regex("^sesi yüzde (\\d{1,3}) yap$")
        private val SPLIT_PUNCT = Regex("[,;]")
        private val FILLERS = setOf("lütfen", "bana", "hemen", "şimdi", "bi", "artık", "hey", "da", "de", "biraz", "hadi", "yani", "bakalım", "şöyle", "bir zahmet", "kuş", "kuşum")
        private val QSITES = mapOf("youtube" to "yt", "yt" to "yt", "spotify" to "sp", "tiktok" to "tt", "vikipedi" to "wiki")
        private val QVERBS = setOf("aç", "ara", "izle", "oynat", "dinle", "çal", "bul", "göster")
        private val QFILL = setOf("video", "videoları", "videolarını", "videoyu", "videosu", "videolar", "izle", "aç", "ara", "oynat", "dinle", "çal", "bul", "göster", "için", "uygulamasını", "uygulaması", "uygulama")
        private val PARTICLES = setOf("da", "de", "ta", "te", "dan", "den", "tan", "ten")
        private val APP_WORDS = setOf("music", "müzik", "studio", "kids", "tv", "lite", "go")
        private val ORD_WORDS = mapOf("birinci" to 1, "ilk" to 1, "ikinci" to 2, "üçüncü" to 3, "dördüncü" to 4, "beşinci" to 5,
            "altıncı" to 6, "yedinci" to 7, "sekizinci" to 8, "dokuzuncu" to 9, "onuncu" to 10, "son" to 0)
        private val ORDINAL = Regex("(?:(birinci|ilk|ikinci|üçüncü|dördüncü|beşinci|altıncı|yedinci|sekizinci|dokuzuncu|onuncu)|(\\d{1,2})(?:\\.|\\s*numaralı|\\s*ncı|\\s*inci)?)(?: (?:sıradaki|öğeyi|öğe|videoyu|video|sonucu|sonuç|şarkıyı|şarkı|bağlantıyı|bağlantı))* (?:aç|tıkla|seç|bas|oynat|izle)")
        private val LEAD = Regex("^(?:ardından|ve sonra|sonra) ")
        private val SPLIT_WORDS = Regex("\\s+(?:ardından|ve sonra|sonra)\\s+|(?<=\\s(?:aç|git|ara|izle|çal|oynat|kapat|bul|artır|kıs|tıkla|bas)) ve\\s+")
    }

    private fun projectPhrase(n: String): List<Command>? {
        if (n in setOf("proje notu tut", "proje notları tut", "proje notlarını tut", "proje notu tutalım", "proje notları tutalım", "proje konuşması başlat",
                "proje hakkında konuşalım", "projem hakkında konuşalım", "proje notu al", "proje notları al", "projemi konuşalım", "proje not tut")) return listOf(Command("proj_start", ""))
        PROJ_NAMED.matchEntire(n)?.let { return listOf(Command("proj_start", it.groupValues[1].trim())) }
        if (n in setOf("projeyi bitir", "proje notunu bitir", "proje konuşmasını bitir", "konuşmayı bitir", "sohbeti bitir", "sohbet bitti", "projeyi kapat", "sohbeti kapat", "tamam bitti")) return listOf(Command("proj_end"))
        if (n in setOf("proje notlarını oku", "proje notlarını göster", "proje notlarını listele", "proje notlarım neler", "projenin notlarını oku")) return listOf(Command("proj_read"))
        if (n in setOf("tanıma metnimi oku", "tanıma metnimi göster", "beni nasıl tanıyorsun", "hakkımda ne biliyorsun", "beni tanıyor musun")) return listOf(Command("profile_show"))
        if (n in setOf("tanıma metnimi sil", "tanıma dosyamı sil", "beni unut", "hakkımdaki her şeyi sil")) return listOf(Command("profile_clear"))
        if (n in setOf("beni tanı", "beni tanımaya başla", "tanıma metnimi ekle", "tanıma dosyamı ekle")) return listOf(Command("say", "Ayarlar'daki \"Beni tanı\" alanına kendini anlatan metnini yapıştır. Kısa şeyleri sesle de söyleyebilirsin: \"bunu hatırla: ...\"."))
        if (n in setOf("prompt yaz", "prompt hazırla", "proje için prompt yaz", "proje için prompt hazırla", "bunun için prompt yaz", "bana prompt yaz", "promptu yaz", "prompt oluştur", "prompt çıkar", "claude için prompt yaz", "gpt için prompt yaz", "chatgpt için prompt yaz")) return listOf(Command("proj_prompt"))
        if (Regex("araştır|arastir").containsMatchIn(n)) Research.topic(n)?.let { return listOf(Command("research", it)) }
        PROJ_ASK.matchEntire(n)?.let { return listOf(Command("proj_ask", n)) }
        if (n in setOf("projeyi özetle", "projelerimi özetle", "notları özetle", "proje notlarını özetle", "notlarımı özetle")) return listOf(Command("proj_ask", "notları kısaca özetle"))
        if (n in setOf("projelerim", "projelerimi listele", "projelerimi göster", "hangi projelerim var")) return listOf(Command("proj_list"))
        if (n in setOf("notları githuba yolla", "proje notlarını githuba yolla", "notları githuba gönder", "notları githuba at", "projeyi githuba yolla", "notları githuba yükle", "proje notlarını githuba gönder")) return listOf(Command("proj_push"))
        if (n in setOf("notları paylaş", "proje notlarını paylaş", "notları obsidiana aktar", "proje notlarını obsidiana aktar", "notları obsidiana gönder", "projeyi paylaş")) return listOf(Command("proj_share"))
        if (n in setOf("seninle konuşmak istiyorum", "claude ile konuş", "claude ile konuşalım", "benimle sohbet et", "sohbet moduna geç", "sohbet başlat", "konuşalım", "sohbet edelim",
                "seninle sohbet etmek istiyorum", "seninle konuşalım", "sohbet modu", "benimle konuş")) return listOf(Command("chat_start"))
        return null
    }

    /**
     * Kural eşleştirmesi karışık bir cümleyi tek parça arama/tıklama/uygulama adı sanmış olabilir
     * (ör. aramanın içine "git sonra ... bak" gibi cümle parçaları girmiş). Böyle çıktılara güvenilmez; yapay zekâ anlasın.
     */
    fun suspicious(cmds: List<Command>): Boolean = cmds.any { c ->
        if (c.verb !in setOf("search", "yt_search", "click_text", "open_app")) return@any false
        val w = Text.normalize(c.arg).split(" ").filter { it.isNotEmpty() }
        if (w.size < 2) return@any false
        val strong = w.count { it in setOf("sonra", "ardından", "ardindan", "önce", "once") }
        val verbs = w.count { it in setOf("git", "gir", "bak", "yap", "kaydet", "aç", "tıkla", "bas", "yaz", "bul", "oku", "göster", "getir") }
        val locative = Regex("^\\p{L}{3,}(?:da|de|ta|te)$").matches(w[0]) && SITE_SUFFIX.matchEntire(w[0]) == null && w[0] !in setOf("google", "googleda")
        strong >= 1 || verbs >= 2 || locative
    }

    fun isStop(text: String): Boolean {
        val n = Text.normalize(text)
        if (n in setOf("dur", "dur dur", "bekle", "iptal", "iptal et", "durdur", "hepsini durdur", "vazgeç", "yeter")) return true
        val w = n.split(" ")
        return w.size <= 4 && w.any { it in setOf("dur", "yeter", "kes", "dursun", "durun") } &&
            w.none { it in setOf("diyene", "diyinceye", "deyince", "kadar", "tıkla", "bas", "yazısına", "yazan") }
    }

    /** Yazım/tanıma düzeltmesi: Türkçe karakter ekler, baştaki yankı sözcüklerini atar. */
    fun clean(text: String): String {
        val fixed0 = ASCII_RE.replace(text.trim()) { m -> ASCII_FIX[Text.lower(m.value)] ?: m.value }
        val fixed = Numbers.toDigits(fixed0)
        return ECHO.replace(fixed, "").trim()
    }

    fun route(text: String): List<Command>? {
        val raw = clean(text)
        if (raw.isEmpty()) return null
        feed(Text.normalize(raw))?.let { return it }
        TYPE.matchEntire(raw)?.let { return listOf(Command("type", it.groupValues[1].trim())) }
        MEM_ADD.matchEntire(raw)?.let { return listOf(Command("mem_add", it.groupValues[1].trim())) }
        MEM_FORGET.matchEntire(raw)?.let { val q = it.groupValues[1].ifEmpty { it.groupValues[2] }.trim(); if (q.isNotEmpty()) return listOf(Command("mem_forget", q)) }
        if (Text.normalize(raw) in setOf("neleri hatırlıyorsun", "ne hatırlıyorsun", "hatırladıklarını söyle", "beni ne kadar tanıyorsun", "hakkımda ne biliyorsun")) return listOf(Command("mem_list"))
        MEM_ADD2.matchEntire(raw)?.let { m -> if (m.groupValues[1].split(" ").size >= 3) return listOf(Command("mem_add", m.groupValues[1].trim())) }
        WF_SAVE.matchEntire(raw)?.let { return listOf(Command("wf_save", it.groupValues[1].trim() + "|" + it.groupValues[2].trim())) }
        WF_RUN.matchEntire(raw)?.let { return listOf(Command("wf_run", it.groupValues[1].trim())) }
        WF_DEL.matchEntire(raw)?.let { return listOf(Command("wf_delete", it.groupValues[1].trim())) }
        if (Text.normalize(raw) in setOf("modlarımı listele", "modlarımı göster", "modlarım neler")) return listOf(Command("wf_list"))
        if (Regex("^(?:yeni )?(?:mod|otomasyon|rutin|kısayol) (?:ekle|oluştur|yap|kur)$").matches(Text.normalize(raw)))
            return listOf(Command("say", "Tamam. Şöyle söyle: \"ders modunu kaydet: sesi yüzde 10 yap, notlar uygulamasını aç\". Sonra \"ders modunu çalıştır\" demen yeter."))
        projectPhrase(Text.normalize(raw))?.let { return it }
        NOTE_ADD.matchEntire(raw)?.let { return listOf(Command("note_add", it.groupValues[1].trim())) }
        val low = Text.normalize(raw)
        when (low) {
            "notlarımı oku", "notlarımı listele", "notlarımı göster", "notları oku" -> return listOf(Command("note_list"))
            "öğrenmeyi aç", "alışkanlıklarımı öğren", "beni öğren" -> return listOf(Command("usage_on"))
            "öğrenmeyi kapat", "öğrenmeyi durdur" -> return listOf(Command("usage_off"))
            "öğrendiklerini göster", "öğrendiklerini söyle", "neler öğrendin", "alışkanlıklarımı göster" -> return listOf(Command("usage_show"))
            "öğrendiklerimi sil", "öğrendiklerini sil", "öğrenilenleri sil", "alışkanlıklarımı sil" -> return listOf(Command("usage_clear"))
            "ne açayım", "bana öneri ver", "şimdi ne yapayım", "öneri ver" -> return listOf(Command("usage_suggest"))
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
            for (piece0 in Text.normalize(part).split(SPLIT_WORDS)) {
                val piece = LEAD.replace(piece0, "")
                if (piece.isBlank()) continue
                out += clauses(piece) ?: return null
            }
        }
        return out.ifEmpty { null }
    }

    /** "sağ üstteki düğmeye bas", "en alttakine dokun", "ortadakine tıkla" -> konum. */
    private fun zoneTap(t0: String): String? {
        val t = t0.split(" ")
        if (t.size < 2 || t.last() !in setOf("bas", "tıkla", "dokun", "tıklat")) return null
        var col = ""; var row = ""
        for (w in t.dropLast(1)) {
            when {
                w.startsWith("sağ") -> col = "sağ"
                w.startsWith("sol") -> col = "sol"
                w.startsWith("üst") || w == "yukarıdaki" || w == "yukarıdakine" -> row = "üst"
                w.startsWith("alt") || w == "aşağıdaki" || w == "aşağıdakine" -> row = "alt"
                w.startsWith("orta") -> if (row.isEmpty()) row = "orta"
                w in setOf("en", "ekranın", "ekrandaki", "köşedeki", "köşeye", "köşe", "düğmeye", "düğme", "simgeye", "şeye", "yere", "butona", "ki", "tuşa") -> {}
                else -> return null
            }
        }
        if (col.isEmpty() && row.isEmpty()) return null
        return when {
            col.isEmpty() -> if (row == "orta") "orta" else row
            row.isEmpty() || row == "orta" -> col
            else -> "$col-$row"
        }
    }

    /** "ekrandaki dur yazısına", "giriş yap butonuna", "dur a" -> tıklanacak yazı. */
    private fun clickLabel(words: List<String>): String {
        val lead = setOf("ekrandaki", "ekranda", "şu", "bu", "şuradaki", "oradaki", "üstteki", "alttaki", "en", "tam")
        val tail = setOf("yazısına", "yazısı", "yazıya", "yazana", "yazan", "yazılı", "yazılana", "düğmesine", "butonuna", "düğmeye",
            "butona", "tuşuna", "tuşa", "simgesine", "ikonuna", "şuna", "yere", "kısma", "kısmına", "seçeneğine", "sekmesine", "linkine", "bağlantısına")
        val leadF = lead.map { Text.fold(it) }.toSet(); val tailF = tail.map { Text.fold(it) }.toSet()
        var w = words.dropWhile { Text.fold(it) in leadF }
        while (w.isNotEmpty() && (Text.fold(w.last()) in tailF || w.last() in setOf("a", "e", "ya", "ye", "na", "ne", "ın", "in"))) w = w.dropLast(1)
        return w.joinToString(" ")
    }

    /** Kısa video uygulaması niyeti: "tiktoka git, ben dur diyene kadar teker teker kaydır", "youtube shorts aç". */
    private fun feed(n: String): List<Command>? {
        val target = when {
            "shorts" in n || "şort" in n -> Command("open_url", SHORTS_URL)
            Regex("\\btik ?tok").containsMatchIn(n) -> Command("open_app", "tiktok")
            "reels" in n -> Command("open_app", "instagram")
            else -> null
        }
        val wantsSwipe = Regex("kaydır|geç|ilerle|kaydırmaya").containsMatchIn(n)
        val auto = wantsSwipe && AUTO_HINT.containsMatchIn(n)
        if (auto) {
            val sec = SEC_EVERY.find(n)?.groupValues?.get(1)?.toInt()?.coerceIn(2, 600)
            return listOfNotNull(target, Command("autoswipe", sec?.toString() ?: "end"))
        }
        if (target != null && target.verb == "open_url" && !wantsSwipe && Regex("aç|git|gir|başlat|izle|göster|\\bvideo").containsMatchIn(n)) return listOf(target)
        if (target != null && wantsSwipe && Regex("(?<![\\p{L}])(?:aç|git|gir)(?![\\p{L}])").containsMatchIn(n)) {
            return listOf(target, Command("wait", "3"), Command("swipe", "next 1 2"))
        }
        return null
    }

    /** Uzun cümlelerde bile kesin olan niyetler (kısa video akışı) — yapay zekâya gerek yok. */
    fun strong(text: String): List<Command>? = clean(text).takeIf { it.isNotEmpty() }?.let { feed(Text.normalize(it)) }

    /** Hiçbir kalıba uymayan cümle için en olası işi tahmin eder (anahtar sözcüklerle). Hiç ipucu yoksa null. */
    fun guess(text: String): List<Command>? {
        val n = Text.normalize(clean(text))
        if (n.isEmpty()) return null
        val words = n.split(" ")
        fun has(vararg w: String) = w.any { k -> words.any { it.startsWith(k) } }
        return when {
            has("kaydır", "kaydir") && has("sağ") -> listOf(Command("scroll", "right"))
            has("kaydır", "kaydir") && has("sol") -> listOf(Command("scroll", "left"))
            has("kaydır", "kaydir") && has("yukarı") -> listOf(Command("scroll", "up"))
            has("kaydır", "kaydir", "sonraki", "geç") && has("video", "short", "reel") -> listOf(Command("swipe", "next 1 2"))
            has("kaydır", "kaydir") -> listOf(Command("scroll", "down"))
            has("durdur", "duraklat") -> listOf(Command("media", "pause"))
            has("ses") && has("aç", "artır", "yükselt") -> listOf(Command("volume", "up 3"))
            has("ses") && has("kıs", "azalt", "düşür") -> listOf(Command("volume", "down 3"))
            has("geri") -> listOf(Command("nav", "back"))
            has("ana") && has("ekran", "sayfa") -> listOf(Command("nav", "home"))
            else -> {
                val i = words.indexOfLast { it in OPEN_VERBS || it.startsWith("aç") }
                if (i >= 1) {
                    val name = words.take(i).filter { it !in FILLERS }.takeLast(2).joinToString(" ")
                    if (name.isNotEmpty()) listOf(Command("open_app", APP_ALIAS[name] ?: name)) else null
                } else null
            }
        }
    }

    /** Virgülsüz birleşik cümleleri fiil sınırlarından böler: "ana ekrana git sağa kaydır". */
    private fun clauses(piece: String): List<Command>? {
        clause(piece)?.let { return it }
        val t = piece.split(" ")
        for (k in 1 until t.size) {
            if (t[k - 1] !in VERB_ENDS) continue
            val left = clause(t.take(k).joinToString(" ")) ?: continue
            val right = clauses(t.drop(k).joinToString(" ")) ?: continue
            return left + right
        }
        return null
    }

    /** Bir uygulamanın İÇİNDE ekranla etkileşim isteyen cümleler: kural eşleştirmesi yanlış tahmin eder, ajana bırakılır. */
    private fun inAppUi(n: String): Boolean {
        val w = n.split(" ")
        if (w.size < 3) return false
        if (Regex("(?<![\\p{L}])(?:kutu|kutucuğ|çubuğ|çubuk|alan|yazı alan|arama)\\p{L}*\\s.*(?<![\\p{L}])(?:yaz|ara|bul)$").containsMatchIn(n) && w.last() in setOf("yaz", "ara", "bul")) return true
        val first = w[0]
        return Regex("^\\p{L}{3,}(?:da|de|ta|te)$").matches(first) && first !in setOf("youtubeda", "youtubeta", "googleda", "ytde") && SITE_SUFFIX.matchEntire(first) == null &&
            w.last() in setOf("ara", "bul", "yaz", "tıkla", "bas", "aç", "kapat", "aç", "seç")
    }

    private fun clause(n0: String): List<Command>? {
        val n = n0.split(" ").filter { it !in FILLERS }.mapIndexed { i, w -> if (i == 0) SITE_SUFFIX.matchEntire(w)?.groupValues?.get(1) ?: w else w }.joinToString(" ")
        if (n.isEmpty()) return null
        if (inAppUi(n)) return null   // "ayarlarda arama kutucuğuna X yaz" gibi uygulama içi işler: ekranı gören ajan çözer
        if (n in setOf("ekranda ne var", "ekranı oku", "ekranda neler var", "ekrana bak")) return listOf(Command("screen_read"))
        ORDINAL.matchEntire(n)?.let { m ->
            val w = m.groupValues[1].ifEmpty { m.groupValues[2] }
            val k = ORD_WORDS[w] ?: w.toIntOrNull()
            if (k != null && k in 1..30) return listOf(Command("click_nth", k.toString()))
        }
        MEDIA[n]?.let { return listOf(Command("media", it)) }
        WAIT_RE.matchEntire(n)?.let { return listOf(Command("wait", it.groupValues[1].toInt().coerceIn(1, 10).toString())) }
        MAPS_DIR.matchEntire(n)?.let { m ->
            var d = m.groupValues[1].trim().split(" ").filter { it !in setOf("ya", "ye", "a", "e", "'ya", "'ye") }.joinToString(" ")
            d = d.replace(Regex("(?<=\\p{L}{4})[''’]?(?:ya|ye)$"), "")
            if (d.isNotEmpty()) return listOf(Command("open_url", "https://www.google.com/maps/dir/?api=1&destination=" + java.net.URLEncoder.encode(d, "UTF-8")))
        }
        NEAREST.matchEntire(n)?.let { return listOf(Command("open_url", "https://www.google.com/maps/search/?api=1&query=" + java.net.URLEncoder.encode("en yakın " + it.groupValues[1], "UTF-8"))) }
        zoneTap(t0 = n)?.let { return listOf(Command("tap_zone", it)) }
        when (n) {
            "sağa kaydır", "sağa kaydır ekranı", "ekranı sağa kaydır", "sağa geç" -> return listOf(Command("scroll", "right"))
            "sola kaydır", "ekranı sola kaydır", "sola geç" -> return listOf(Command("scroll", "left"))
            "feneri aç", "el fenerini aç", "fener aç", "flaşı aç", "ışığı aç", "feneri yak" -> return listOf(Command("torch", "on"))
            "feneri kapat", "el fenerini kapat", "fener kapat", "flaşı kapat", "ışığı kapat", "feneri söndür" -> return listOf(Command("torch", "off"))
            "ekranı kilitle", "telefonu kilitle", "kilitle", "ekranı kapat", "kilitle telefonu", "telefonu kapat", "telefonu uyut" -> return listOf(Command("nav", "lock"))
            "sesi sıfırla", "sesi en aza indir", "sesi sonuna kadar kıs" -> return listOf(Command("volume", "set 0"))
            "sesi tamamen kapat", "telefonu sessize al", "telefonu sessize çevir" -> return listOf(Command("media", "mute"))
            "saati göster", "saat kaç şimdi", "saate bak" -> return listOf(Command("say", "Saat %02d:%02d".format(now().hour, now().minute)))
            "şarkıyı değiştir", "şarkı değiştir", "başka şarkı", "başka bir şarkı aç", "bunu geç şarkıyı" -> return listOf(Command("media", "next"))
            "bir önceki videoya dön", "önceki videoya dön", "önceki videoya geç", "bir önceki videoya geç", "bir önceki videoya git", "geri video", "yukarı video" -> return listOf(Command("swipe", "prev 1 2"))
            "beğen", "videoyu beğen", "bunu beğen" -> return listOf(Command("click_text", "beğen"))
            "abone ol", "kanala abone ol" -> return listOf(Command("click_text", "abone ol"))
            "yorumlara bak", "yorumları aç", "yorumları göster", "yorumlar" -> return listOf(Command("click_text", "yorum"))
            "ekranda ne yazıyor", "ekranda ne yazıyor bana", "ekrandakini oku", "okuyabilir misin ekranı", "ekranı okur musun", "ekranda ne görüyorsun" -> return listOf(Command("screen_read"))
            "hızlı ayarlar", "hızlı ayarları aç", "kontrol merkezi" -> return listOf(Command("nav", "quick_settings"))
            "bunu kapat", "kapat", "pencereyi kapat", "geri gel" -> return listOf(Command("nav", "back"))
            "uygulamayı kapat", "uygulamadan çık", "çık" -> return listOf(Command("nav", "home"))
            "enter", "entera bas", "enter bas", "aramayı yap", "ara butonuna bas" -> return listOf(Command("nav", "enter"))
        }
        ALARM2.matchEntire(n)?.let { m ->
            var h = m.groupValues[2].toInt(); val mi = m.groupValues[3].ifEmpty { "0" }.toInt()
            if (m.groupValues[1] in setOf("akşam", "gece") && h in 1..11) h += 12
            if (m.groupValues[1] in setOf("öğlen", "öğle") && h in 1..5) h += 12
            if (h < 24 && mi < 60) return listOf(Command("alarm", "%02d:%02d".format(h, mi)))
        }
        ALARM.matchEntire(n)?.let { m ->
            var h = m.groupValues[2].toInt(); val mi = m.groupValues[3].ifEmpty { "0" }.toInt()
            if (m.groupValues[1] in setOf("akşam", "gece") && h in 1..11) h += 12
            if (m.groupValues[1] in setOf("öğlen", "öğle") && h in 1..5) h += 12
            if (h < 24 && mi < 60) return listOf(Command("alarm", "%02d:%02d".format(h, mi)))
        }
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
        if (t.size >= 2 && t.last() in setOf("tıkla", "bas", "dokun", "tıklat") && POSITIONAL.containsMatchIn(t.dropLast(1).joinToString(" "))) return null
        if (t.size >= 2 && t.last() in setOf("tıkla", "bas", "dokun", "tıklat")) {
            val name = clickLabel(t.dropLast(1))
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
            val q0 = rest.filter { it !in QFILL }
            val q = q0.filter { it !in GENERIC_MUSIC }.joinToString(" ")
            if (q.isEmpty() && q0.isNotEmpty() && QSITES.getValue(t[0]) == "sp") return PLAY_SOMETHING        // "spotifydan şarkı aç": arama yapma, bir şey çal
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
        if (t.last() in setOf("aç", "izle", "oynat") && (t.first() in PRONOUNS || POSITIONAL.containsMatchIn(n))) return null   // "şunu aç", "en üstteki videoyu aç": ekrana bakmak gerekir
        if (t.size >= 2 && t.last() in setOf("aç", "izle", "oynat") && t.any { it.startsWith("video") } || (t.size >= 2 && t.last() == "izle")) {
            val q = t.filter { it !in QFILL }.joinToString(" ")
            if (q.isNotEmpty()) return listOf(Command("yt_search", q))
        }
        if (t.isNotEmpty() && t.last() in setOf("aç", "çal", "oynat", "başlat", "dinle") && t.dropLast(1).isNotEmpty() && t.dropLast(1).all { it in GENERIC_MUSIC }) return PLAY_SOMETHING
        if (t.size >= 2 && t.last() == "çal") {
            val body = t.dropLast(1)
            val q = (body.indexOf("aç").takeIf { it in 0 until body.size - 1 }?.let { body.drop(it + 1) } ?: body).joinToString(" ")
            return listOf(Command("open_url", "https://open.spotify.com/search/" + java.net.URLEncoder.encode(q, "UTF-8")))
        }
        if (t.size >= 2 && t.last() in OPEN_VERBS && t.first() !in PRONOUNS) {
            var name = t.dropLast(1).joinToString(" ").removeSuffix(" uygulamasını").removeSuffix(" uygulaması").removeSuffix(" uygulamasi")
            name = name.trim()
            name = APP_ALIAS[name] ?: name
            if (SETTING_TOGGLE.containsMatchIn(name) || name.split(" ").let { w -> w.size >= 2 && w[0].length > 5 && Regex("(?:da|de|ta|te)$").containsMatchIn(w[0]) }) return null   // ayar anahtarı: ekranı gören yapay zekâ halleder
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

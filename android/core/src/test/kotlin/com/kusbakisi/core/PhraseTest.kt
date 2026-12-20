package com.kusbakisi.core

import org.junit.runner.RunWith
import org.junit.runners.Parameterized
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** Devir ve mevcut test örnekleriyle yazılı varyasyonlar. Mikrofon veri kümesi değildir. */
@RunWith(Parameterized::class)
class PhraseTest(private val phrase: String, private val expected: Command) {
    @Test fun localRoute() {
        assertEquals(listOf(expected), Router().route(phrase))
        assertTrue(Safety.check(expected).action != Action.DENY)
    }

    companion object {
        @JvmStatic @Parameterized.Parameters(name = "{index} • {0}")
        fun cases(): Collection<Array<Any>> {
            val rows = mutableMapOf<String, Command>()
            fun add(verb: String, arg: String, examples: String) {
                for (phrase in examples.split("|")) {
                    check(rows.put(phrase, Command(verb, arg)) == null) { phrase }
                }
            }
            add("nav", "back", "geri|geri git|geri dön|bunu kapat|Kuş, geri dön|geri don|şimdi geri dön|lütfen geri git")
            add("nav", "home", "ana ekran|ana ekrana git|ana ekrana dön|ana sayfa|hemen ana ekrana dön|Kuş ana ekran")
            add("nav", "recents", "son uygulamalar|açık uygulamalar|uygulamaları göster")
            add("nav", "notifications", "bildirimleri aç|bildirimleri göster|bildirim paneli")
            add("nav", "screenshot", "ekran görüntüsü al|hemen ekran görüntüsü al")
            add("media", "pause", "duraklat|videoyu duraklat|videoyu durdur|müziği durdur|müziği duraklat|şarkıyı durdur|şarkıyı duraklat")
            add("media", "play", "devam et|devam|oynat|videoyu oynat|müziği çal|müziği aç|videoyu devam ettir")
            add("media", "next", "sonraki şarkı|sonraki parça|şarkıyı geç|sıradaki şarkı|bir sonraki şarkı")
            add("media", "prev", "önceki şarkı|önceki parça|bir önceki şarkı")
            add("media", "mute", "sesi kapat|sessize al|kuş sessize al")
            add("media", "unmute", "sesi aç|hemen sesi aç")
            add("volume", "up 5", "sesi artır|sesi yükselt")
            add("volume", "down 5", "sesi kıs|sesi azalt|sesi kis")
            add("volume", "up 3", "sesi biraz artır|lütfen sesi biraz artır")
            add("volume", "down 3", "sesi biraz kıs|Kuş, sesi biraz kıs")
            add("volume", "set 30", "sesi yüzde 30 yap|sesi yüzde otuz yap|sesi %30 yap")
            add("volume", "set 75", "sesi yüzde yetmiş beş yap|sesi yüzde 75 yap")
            add("swipe", "next 1 2", "sonraki video|sıradaki video|sonraki short|bir sonraki video|sonrakine geç|diğer video")
            add("swipe", "prev 1 2", "önceki video|bir önceki video|önceki short")
            add("swipe", "next 5 4", "beş video kaydır dört saniyede bir|5 video kaydır 4 saniyede bir")
            add("scroll", "right", "ekranı sağa kaydır|sağa kaydır|saga kaydir|ekrani saga kaydir|şimdi sağa kaydır")
            add("scroll", "left", "ekranı sola kaydır|sola kaydır|sola kaydir|sola kaydr")
            add("scroll", "up", "yukarı kaydır|yukarı çık|yukari kaydir|ekranı yukarı kaydır")
            add("scroll", "down", "kaydır|aşağı kaydır|aşağı in|ekranı aşağı kaydır|asagi kaydir")
            add("yt_search", "enes batur", "youtube'dan enes batur aç|youtubedan enes batur aç|youtube dan enes batur ara|enes batur videosu aç|YouTube'da Enes Batur izle")
            add("yt_search", "kedi", "kedi izle|YouTube'da kedi ara|yutubdan kedi aç|kedi videosu aç|You Tube'dan kedi izle")
            add("yt_search", "gumball", "bana gumball videoları aç|youtube'dan bana gumball videoları aç")
            add("search", "fatsa hava durumu", "fatsa hava durumu ara|Google'da Fatsa hava durumu ara")
            add("open_url", "https://open.spotify.com/search/tarkan", "tarkan çal|spotify'da tarkan çal|spotifydan tarkan aç|spotifydan tarkan şarkısı aç|spotifyı aç tarkan çal")
            add("open_app", "youtube", "YouTube'u aç|youtube aç|youtube'a gir|youtube başlat|youtube uygulamasını aç")
            add("open_app", "whatsapp", "WhatsApp'ı aç|whatsapp aç|vatsap aç")
            add("open_app", "kamera", "kamera aç|kamerayı aç|kameraya gir")
            add("open_app", "hesap makinesi", "hesap makinesi aç|hesap makinesini aç")
            add("open_app", "ayarlar", "ayarları aç|ayarlar aç|ayarlara gir")
            add("open_app", "spotify", "Spotify uygulamasını aç|spotify aç|Spotify'ı aç")
            add("open_app", "tiktok", "TikTok'a git|tiktok aç|tik tok aç")
            add("click_text", "giriş yap", "Giriş yap yazanı tıkla|Giriş yap'a bas")
            add("click_text", "gönder", "gönder butonuna bas|gönder yazanı tıkla")
            add("pick", "video 2", "ikinci videoyu aç|2. videoyu aç|ikinci videoyu oynat")
            add("pick", "result 1", "birinci sonucu aç|ilk sonucu aç")
            add("pick", "focus", "şuna tıkla|şuna bas|buna tıkla|bunu seç")
            add("read", "screen", "ekranda ne var|ekranı oku|ekranı göster|düğmeleri listele")
            add("read", "message", "mesajı oku|son mesajı oku|mesajları oku|mesajımı oku")
            add("choices", "", "seçenekleri göster|düğmeleri numarala|ekranı numarala")
            add("choose", "2", "ikiye bas|2'ye bas|2 numaraya bas")
            add("shorts", "", "Shorts'a gir|Shorts aç|YouTube Shorts aç")
            add("learning", "show", "öğrendiklerini göster|sık kullandıklarım")
            add("learning", "suggest", "şimdi ne açayım|uygulama öner")
            add("learning", "clear", "hepsini sil|öğrendiklerini sil")
            add("note_list", "", "notlarımı oku|notlarımı göster|notlarımı listele|notları oku")
            add("note_add", "Süt al", "not al: Süt al|nota ekle: Süt al|not düş: Süt al")
            add("type", "Merhaba", "yaz: Merhaba|şunu yaz: Merhaba|yazı yaz: Merhaba")
            add("later", "600 media mute", "10 dakika sonra sesi kapat|on dakika sonra sesi kapat")
            add("later", "120 notify Ders", "2 dakika sonra hatırlat: Ders|iki dakika sonra hatırlat: Ders")
            add("app_action", "chrome tab", "Chrome'da yeni sekme aç|Chrome yeni sekme aç")
            add("app_action", "youtube skip", "reklamı geç|reklam geç|YouTube'da reklamı geç")
            add("app_action", "whatsapp read", "WhatsApp'ta mesajı oku|WhatsApp son mesajı oku")
            add("app_action", "spotify pause", "Spotify'da duraklat|Spotify duraklat")
            check(rows.size >= 150)
            return rows.map { arrayOf(it.key, it.value) }
        }
    }
}

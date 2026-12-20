# Kuş Bakışı Android — SON DURUMDA ne olacak (hedef ürün)

Bu dosya `ASTRA_ANDROID_PROMPT.md` ile birlikte okunur. Bu, işin bitince kullanıcının elinde olması gereken ürünün tarifidir. Eksik kalan her şey "yapılmadı" diye açıkça yazılır.

## Tek cümle
Kullanıcı telefona Türkçe, doğal ve çok adımlı konuşur ("YouTube'u aç, enes batur'un son videosunu bul, ikincisini aç, sonra sesi kıs"); telefon bunu ~1 sn içinde (basit işler) ya da birkaç sn içinde (karmaşık işler) yapar; yaptığı şeyi sesli ve yazılı söyler; riskli işte sorar; "dur" derse her şey durur.

## Kullanıcının günlük deneyimi
1. **Her an hazır**: "Kuş" uyandırma kelimesi (foreground service, pil dostu) ya da ekranda kayan küçük düğme/hızlı ayar kutusu. Uygulamayı açmaya gerek yok.
2. **Hızlı**: Kalıplarla çözülen işler modele gitmez. Gerekirse Gemini flash‑lite → Groq; sonuçlar önbelleğe alınır. Hedef: basit iş < 1 sn, LLM'li iş < 3 sn.
3. **Her uygulamayı kullanır**: Ekranı erişilebilirlik ağacından yerelde okur ("ekranda ne var", "ikinci sonucu aç", "Giriş yap'a bas"), kaydırır, yazar, geri/ana ekran/son uygulamalar. Bilmediği ekranda gözlem döngüsüyle adım adım ilerler (en çok 15 adım, her adımda durdurulabilir).
4. **Uygulamaya özel hızlı yollar**: YouTube/Shorts/TikTok/Reels (kaydır, beğen‑onaylı, kanal aç, reklam geç), Spotify, WhatsApp/Instagram/Telegram (okuma; gönderme her zaman onaylı), Chrome (sekme, arama), Harita (yol tarifi), Kamera/Ayarlar kısayolları, Claude/ChatGPT uygulamasına soru sorma (onaylı).
5. **Beni tanır (yalnız izinle)**: Alışkanlık öğrenme varsayılan KAPALI. Açılırsa yalnız "hangi uygulama, hangi saat/gün" cihazda saklanır; ekran/mesaj/kişi/konum/parola asla. "Şimdi ne açayım" önerir, kendi başına işlem yapmaz. "Öğrendiklerini göster" ve "hepsini sil" vardır. Kısa yollar: "her zamanki modum", "akşam modu".
6. **Rutinler/modlar**: "ders modu: sesi kapat, rahatsız etme aç, Notlar'ı aç" gibi kayıtlı komut dizileri (her adım yine güvenlik denetiminden geçer). Zamanlayıcı/hatırlatma/pomodoro süreç ölse de çalışır (WorkManager/AlarmManager).
7. **PC ile bağlantı**: "bilgisayarda X yap" → kullanıcının kendi Windows Kuş Bakışı'na yerel ağ ya da kendi GitHub deposu üzerinden kimlik doğrulamalı komut; PC'deki onay kuralları aynen geçerli.
8. **Arayüz**: Büyük mikrofon düğmesi, canlı konuşma dökümü, "ne yaptım" geçmişi, tek dokunuşla "Dur", ayarlar (API anahtarları, öğrenme aç/kapa, onaylar, uyandırma kelimesi, ses). Türkçe, sade, koyu/açık tema.

## Başarı ölçütleri (ölçülebilir olsun)
- Router testleri: gerçek telefondan toplanan en az 150 Türkçe cümle ve doğru komut karşılıkları, yeşil.
- Güvenlik testleri: parola/kart/TC, ödeme/gönder/sil/ayar/indirme onayı, model kaynaklı reddedilen adımın planı durdurması, ekran içeriğinin eğitimde veri kullanan sağlayıcıya gitmemesi — hepsi testle kanıtlı.
- `gradle :core:test` yeşil, `gradle :app:assembleDebug` başarılı, APK boyutu makul (< 10 MB).
- Gerçek telefonda denenmemiş hiçbir madde "çalışıyor" diye yazılmaz; `ANDROID_ASTRA.md` içinde "test edilen / edilemeyen / telefonda denenecekler" üç liste halinde.

## Asla olmayacaklar
Parola/kart/kimlik yazma‑okuma; sessiz para/mesaj/silme; arama ve SMS; ekran içeriğini eğitimde veri kullanan servise gönderme; anahtarı depoya koyma; kullanıcıya haber vermeden öğrenme/kayıt; "dur"u yok sayma.

## Ürün adı ve ruhu
Kuş Bakışı = telefonun üstünden bakıp kullanıcının yerine işleri yapan, hızlı, ücretsiz, Türkçe konuşan, kullanıcıya hesap veren ajan. Kuzgun AI sesli asistanına ileride bağlanabilecek şekilde çekirdek (`core`) Android'den bağımsız kalmalı.

## Kullanıcının açık örnekleri (20 Aralık, birebir karşılanmalı)
- "Anlayamadım" DEMESİN: cümleyi bütün olarak alıp niyeti çıkarsın ve direkt işe başlasın (kalıp → yapay zekâ → anahtar sözcük tahmini sırasıyla; ancak hiçbir ipucu yoksa kısa bir soru).
- "Ekranı sağa kaydır / sola kaydır": ekranda bir şey olmasa bile parmak hareketini yapsın.
- "TikTok'a git, TikTok'tan teker teker ben dur diyene kadar video kaydır" → TikTok'u aç, sürekli kaydır, "dur" deyince dursun.
- "YouTube'a gir, YouTube Shorts'tan bir video aç" → Shorts'u aç. "Shorts'ta dur diyene kadar kaydır" → sürekli kaydır; ideali video BİTİNCE kaydırmak (bitişi algılayabiliyorsan), değilse ayarlanabilir aralık.
- "Shorts'a gir, ben kaydır dedikçe kaydır" → eller serbest sürekli dinleme; her "kaydır" bir sonraki videoya geçirsin; uygulama kendi sesini komut sanmasın.
- Telefon üzerinde "her türlü müdahale": hangi uygulama açıksa ekranı okuyup istediğini yapsın (güvenlik kuralları aynen geçerli).
Claude bunların ilk sürümünü `android-claude` dalında v0.7 olarak yaptı (router + ajan döngüsü + eller serbest); sen kendi yaklaşımını geliştir, karşılaştırılacak.

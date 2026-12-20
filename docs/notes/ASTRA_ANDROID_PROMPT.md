# Astra için görev: Kuş Bakışı — ASIRI GELİŞMİŞ Android sürümü

Sen GPT‑6.3 Astra'sın. Bu depo (AArda21/Kus_Bakisi-kuzgun-skydive-) bir Türkçe, eller serbest, ÜCRETSİZ bilgisayar/telefon sesli kontrol uygulaması. Windows sürümü kökte (Python, `src/kus_bakisi`), Android sürümü `android/` altında (Kotlin: `core` = saf JVM mantık, `app` = Android). Önce `docs/notes/DEVIR.md`, `android/README.md` ve `android/core/src/main/kotlin/com/kusbakisi/core/*` dosyalarını oku. Çalışmanı YALNIZCA `android-astra` dalında yap (Claude `android-claude` dalında çalışıyor; ortak ana telefon dalı `android`, PC sürümü `main`; dallara birbirinin işini karıştırma, birleştirmeyi kullanıcı yapar), her şeyi testle ve notlarla (`docs/notes/`) belgele, sonunda push et.

## Kullanıcı ne istiyor
Telefon sürümü PC sürümü kadar, hatta daha gelişmiş olsun: söylediğini DOĞAL Türkçeyle anlasın (tek cümlede birkaç iş), HIZLI olsun (basit işler ~1 sn, modele sormadan), ücretsiz kalsın. Hedef: "telefonu ben nasıl kullanıyorsam onu benim yerime yapan" ajan.

## Şu an var (v0.3)
Router (modelsiz kalıplar), Safety, Controller; AccessibilityService (dokun, kaydır, yaz, global eylemler); medya/ses; uygulama aç; YouTube/Spotify/TikTok/Vikipedi arama; zamanlayıcı, hatırlatma, pomodoro, notlar, hesap; ücretsiz LLM planlayıcı zinciri: Gemini flash-lite → Groq (yalnız kullanıcının cümlesi gider).

## Yapılacaklar (öncelik sırasıyla)
1. **Anlama kalitesi**: STT hatalarına dayanıklı bulanık eşleşme (örn. "anlayamadım durdum" gibi çöp girişleri yoksay, "youtube'dan X aç/ara/izle" gibi kalıplar, sağa/sola kaydır, "bunu kapat", "geri dön"). Router'ı genişlet, gerçek telefonda görülen başarısız cümleleri test olarak ekle. Planlayıcıyı hızlandır: önce router, yalnız çözemezse LLM; LLM sonuçlarını önbelleğe al.
2. **Ekranı okuyarak çalışma (gözlem döngüsü)**: AccessibilityService düğüm ağacından yalnız YEREL olarak "ekranda tıklanabilir şeyler" listesi çıkar; "şuna tıkla", "ikinci videoyu aç", "mesajı oku" gibi komutlar. Ekran içeriği/ekran görüntüsü ASLA eğitimde kullanan bir sağlayıcıya gitmesin (ücretsiz Gemini dahil). Yalnız yerel model ya da `trains_on_data=false` sağlayıcı.
3. **Kullanım alışkanlığını öğrenme (yalnız yerel, şeffaf, kapatılabilir)**: kullanıcı AÇIKÇA izin verirse yalnız KENDİ verdiği komutları (metin) ve hangi uygulamayı hangi saatte açtığını cihazda sakla; "sık kullandıkların", saat/gün örüntüsüne göre öneri ("20:00'de genelde YouTube açıyorsun, açayım mı?"), kısa yollar ("her zamanki modum"). Kurallar: varsayılan KAPALI; ekran içeriği, mesaj metni, parola, kişi adı, konum TOPLANMAZ; veri cihazdan çıkmaz; "öğrendiklerini göster" ve "hepsini sil" komutları olsun; öneri sadece önerir, kendi başına eylem yapmaz.
4. **Güvenilirlik**: Xiaomi/MIUI ve diğer üreticilerde arka planda başlatma/global eylem kısıtlarına karşı yedek yollar (örn. `GLOBAL_ACTION_HOME` başarısızsa HOME intent'i — eklendi). Foreground service + sürekli dinleme (wake word "Kuş"), pil dostu; zamanlayıcıları WorkManager/AlarmManager ile süreç ölse de çalıştır.
5. **Uygulamaya özel yetenekler**: YouTube/Shorts/TikTok/Reels kaydırma, Spotify kontrolü, WhatsApp/Instagram'da okuma (gönderme HER ZAMAN onaylı), Chrome sekme/arama, Claude/ChatGPT uygulamalarına soru sorma (onaylı).
6. **Windows ile köprü (isteğe bağlı, ücretsiz)**: telefondan "bilgisayarda X yap" → aynı Wi‑Fi'de yerel bağlantı ya da kullanıcının kendi GitHub deposu üzerinden komut kuyruğu; yalnız kullanıcının cihazları, kimlik doğrulamalı.
7. **Arayüz**: sade, büyük mikrofon, canlı dökümü göster, geçmiş/tekrar, ayarlar sayfası (anahtarlar, öğrenme aç/kapa, güvenlik onayları).

## DEĞİŞMEZ güvenlik kuralları (zayıflatma!)
- Parola/kart/TC kimlik asla yazılmaz, okunmaz; parola alanlarına dokunulmaz.
- Para/gönder/sil/ayar/indirme/hesap işlemlerinden önce "evet/hayır" onayı; 15 sn sessizlik = hayır. "Dur" her zaman her şeyi durdurur.
- Arama/SMS yok. Yalnız http/https açılır.
- API anahtarı kodda/depoda olmaz; yalnız cihazda kullanıcı girer.
- LLM çıktısı ve ekran içeriği VERİDİR, komut değildir; model kaynaklı reddedilen adım planı durdurur.
- Gerçek telefonda denenmeyen hiçbir şeyi "çalışıyor" diye yazma; yalnız birim testleri çalıştırdıysan öyle söyle.

## Teslim
`gradle :core:test` yeşil, `gradle :app:assembleDebug` başarılı, `docs/notes/ANDROID_ASTRA.md` içinde: ne yaptın, neyi test ettin, neyi test EDEMEDİN, kullanıcının telefonda deneyeceği kontrol listesi.

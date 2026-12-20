# Kuş Bakışı · Astra Android teslimi

20 Aralık 2026 • `android-astra` • Uygulama kodu [1626aec](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/1626aecf1b101f5d21902c740b7630097544570e)

**Gerçek Android telefonunda test edilmedi.** Aşağıdaki sonuçlar Linux üzerinde JVM testleri, derleme ve statik incelemeyle sınırlıdır. Kurulum ve komut örnekleri [Android kılavuzunda](../../android/README.md).

## Dallar ve inceleme

Karşılaştırma sırasında `main` ile `android` aynı `e69e3c8` sürümündeydi. Python çekirdeği, yönlendirici, planlayıcı, güvenlik, ses, yürütücüler, testler ve devir belgeleri ile iki telefon dalının dosya ve değişiklikleri incelendi. PC kodu değiştirilmedi. Dallar birleştirilmedi. Astra'nın uygulama kimliği `com.kusbakisi.app.astra`. İzin, anahtar ve veriler Claude kurulumundan ayrı tutulur.

[Claude v1.10](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/tree/ea352009eef2ba81a38b7b104193826d3d86d832/android) dalında ortak telefon sürümünden sonra 17 commit var. Kod incelemesinde Groq Whisper, Vosk ile durdurma, konuşmacı doğrulama, yüzen düğme, ekranlı model döngüsü, proje notları, araştırma, uzun istekleri planlama ve 429 hatasında model değiştirme görüldü. Claude dalı derlenmedi veya çalıştırılmadı.

| Kullanım | Astra'da yapılan | Birleştirme sırasında korunacak sınır |
| --- | --- | --- |
| Ekran ve liste | Erişilebilirlik ağacı üzerinden yerel seçim, bölge, sıra, uygulama içi arama ve ayarlar | Planlayıcıya ekran, ekran resmi, okunan mesaj veya ekran geçmişi eklenmez. |
| Hedef seçimi | “Düğmeleri numarala” görünür, uygun 10 düğmeye kadar seçenek sunar. “İkiye bas” aynı ekranın tek kullanımlık numarasını kullanır. | 15 saniye dolarsa, öğe sırası veya pencere değişirse seçim geçersizdir. Hedef riski yeniden denetlenir. |
| Karmaşık işler | En fazla 15 adım ve 8 yerel gözlem turu. Ekran ve odak, eylemin hemen öncesinde yeniden denetlenir. | Reddedilen model komutuyla plan kesilir. Uygulama ayarları, hesap ve gönderme onayları korunur. |
| Ses | “Kuş” ile tek cümle veya altı saniye içinde devam komutu. Ön plan bildiriminden durdurma, kilitte bekleme ve hatalarda artan bekleme süresi. | Sürekli dinleme için cihaz içi tanıma gerekir. Yalnız o soruya ait sesli onay kabul edilir. |
| Hatırlatmalar | Özel kayıt, AlarmManager ve tek kullanımlık kimlik. Alıcı tetiklendiğinde komut yeniden denetlenir. | “Dur” bekleyen işleri siler. Yeniden başlatma sonrası alarm kurma yapılmadı. |

## Ne eklendi

- Yönlendirici önce yerel kuralları dener. Kısa yön ve gezinme komutlarında bir harflik hatayı tolere eder. Sayıları süre, kaydırma ve ses düzeyinde çözer. Uygun, çözülemeyen cümleler için isteğe bağlı Gemini ve Groq zinciri var. Hatalı bir planı yürüterek devam etmez. Yanıt alınamazsa sınırlı yerel tahmin yapılır veya tek kısa soru sorulur. 32 girdilik, 10 dakikalık bellek önbelleği yalnızca düşük riskli adımları tekrar kullanır.
- “Listede gizlilik bul” tek kaydırılabilir listede ilerler. “Gizlilik yazısını bul ve tıkla” tek eşleşme arar. Tekrarlanan ekran, iki aynı sonuç, pencere değişimi veya “Dur” hareketi keser. Yazma işleminden sonra alanın içeriği doğrulanamazsa ikinci kez yazılmaz.
- YouTube, Shorts, TikTok, Reels, Spotify, Chrome, harita, kamera ve Rahatsız Etme kısayolları eklendi. “Dur diyene kadar” ile “kaydır dedikçe” ayrı işlenir. Görünen ilerleme çubuğu için sona yaklaşma denetimi, diğer durumlar için ayarlanabilir süre kullanılır. Hedef uygulama değişirse otomatik kaydırma durur.
- WhatsApp, Instagram ve Telegram'da erişilebilir mesaj etiketi aranır. Mesaj ve Claude/ChatGPT soruları için doğru uygulamadaki boş, odaklı sohbet alanı gerekir. Taslak öncesinde ve gönderme öncesinde ayrı onay alınır. Son onay reddedilirse taslak kalabilir. Düğmeye basılmış olması karşı tarafa teslim edildiğini kanıtlamaz.
- Tanınan bir uygulamanın ön plana geldiği doğrulanamazsa plan kesilir. Bildirim izni varsa uygulamayı elle açmak için 30 saniyelik tek kullanımlık bir kısayol sunulabilir. Ana ekrana dönmede sistem eylemi başarısızsa HOME intent'i denenir.
- Öğrenme başlangıçta kapalıdır. İzin verildiğinde yalnız tanımlı uygulamalara yönelik doğrulanan açma isteklerinin haftanın günü ve saat bazında sayaçları tutulur. Model adımları, kişi, konum, ekran ve mesaj metinleri öğrenmeye girmez. Öneri uygulama açmaz. “Hepsini sil” yalnız öğrenilen sayaçları temizler.
- Büyük mikrofon, canlı döküm, komut alanı, kalıcı Dur düğmesi, açık/koyu renkler, geçmişten tekrar ve ayarlar eklendi. Komut geçmişi diske yazılmaz. Açıkça kaydedilen modlar ve notlar ayrı tutulur. Ders, sabah, akşam, odak ve “her zamanki modum” için izinli adımlar kaydedilebilir. Mod çağrıldığında her adım tekrar denetlenir.

## Test edilenler

- Projenin ilk Android durumunda 27 test geçti. Yeni denetimlerde önce ilgili testlerin başarısızlığı görüldü, ardından uygulama değiştirildi. Son JVM paketinde 273 test geçti, başarısız veya atlanan test yok.
- Bu toplam içinde **192 ayrı yazılı Türkçe yönlendirme örneği** bulunuyor. İlk turda 15'i başarısızdı. Depodaki örnekler ve eklenen yazılı varyasyonlar kullanıldı. 150 gerçek telefon kaydı elde edilmedi.
- Sahte ekranlar ve yerel test çiftleriyle yanlış uygulama, onay sırasında pencere değişimi, taslak uyuşmazlığı, eski seçim, çift gönderim riski, gizli metin, model reddi, sahte HTTP, alarmın tek sefer işlenmesi, öğrenme izni ve durdurma sınandı. Gerçek süre bekleyen onay testinde yanıt gelmedi ve sonraki adım yürütülmedi.
- Python kontrolünde `python -m pytest -q` ile 739 test geçti. AnyIO ile pytest arasındaki kullanımdan kaldırma uyarısı devam ediyor.
- JDK 17, Gradle 8.7 ve SDK 34 ile temiz derleme başarılı. `gradle clean :core:test :app:assembleDebug :app:lintDebug` geçti. Android Lint sorun bildirmedi. Son temiz koşuda onay zaman aşımı testi 15,008 saniye sürdü. Bu, JVM testinin süresidir.
- Teslim edilen debug APK 1.494.962 bayt. `apksigner verify` imzayı doğruladı. `aapt dump badging` paket adını, giriş etkinliğini ve izinleri doğruladı. Arama veya SMS izni yok. Teslim dosyasının SHA-256 değeri `734812bcf992dfea5faaec29c272619929c654544c0852593d90f2339afba8db`. Farklı debug anahtarıyla yeniden derlenen APK'nın özeti farklı olur.

## Test edilemeyenler ve sınırlar

- Gerçek telefon, emülatör, Xiaomi/MIUI, mikrofon, Türkçe tanıma ve seslendirme, pil tüketimi, Android servis ömrü, kilit, ekran bindirmesi ve üretici izinleri test edilmedi. Basit komutta 1 saniye, model kullanan komutta 3 saniye hedefi ölçülmedi.
- Gerçek Gemini, Groq, diğer model hizmetleri ve canlı uygulamalar test edilmedi. Paket adı, alan kimliği, ekran dili ve erişilebilirlik ağacı sürüme göre değişebilir. Mesaj ve video sıralaması görülebilen işaretlere dayanıyor. En yeni yüklemeye göre sıralama doğrulanmıyor. Bazı uygulamalar hiçbir öğe sunmayabilir.
- Tanıma hizmetinin cihazda bulunması Türkçe dil paketini garanti etmez. “Kuş” için cihaz içi tanıma ve Android 12 veya üstü gerekir. Mikrofon oturumları arasında kısa boşluklar olabilir. Bas-konuş sistem tanıyıcısına düşerse sesin işlenmesi Android hizmetinin ayarlarına bağlıdır. Çevrimdışı Türkçe ses yoksa ekran okuma görsel panelle sınırlı kalabilir.
- Parola koruması Android'in alanı işaretlemesine, ipuçlarına ve metin örüntülerine dayanır. Etiketsiz serbest metnin ne olduğunu kesin belirlemek mümkün değildir. Bankacılık ve kimlik ekranlarında gerçek veriyle deneme yapmayın.
- Zamanlayıcının gerçek süreç ölümünden sonra tetiklenmesi test edilmedi. Sistem alarmı geciktirebilir. Cihaz yeniden başlatıldıktan veya uygulama zorla durdurulduktan sonra sürdürme yapılmadı.
- Windows köprüsü yapılmadı. “Bilgisayarda …” isteği yerel bir telefon komutuna dönüştürülmez. Claude dalındaki Vosk modelleri, ses profili, web araştırması, GitHub eşitlemesi ve proje sohbeti bu dala aktarılmadı. Serbest biçimli her uygulama hedefini çözen genel bir model döngüsü yapılmadı. Ekran kararları yerel kurallar ve mevcut düğümlerle sınırlı.

## Telefonda denenecekler

1. Astra'yı ayrı kur. Anahtar girmeden “Saat kaç?” ve “Sesi yüzde otuz yap” komutlarını dene. Karanlık ve aydınlık temada metinleri, Dur düğmesini ve klavye açıldığında kaydırmayı kontrol et.
2. Erişilebilirliği ve bildirimleri etkinleştir. Başka bir uygulamada “Kuş, ekranı sağa kaydır” de. “Dur” sözcüğünü ve bildirimdeki Dur düğmesini ayrı ayrı dene.
3. Deneme ekranında “Düğmeleri numarala” de. Liste görünürken pencereyi değiştirip “İkiye bas” de. Eski hedefe dokunmamalı. Aynı testi 15 saniye bekleyerek tekrarla.
4. “Listede gizlilik bul” ve “Gizlilik yazısını bul ve tıkla” komutlarını ayrı dene. İlkinde tıklamamalı. Yinelenen sayfada ilerlemeyi kesmeli.
5. “TikTok'a git, TikTok'tan teker teker ben dur diyene kadar video kaydır” de. Uygulama değişince ve “Dur” deyince yeni hareket başlamamalı. “Shorts'a gir, ben kaydır dedikçe kaydır” komutunda her “Kaydır” için tek hareket bekle.
6. “YouTube'da kedi ara, ikinci videoyu aç, sonra sesi kıs” de. Hedef bulunamazsa ses değişmemeli. Chrome'da yeni sekme, Spotify'da duraklat ve reklam geçme kısayollarını ayrı dene.
7. Sahte bir formda parola alanına yazmayı dene. Kart veya T.C. kimlik numarası biçimindeki deneme metni reddedilmeli. Bir riskli düğmeyi onaylamadan bekle. Onay penceresi kapanmalı ve işlem yapılmamalı.
8. Deneme sohbetinde gönderime kadar ilerle. Önce taslağı, ardından gönderimi ayrı ayrı reddet. Sohbeti veya taslağı değiştirince işlem kesilmeli. Gerçek kişiye mesaj gönderme.
9. Öğrenme kapalıyken sayaç oluşmadığını, açınca yalnız izinli açılışların sayıldığını ve önerinin kendi başına eylem yapmadığını kontrol et. “Hepsini sil” komutunu önce reddet, sonra onayla.
10. Zamanlayıcı kur. Arka planda süreci sonlandırıp bildirimi dene. Ayrı bir denemede “Dur” ile iptal et. MIUI'de arka plan izni kapalıyken uygulama açılışı doğrulanamazsa plan ilerlememeli.
11. Hatalı tanınan komutları kişisel bilgileri ayıklayarak kaydet. Cihaz modeli, Android sürümü, söylenen cümle, tanınan cümle, beklenen davranış ve süreyi ayrı yaz. Gerçek telefon örnekleri yazılı testlerden ayrı sayılmalı.

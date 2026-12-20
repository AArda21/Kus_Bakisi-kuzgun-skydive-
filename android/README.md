# Kuş Bakışı · Astra

Bu dizin `android-astra` dalındaki Android uygulamasıdır. Uygulama kimliği `com.kusbakisi.app.astra` olduğu için eski Kuş Bakışı kurulumuyla ortak izin veya veri kullanmaz. Sürüm adı `1.0-astra`. Cihazda denenmemiş özellikler ve kabul listesi [Android teslim notunda](../docs/notes/ANDROID_ASTRA.md) yer alıyor.

## Kurulum ve ilk deneme

1. APK’yı kurup **Kuş Bakışı · Astra** uygulamasını aç. Anahtarsız başlayabilirsin.
2. Komut alanına “Saat kaç?” yaz. Ses için **Konuş** düğmesine dokun ve mikrofon izni ver.
3. **Ayarlar → Erişilebilirlik izni** üzerinden bu kuruluma ait servisi seç. Bu izin, görünür öğeleri okuyup işlem yapmaya imkân verir. Aynı anda iki telefon denetleyicisini açma.
4. Cihaz Türkçe yerel tanımayı destekliyorsa **Ayarlar → “Kuş” ile dinlemeyi başlat** seçeneğini onayla. Bildirimde durdurma düğmesi bulunur. Telefonun kilidi açıkken “Kuş, YouTube aç” de. Arka plan dinlemesi cihaz içi tanıma gerektirir. Tek seferlik bas-konuş, yerel destek yoksa sistem tanıma hizmetini çevrimdışı tercihiyle çağırabilir.
5. Önce zararsız bir ekranı dene. “Kuş, düğmeleri numarala” de. 15 saniye içinde aynı ekranda “Kuş, ikiye bas” de. Eski numara, onay reddi veya ekran değişimi sonrası yeniden numarala.
6. Dinlemeyi, yürüyen işi ve bekleyen zamanlayıcıları birlikte iptal etmek için **Dur** düğmesini veya bildirimdeki **Dur** eylemini kullan. Sesle durdurma etkin bir tanıma oturumu gerektirir.

## Örnekler

| Amaç | Komut |
| --- | --- |
| Zincir | “YouTube'da kedi ara, ikinci videoyu aç, sonra sesi biraz kıs” |
| Görünür düğme | “Sol üstteki düğmeye bas” veya “Şuna tıkla” |
| Yerel arama | “Listede gizlilik bul” ya da “Gizlilik yazısını bul ve tıkla” |
| Ayarlara erişme | “Bu uygulamada ayarlara git” |
| Kaydırma | “Ekranı sağa kaydır”, “Shorts'ta dur diyene kadar kaydır” |
| Her defasında tek geçiş | “Shorts'a gir, ben kaydır dedikçe kaydır” |
| Açık sohbet | “WhatsApp'ta son mesajı oku”, “WhatsApp mesaj gönder: Merhaba” |
| Soru | “ChatGPT'ye sor: Üçgenin alanı nasıl bulunur?” |
| Saat ve not | “İki dakika sonra hatırlat: Ders”, “Not al: Kitabı getir” |
| Mod | “Ders modu: sesi kapat, rahatsız etme aç, Notlar'ı aç” ardından “Ders modu” |
| İzinli öneri | “Öğrenmeyi aç”, “Şimdi ne açayım?”, “Öğrendiklerini göster”, “Hepsini sil” |

Gönderim ve soru için ilgili sohbeti kendin açıp boş metin kutusuna odaklan. Uygulama taslaktan önce ve göndermeden önce ayrı ayrı sorar. Başka bir kişinin sohbetini kendiliğinden seçmez. Bir onay için 15 saniye sessizlik ret sayılır. “Hepsini sil” öğrenme sayaçlarına uygulanır. Notlar ve kaydettiğin modlar ayrı kalır.

## Veri ve izinler

- Ekran gözlemi cihazdaki erişilebilirlik ağacını kullanır. Ekran görüntüsü ve düğüm metni bulut planlayıcısına eklenmez. Sesli okuma için ağ gerektirmeyen bir Türkçe ses aranır.
- Planlayıcı anahtarlarını yalnız cihazdaki ayarlara gir. Model kullanımı isteğe bağlıdır. Yerel kuralların çözemediği uygun kullanıcı cümleleri önce Gemini’ye, yanıt alınamazsa Groq’a gönderilebilir. Uygulama ücretsiz kota veya sağlayıcı fiyatı doğrulamaz.
- Öğrenme ve arka plan dinleme başlangıçta kapalıdır. Geçmiş, son 12 uygun komutu süreç belleğinde tutar. Modlar, API anahtarları, notlar, zamanlayıcılar ve isteğe bağlı sayaçlar uygulamanın özel alanındadır. Yedekleme ve cihaz aktarımı için dışlama kuralları vardır.
- Arama ve SMS izni yoktur. Parola alanı, hassas metin ve riskli düğmelere yönelik kontroller cihazın sunduğu işaretlere bağlıdır.

## Derleme

JDK 17, Gradle 8.7 ve Android SDK 34 ile `android/` dizininden çalıştır. `ANDROID_HOME` geçerli SDK dizinini göstermelidir.

```sh
gradle :core:test
gradle :app:assembleDebug
gradle :app:lintDebug
```

APK yolu `app/build/outputs/apk/debug/app-debug.apk`. `core/` saf Kotlin karar ve güvenlik kodunu, `app/` Android servisleriyle arayüzü içerir. Gerçek cihaz testleri ayrı yapılmalıdır.

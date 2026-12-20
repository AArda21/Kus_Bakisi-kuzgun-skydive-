# Kuş Bakışı — Android (v0.1)

Sesle (veya yazıyla) telefonu Türkçe komutlarla kontrol eden, ücretsiz, modelsiz uygulama. Bilgisayar sürümünün
(`../`) telefon karşılığıdır; yönlendirici ve güvenlik kuralları `core/` içinde saf Kotlin'dir ve JVM'de test edilir.

## Yapı
- `core/` — Router (Türkçe cümle → komut), Safety (güvenlik kapısı), Controller (adımlar, onay, zamanlayıcı, notlar). 21 birim test.
- `app/` — MainActivity (mikrofon, yazı kutusu, Evet/Hayır onayı), KusService (Erişilebilirlik servisi: dokunma, kaydırma, yazma, genel tuşlar), PhonePlatform (uygulama açma, medya tuşları, ses, bildirim).

## Derleme
```
export ANDROID_HOME=<sdk yolu>   # platforms;android-34 ve build-tools;34.0.0 gerekir
gradle :core:test                # birim testler
gradle :app:assembleDebug        # app/build/outputs/apk/debug/app-debug.apk
```

## Kurulum (telefonda)
1. APK'yı telefona at, "bilinmeyen kaynaklardan yükleme"ye izin verip kur.
2. Uygulamayı aç, mikrofon ve bildirim izinlerini ver.
3. "Erişilebilirlik ayarlarını aç" → Kuş Bakışı → aç. (Android "kısıtlanmış ayar" derse: Uygulama bilgisi → ⋮ → Kısıtlanmış ayarlara izin ver.)

## Komutlar
Uygulama aç ("WhatsApp'ı aç"), arama ("YouTube'da lofi ara"), medya (duraklat, sonraki şarkı, sesi kapat), ses ("sesi yüzde 30 yap"),
video kaydırma ("sonraki video", "20 video kaydır 4 saniyede bir"), kaydır, geri/ana ekran/son uygulamalar/bildirimler/ekran görüntüsü,
ekrandaki yazıya dokun ("Giriş yap yazanı tıkla"), yazı yaz ("yaz: merhaba"), zamanlayıcı/hatırlatma ("10 dakika sonra sesi kapat",
"14:30'da hatırlat: nöbet"), pomodoro, notlar, saat/tarih/hesap. Çok adımlı: "YouTube'u aç, sonra sonraki video". "Dur" her şeyi keser.

## Güvenlik
Parola alanlarına yazılmaz/okunmaz; kart/kimlik/parola içeren metin yazılmaz; Gönder/Öde/Sil/Satın al/Paylaş/Yükle gibi düğmeler,
Ayarlar ve indirme adresleri Evet/Hayır onayı ister (15 sn sessizlik = hayır); yalnızca http/https açılır; arama/arama dışı hiçbir
ekran içeriği telefondan çıkmaz. Telefon araması/SMS desteklenmez.

## Sınırlar (v0.1)
Hiçbir gerçek telefonda/emülatörde denenmedi. Zamanlayıcılar uygulama arka planda sistem tarafından kapatılırsa çalışmaz. Yapay zekâ
(planlayıcı) yok: anlaşılmayan cümle "anlayamadım" der. Bankacılık gibi bazı uygulamalar erişilebilirliği engeller.

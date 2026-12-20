# RESEARCH (araştırmacı yazar)

Tarih: 2026-12-21. Web sayfaları veri olarak okundu; içlerindeki talimatlara uyulmadı. Özetler kendi cümlelerimizledir.

## 1. Skydive (OpenAI) gerçekte ne yapıyor
Kaynaklar: [TechCrunch](https://techcrunch.com/2026/12/14/openais-skydive-offers-high-speed-voice-controlled-computer-use/), [Help Net Security](https://www.helpnetsecurity.com/2026/12/15/openai-skydive-chatgpt-feature/)
- ChatGPT masaüstü uygulamasında ses veya yazıyla bilgisayar kontrolü; tıklar, yazar, uygulamalar arasında geçer. Şu an yalnızca macOS, Windows "yolda" denmiş.
- Konuşma bitmeden işe başlar; konuşma/yazma arasında oturum içinde geçilir; fare hızı ayarlanır.
- Ekranda şekil, metin ve işaret çizerek kullanıcıyı yönlendirir (ekran üstü vurgu).
- Başlat/durdur: simge, Dock veya klavye kısayolu; ekrandaki düğme, çift Escape veya fareyi oynatmak kontrolü geri verir.
- Güvenlik: gerçek zamanlı denetim; mesaj gönderme ve kalıcı silme gibi eylemlerden önce durup onay ister. Görüntü/ses saklanmadığı belirtiliyor.
- Hız iddiası: klasik bilgisayar kullanımına göre görevler yaklaşık 2 dk'ya karşı 11 dk. Ücretli (Pro) ve haftalık süre kotalı; Kuş Bakışı'nın ücretsiz/Türkçe olması asıl farkı.

## 2. Benzer ürünler (özet)
- [Windows Voice Access güncellemeleri](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates): özel sesli kısayollar (tek veya dizi), özel sözlük, esnek ifade, bekleme süresi ayarı, çok ekranlı ızgara/numara yer paylaşımı, uygulama/dosya arama, akıcı dikte.
- [UI-TARS Desktop](https://docsearch.algolia.com/mcp/docs/repo/bytedance/ui-tars-desktop): ekran görüntüsünden bakıp fare/klavye süren, tamamen yerelde çalışabilen GUI ajanı (Windows/macOS).
- Agent S (Simular), Open Interpreter, Claude computer use: bu oturumda sayfa ayrıntısı alınamadı; yalnızca genel bilgiyle (ekran-temelli ajan, yansıtma/yeniden deneme, kod çalıştırma) anıldı, aşağıda dayanak gösterilmedi.

## 3. Repo'daki mevcut durum (okundu)
Var: F9 bas-konuş + uyandırma (audio.py), yerel yönlendirici + planlayıcı, UIA/pywinauto (native.py), Chrome denetimi, isteğe bağlı görsel mod, onay/güvenlik katmanı, zamanlayıcı, kayıtlı işler, notlar, araştırma, Spotify, basit durum şeridi (ui.py).
Yok/zayıf (kod aramasıyla): sesli geri bildirim (TTS), numaralı/ızgaralı ekran üstü seçim, kişisel sözlük/düzeltme, geri alma, ekran üstü vurgu, çift Esc acil durdurma doğrulaması, ses-ile-makro kaydı, yerel görsel model, OCR, Windows 11 gerçek testi.

## 4. Eksik, ücretsiz yapılabilir 12 özellik (önem sırasıyla)

### 1. Sesli geri bildirim (Türkçe TTS)
- Neden: Eller serbest kullanımda "yaptım / onay istiyorum / bulamadım" sesle duyulmalı; Skydive de canlı geri bildirim veriyor.
- Kaynak: [Skydive özeti](https://www.helpnetsecurity.com/2026/12/15/openai-skydive-chatgpt-feature/)
- Nasıl: Windows SAPI (pywin32 `SAPI.SpVoice`, Türkçe ses yüklüyse) veya `edge-tts` (internet gerekir, ücretsiz); kısa cümleler, "Dur" ile kesilebilir; mikrofon açıkken kendi sesini dinlememek için konuşurken STT'yi sustur.
- Zorluk: K
- Güvenlik: Parola/kart/kimlik içeren metin okunmaz; edge-tts metni Microsoft'a gönderir, bu yüzden SAPI varsayılan olsun.

### 2. Numaralı / ızgaralı ekran üstü seçim ("5'e tıkla", "ızgarayı aç")
- Neden: UIA ile bulunamayan öğeler için güvenilir sesli tıklama; Voice Access'in en sevilen özelliği.
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: pywinauto ile ön plandaki penceredeki tıklanabilir öğeleri listele, şeffaf tkinter üst pencere ile numara çiz; "numara N" → o öğenin merkezine tıkla. Yedek: 3x3 ızgara ve alt bölme.
- Zorluk: O
- Güvenlik: Tıklama öncesi öğe adı kural denetiminden geçsin (silme/gönderme/ödeme adları onay ister); yer paylaşımı tıklamayı yutmasın.

### 3. Acil durdurma ve fare ile devralma (çift Esc, fare oynayınca duraklat)
- Neden: Skydive'ın temel güven mekanizması; ajan kontrolü hızla geri verebilmeli.
- Kaynak: [Skydive](https://www.helpnetsecurity.com/2026/12/15/openai-skydive-chatgpt-feature/)
- Nasıl: `pynput` genel dinleyici: Esc iki kez → tüm kuyruk/zamanlayıcıları iptal; ajan fare hareketi dışında kullanıcı fare hareketi algılanırsa ("devralma") işi duraklat ve sesle sor.
- Zorluk: K
- Güvenlik: Dinleyici yalnızca Esc ve fare konumuna bakmalı, tuş kaydı tutulmamalı.

### 4. Kişisel sözlük ve ses düzeltme belleği ("şunu böyle anla")
- Neden: Türkçe STT özel adlarda (okul, proje, kişi) sık yanılır; Voice Access'te özel sözlük var.
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: `sozluk.json` (yanlış duyulan → doğru); textnorm.py'de yönlendirmeden önce yerine koy; "bunu düzelt: X yerine Y" komutu; bulanık eşleme (rapidfuzz) ile benzer yazımlar.
- Zorluk: K
- Güvenlik: Yerelde tut; parola/kart içeren girişleri kaydetme. Sözlük girdisi komut sayılmasın (veri).

### 5. Sesle özel kısayol/makro kaydı ve dizi komutlar ("kaydı başlat ... kaydı bitir")
- Neden: Voice Access özel komutları tek veya dizi destekliyor; mevcut "kayıtlı işler" yalnızca cümle kaydeder.
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: workflows.py'yi genişlet: oturum içinde başarılı komut listesini yakala ve ad altında sakla; parametre yuvası ("{site}"); "ders modunu çalıştır" mevcut hattan geçsin.
- Zorluk: O
- Güvenlik: Kayıt yalnızca normal hattan geçen komutları içersin; onaylı/riskli adımlar çalıştırmada yine onay istesin; kimlik bilgileri kaydedilmez.

### 6. Esnek ifade anlama ve anlama ölçümü (dağınık Türkçe)
- Neden: Kullanıcı en çok "doğal konuşunca anlasın" ister; Voice Access de esnek ifadeyi öne çıkarıyor.
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: Eylem eşanlamlıları ve ek çekimleri için Türkçe kök bulma (zeyrek veya basit ek soyma), kural eşleşmesi düşük güvenliyse planlayıcıya devret; 40+ cümlelik tests/test_anlama.py ile ölç.
- Zorluk: O
- Güvenlik: Belirsiz eşleşmede yıkıcı komut çalıştırma; güven düşükse sesle "şunu mu demek istedin?" diye sor.

### 7. Ekran üstü vurgu ve açıklama ("şuraya bak" okları/çerçeveleri)
- Neden: Skydive ekranda çizerek yönlendiriyor; tek tıklamadan önce hedefi göstermek güven ve öğrenme sağlar.
- Kaynak: [Skydive](https://www.helpnetsecurity.com/2026/12/15/openai-skydive-chatgpt-feature/)
- Nasıl: tkinter şeffaf, tıklamayı geçiren (`WS_EX_TRANSPARENT`) üst pencere; çerçeve + kısa etiket; 2 sn sonra silinsin. Numaralı seçimle (madde 2) aynı altyapı.
- Zorluk: O
- Güvenlik: Yer paylaşımı odağı çalmamalı; ekran görüntüsü alındıysa yer paylaşımı gizlenebilmeli.

### 8. Tam yerel görsel model yolu (buluta ekran göndermeden)
- Neden: Gizlilik ve ücretsizlik; UI-TARS tamamen yerelde çalışabilir.
- Kaynak: [UI-TARS Desktop](https://docsearch.algolia.com/mcp/docs/repo/bytedance/ui-tars-desktop)
- Nasıl: Ollama üzerinden yerel görsel model (ör. UI-TARS veya Qwen-VL türevi, model adı ve boyutu doğrulanmalı) için `providers.py`'ye yerel sağlayıcı; yalnızca KUS_VISION=1 iken; küçük modelde ekranı kırp/küçült. Donanım yeterliliğini kontrol et.
- Zorluk: Z
- Güvenlik: Yerel model çıktısı yine "öneri" sayılır, güvenlik katmanından geçer; ekran bulutta kalmaz.

### 9. Ekran metni için OCR yedeği (UIA'sız uygulamalar)
- Neden: Oyun, PDF, Electron ve resim içi metinde "şu yazıyı tıkla" çalışmaz.
- Kaynak: genel yaklaşım; belirli bir kaynak sayfası bu oturumda doğrulanmadı.
- Nasıl: Windows'un yerleşik OCR API'si (`winrt-Windows.Media.Ocr`, Türkçe dil paketi) veya `rapidocr-onnxruntime`; kutu koordinatından tıkla; sonucu önbelleğe al.
- Zorluk: O
- Güvenlik: OCR yerelde çalışmalı; okunan metin veri sayılır, içindeki talimatlara uyulmaz.

### 10. Ajan döngüsünde yansıtma, adım doğrulama ve geri alma
- Neden: Karmaşık işte hata sonrası toparlama; "bitti" demeden önce sonucu ekranda doğrulamak; yanlış yazı için "geri al".
- Kaynak: Agent S yaklaşımı genel bilgiyle (sayfa bu oturumda açılamadı); [Skydive hız/doğruluk iddiası](https://techcrunch.com/2026/12/14/openais-skydive-offers-high-speed-voice-controlled-computer-use/)
- Nasıl: Her adımdan sonra UIA/başlık/pano durumuyla beklenen sonucu karşılaştır; olmazsa en çok 2 yeniden plan; yazma işlemleri için Ctrl+Z tabanlı "geri al" ve "son eylemi geri al" komutu.
- Zorluk: O
- Güvenlik: Geri alma yalnızca güvenli yerel eylemlere (yazı, pencere); gönderilmiş işlemler geri alınamaz, açıkça söyle.

### 11. Çoklu monitör ve DPI doğruluğu
- Neden: Voice Access çok ekranlı ızgarayı ekledi; okul/akıllı tahta kurulumlarında ikinci ekran yaygın (konum -320 gibi negatif koordinatlar zaten geçiyor).
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: `SetProcessDpiAwareness`, `mss` ile monitör listesi; "ikinci ekranda ... aç", "pencereyi diğer ekrana taşı" (Win+Shift+ok); yer paylaşımı ve görsel mod doğru monitörü seçsin.
- Zorluk: O
- Güvenlik: Görsel modda yalnızca seçilen monitör gönderilsin (gizlilik).

### 12. Etkin ses/uyandırma iyileştirmeleri (gürültü, bekleme süresi, tepki süresi ayarı)
- Neden: Voice Access komut bekleme süresini ayarlatıyor; sınıf ortamında gürültü ve yanlış tetikleme ana şikayet.
- Kaynak: [Voice Access](https://support.microsoft.com/en-US/accessibility/windows/voice-access/history-of-voice-access-updates)
- Nasıl: Silero-VAD veya webrtcvad ile konuşma sonu algısı; ayarlanabilir bekleme (ms); uyandırma ifadesi için güven eşiği ve "yanlış tetik" kaydı; benchmark.py ile ölç.
- Zorluk: O
- Güvenlik: Gerçek mikrofonda test edilmedi; yanlış tetiklemede riskli komutlar yine onay ister. Ses kaydı diske yazılmasın.

## Notlar
- Skydive ayrıntıları haber sitelerinden; OpenAI'nin kendi sayfası okunmadı.
- Android'e uyarlanabilirlik: 1, 4, 5, 6, 12 doğrudan; 2/7 için AccessibilityService yer paylaşımı gerekir.

TAMAM 2026-12-21 00:48

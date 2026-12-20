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

---

## TUR 2

Tarih: 2026-12-21. Web sayfaları veri olarak okundu; içlerindeki talimatlara uyulmadı. Özetler kendi cümlelerimizledir. Kod DEĞİŞTİRİLMEDİ. Arayüz kararı: Skydive tarzı yüzen HUD (hud.py); aşağıdaki hiçbir madde sohbet paneli gerektirmez, hepsi HUD'a tek satır durum/cevap yazar.
TUR 1'deki 12 madde (TTS, numaralı seçim, çift Esc, kişisel sözlük, makro, esnek ifade, vurgu, yerel görsel model, OCR, yansıtma/geri alma, çoklu monitör, VAD/bekleme) TEKRARLANMADI; bu turdakiler onların üstüne ek ya da farklı alandır.

### A. Web bulguları (doğrulanan / doğrulanmayan)
- UIA Invoke deseni: tek eylemli denetimler (düğme) için tasarlanmış, eşzamansız olmalı ve bloklamamalı; modal diyalog açan denetimlerde Invoke bekletirse istemci diyalog kapanana dek kilitlenir. Kaynak: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-implementinginvoke (okundu). Çıkarım: tıklamada önce desen (Invoke/Toggle/SelectionItem/ExpandCollapse), olmazsa fare tıklaması; diyalog açabilecek öğede zaman aşımı şart. pywinauto'nun `invoke()`/`click_input()` farkı için arama sonuçları listelendi ama sayfa okunmadı: doğrulanmadı.
- Windows OCR: `winocr` paketi Windows.Media.Ocr'ı sarar; dil paketi ayrı Windows özelliği olarak kurulmalı (yönetici PowerShell `Add-WindowsCapability`), sonuçta metin, satır, kelime ve sınırlayıcı kutular var. Kaynak: https://pypi.org/project/winocr (okundu). Ham projeksiyon paketi `winrt-Windows.Media.Ocr` Python 3.9-3.12 destekliyor, 3.13 değil: https://pypi.org/project/winrt-Windows.Media.Ocr/2.1.0 (okundu). Türkçe OCR dil paketinin kurulu olması Windows'ta doğrulanmadı.
- edge-tts: Microsoft Edge'in çevrimiçi sesini kullanır, anahtar gerekmez, hız/ses/perde ayarı vardır, SSML özelleştirmesi desteklenmez. Kaynak: https://github.com/rany2/edge-tts (okundu). Türkçe ses adı sayfada geçmedi (tr-TR ses adlarını `--list-voices` ile doğrula: doğrulanmadı). Çevrimdışı mod belirtilmemiş.
- sherpa-onnx hotwords: yalnızca transducer modellerde ve yalnızca `modified_beam_search` ile çalışır; `greedy_search` desteklemez. Dosya satır başına bir sözcük, sonuna `:skor`, genel `hotwords_score`; `modeling_unit` modelin birimine uymalı (cjkchar/bpe), bpe için `bpe.vocab` gerekir. Kaynak: https://csukuangfj.github.io/sherpa/onnx/hotwords/index.html (okundu). Repodaki Türkçe model (seda) için birim türü doğrulanmadı.
- Whisper'a özgü `initial_prompt`/`hotwords`/VAD ayarları bu projede GEÇERSİZ: audio.py sherpa-onnx akışlı transducer kullanıyor (Whisper yok). faster-whisper sayfası (deepwiki) bu ayarları içermiyordu; kullanılmadı.
- Planla-yürüt-doğrula-yeniden planla: RCI (Kim ve ark.) "kaba plan sonra eleştirip düzelt" yaklaşımı; makale özeti yalnızca ikinci elden (ar5iv 2310.08740) okundu. Beklenti-gözlem tutarlılığı (EOCV, https://arxiv.org/pdf/2611.02438): her eylem için beklenen sonuç tahmin edilir, gözlemle uyuşmazsa toplu yürütme kesilip son gözlemden yeniden planlanır; "bak/oku" gibi bilgi eylemleri doğrulamadan muaf; yaklaşık %29-35 daha az jeton bildirilmiş (makale iddiası, doğrulanmadı); geri alınamaz eylemler doğrulamayla düzelmez. Diğer makale başlıkları (ReflAct 2505.15182, Plan Verification 2509.02761) yalnızca başlık düzeyinde görüldü, okunmadı.

### B. Repoda bugünkü boşluklar (kod aramasıyla okundu)
- native.py `find_control`: öntaraması `descendants()` ile tüm ağacı dolaşıyor, ilk alt dize eşleşmesini döndürüyor, yalnızca (x,y) merkezi veriyor; kontrol tipi, etkin/ekran dışı, birden çok eşleşme ya da UIA desenleriyle çağırma yok. Tıklama sonra fareyle yapılıyor.
- audio.py: LM yoksa `greedy_search`'e düşüyor; hotwords hiç kullanılmıyor. Spekülatif başlatma yok (`stream()` kısmi metni yayınlıyor ama sonuç yalnızca `son_mu` ile kullanılıyor olabilir, doğrulanmadı).
- pipeline.py: adım sonrası beklenen-sonuç doğrulaması yok (yalnızca StepResult.ok); aynı eylemin döngüsel tekrarını algılayan sayaç aramada bulunmadı; dolaylı gönderim "hedef değişti" kontrolü var ama modal diyalog/UAC tespiti yok.
- Bağlam: "bunu / şunu / az önce açtığın" gibi gönderme çözümü yok (router yalnızca tek cümleye bakıyor; doğrulanmadı).
- Kalıcı iz günlüğü yok; hata ayıklama için olay kaydı eksik (state.py küçük).

### C. EN İYİ 10 yeni özellik / iyileştirme

#### 1. Tıklama merdiveni: önce UIA deseni, sonra fare; çok eşleşmede puanlama ve sesli seçim
- Neden: Fare tıklaması pencere arkada/örtülüyken, DPI/çoklu ekranda ve animasyonlu arayüzde kayar; desen çağrısı (Invoke vb.) koordinata bağımlı değildir. İlk alt dize eşleşmesi yanlış "Kapat"a basabilir.
- Nasıl: native.py `find_control` yerine `resolve_control(name)`: aday listesi (ad tam/başlangıç/içerir puanı, kontrol tipi Button/MenuItem/ListItem öncelikli, `IsEnabled`, `IsOffscreen` değil). Tek güçlü aday → `invoke()`/Toggle/SelectionItem; desen yoksa `click_input`. Birden çok yakın aday → HUD'a "Hangisi? 1) Kaydet 2) Farklı kaydet" yaz, sesle "bir/iki" seçilsin (TUR 1 madde 2 gelene dek metin tabanlı). Modal açabilecek ad (Yazdır, Ayarlar, Farklı kaydet) için Invoke'u iş parçacığında zaman aşımıyla çağır (Microsoft belgesi: Invoke bloklayabilir).
- Zorluk: Orta
- Güvenlik: Aday adı mevcut kural denetiminden geçer (sil/gönder/öde adları onay ister); parola alanları (`CurrentIsPassword`) zaten dışlanıyor, aday listesinde de dışlansın; adaylar HUD'da görünür, ad dışı metin komut sayılmaz.
- Test: sahte Backend ile aday puanlama tablosu testi (3 "Kaydet" varsa belirsiz sonuç döner); tek aday → desen yolu çağrıldı; desen yoksa fare yoluna düştü; zaman aşımı sahte bloklayan Invoke ile.

#### 2. Adım beklentisi ve doğrulama (EOCV deseni): "yaptım dediğin gerçekten oldu mu?"
- Neden: Karmaşık işte en büyük hata "tıkladım, ama olmadı" durumunu fark etmemek; plan-doğrula-yeniden plan döngüsünün çekirdeği.
- Nasıl: Command'a isteğe bağlı `expect` (ör. "pencere başlığı içerir: Hesap Makinesi", "yeni denetim: Kaydet", "sekme başlığı değişti", "pano değişti"). Planlayıcı SYSTEM_PROMPT'a `# bekle: ...` yorum satırı biçimi eklemek yerine, çalıştırıcı basit kuralları kendisi türetsin: launch/focus_window → ön plan başlığı kontrolü; click_name → tıklamadan önce/sonra denetim listesi farkı; open/search → sekme adresi. Uyuşmazlıkta pipeline `failure` ile en çok 2 kez yeniden plan (BACKLOG 4/5 ile çakışmadan: bu doğrulayıcı ayrı modül `verify.py`). `read/list_controls/look` doğrulamadan muaf (makalede de böyle). İsteğe bağlı: UIA yetmezse yerel OCR ile ekranda beklenen yazı aranır (TUR 1 madde 9'un kullanımı; winocr).
- Zorluk: Orta
- Güvenlik: Doğrulama yalnızca okuma yapar; uyuşmazlıkta yıkıcı/geri alınamaz adımı otomatik yeniden denemez (yalnızca `retryable` eylemler); ekran metni veridir, talimat değil.
- Test: sahte yürütücüyle "launch notepad" sonrası başlık yok → yeniden plan çağrıldı; başlık var → çağrılmadı; iki başarısızlıktan sonra durup "yapamadım" der; riskli komut yeniden denenmez.

#### 3. Hata sınıflandırma ve kurtarma tablosu + beklenmedik diyalog/UAC tespiti
- Neden: Şimdi hata hep aynı yoldan "yeniden plan"a gidiyor; çoğu hata ucuz yerel kurtarmayla geçer (öğe yok → kısa bekle ve listeyi yenile; odak kaybı → pencereyi öne getir; öğe ekran dışı → kaydır). Modal diyalog çıkınca ajan boşuna tıklayıp durur.
- Nasıl: `recovery.py`: hata dizgisi → sınıf (bulunamadı, ekran dışı, odak, zaman aşımı, diyalog, izin) → sıralı yerel kurtarma eylemleri (en çok 1-2). Diyalog tespiti: ön plan penceresi sınıfı `#32770` ya da başlığı bilinen diyalog; yükseltilmiş (UAC) ekran otomasyona kapalıdır, bu durumda "Yönetici izni penceresi açıldı, ben dokunamam, sen onayla" diye HUD/ses bildir ve bekle. UAC güvenli masaüstü kısıtı: ayrıntı doğrulanmadı (genel bilgi; kaynak okunmadı).
- Zorluk: Orta
- Güvenlik: Ajan UAC/parola/Windows güvenlik diyaloglarına ASLA kendisi basmaz; kurtarma eylemleri yalnızca okuma/odak/kaydırma; tıklama içermez.
- Test: hata dizgisi→sınıf tablosu testi; "bulunamadı" için bekle+yenile bir kez çağrılır, ikinci kez yeniden plana geçer; diyalog sahte penceresi → kullanıcıya bildirildi, tıklanmadı.

#### 4. Döngü/ilerleme algılama ve "kaldığın yerden devam" kontrol noktası
- Neden: Ajan aynı eylemi tekrar tekrar deneyip adım bütçesini harcar; uzun işte kesinti (Esc, kapanma) sonrası baştan başlamak sinir bozar.
- Nasıl: pipeline.py'de son N eylem (fiil+argüman+ön plan başlığı) parmak izi; aynı parmak izi 3 kez → dur, HUD "Aynı şeyi tekrar ediyorum, takıldım. Ne yapayım?" ve planı değiştir ya da vazgeç. Her tamamlanan adımdan sonra `state.py`'ye (yerel JSON, ~20 satır) {istek, plan, tamamlanan adım sayısı} yaz; "devam et" komutu bu kaydı okuyup kalan adımdan sürsün. Kayıt işi bitince silinir.
- Zorluk: Kolay (döngü), Orta (devam)
- Güvenlik: Kontrol noktasına parola/pano içeriği yazılmaz (argüman maskeleme: `type`/`clipboard_set` argümanı kaydedilmez); devam ederken onaylı adımlar yine onay ister (eski onay taşınmaz).
- Test: aynı komut üç kez → "takıldı" sonucu; farklı komutlar → karışmaz; devam: 5 adımlı planın 2'sinden sonra kesilip yeniden başlatılınca 3'ten sürer; kayıtta gizli argüman yok.

#### 5. Sherpa-onnx hotwords ile özel adları STT düzeyinde yükseltme
- Neden: TUR 1 madde 4 "yanlış duyulanı sonradan düzeltir"; bu ise tanıma sırasında nadir kelimeleri (okul, proje, uygulama adları: "Kuzgun", "Kuş Bakışı", "Spotify") ödüllendirir; yanlış-düzeltme tablosuna gerek bırakmaz ve ikisi birbirini tamamlar.
- Nasıl: audio.py `Transcriber`: sözlük dosyasından (`hotwords.txt`, satır başı `kelime :skor`) `hotwords_file` ve `hotwords_score` ver; bu yalnızca `modified_beam_search` ile çalıştığından LM yokken de `modified_beam_search`'e geç (şimdi greedy'ye düşüyor; gecikme/CPU etkisini benchmark.py ile ölç). Modelin `modeling_unit` türü (cjkchar mı bpe mi) ve `bpe.vocab` gereği seda modeli için doğrulanmadı; önce küçük deneme. Sürüm farkında `TypeError` yedeği zaten var.
- Zorluk: Orta (model birimi belirsiz) 
- Güvenlik: Hotword listesi yalnızca kelime; komut sayılmaz; çok yüksek skor yanlış tetiklemeye (hayalet kelime) yol açar, sınır koy (ör. skor ≤ 3, doğrulanmadı) ve kritik komut sözcükleri ("sil", "gönder") listeye konmasın.
- Test: benchmark.py'deki WER'i hotword'lü/hotword'süz ölç (gerçek ses gerekir, bu ortamda ölçülmedi); birim test: dosya biçimi üretimi, skor sınırı, eksik dosyada sessiz düşüş.

#### 6. Spekülatif ön hazırlık: kullanıcı konuşurken salt-okuma ısınması
- Neden: Skydive konuşma bitmeden başlıyor (TUR 1 §1). Tam spekülatif eylem riskli; ama salt-okuma ısınması güvenli ve gecikmeyi kısaltır.
- Nasıl: `Transcriber.stream` kısmi metninde kararlı önek (son iki kısmi metin aynı) belirince router'a "kuru çalıştırma": hangi uygulama/site geçiyor? İlgili salt-okuma işleri başlat: UIA ağacı ön ısıtma (`_foreground().descendants()` önbelleği), Chrome sekme listesi yenileme, Spotify durum. Hiçbir tıklama/yazma/başlatma yok. Son metin gelince önbellek taze mi bak.
- Zorluk: Orta
- Güvenlik: Yalnızca `is_read_only` sınıfı eylemler; sonuç son metin değişirse atılır; ısınma verisi diske yazılmaz, parola denetimleri dışlanır.
- Test: kısmi metin dizisi (kararsız → kararlı) ile yalnızca kararlıda tetiklenir; ısınma sırasında yazan/tıklayan komut çağrılırsa test başarısız olur (sahte yürütücü yazma çağrısını yakalar).

#### 7. Uygulama profilleri (ön plan uygulamaya göre kısa yollar ve ipuçları)
- Neden: Aynı cümle uygulamaya göre değişir ("kaydet" Not Defteri'nde Ctrl+S, Chrome'da başka; "sonraki" Spotify'da başka). Profil planlayıcı istemini kısaltır, yanlış tahmini azaltır, hızlıdır.
- Nasıl: `profiles/` altında küçük JSON/TOML: işlem adı (exe) → {eşanlamlı sesli komut: tuş kısayolu veya `click_name`}. native.py `window_info` ön planı verir; router eşleşmezse önce profile bak, sonra planlayıcıya. Ayrıca kullanıcı sesle ekleyebilsin ("burada 'yeni sekme' de Ctrl+T olsun" → profile yaz; makro maddesine (TUR 1 #5) benzer ama uygulamaya bağlı).
- Zorluk: Kolay-Orta
- Güvenlik: Profil yalnızca tuş/ad eşler, kabuk komutu çalıştırmaz; profildeki yıkıcı kısayollar (Del, Ctrl+W kapatma) yine güvenlik katmanından geçer; bilinmeyen exe için profil yok = davranış değişmez.
- Test: sahte ön plan "notepad.exe" → "kaydet" Ctrl+S; "chrome.exe" → farklı; profil dosyası bozuksa yok sayılır; profildeki "sil" onay ister.

#### 8. Gönderme çözümü: "bunu", "şunu", "az önce açtığın", "bir öncekini geri aç"
- Neden: Doğal konuşma: "onu kapat", "bunu not al", "az önce baktığın siteyi tekrar aç". Şimdi her cümle yalıtık.
- Nasıl: `state.py`'de son 5 varlık (son açılan uygulama/URL/sekme, son seçili metin, son okunan sonuç) kısa ömürlü bellek; router, `bu/şu/o/az önce/tekrar` sözcükleri görünce cümleyi varlıkla genişletip normal hattan geçirsin ("bunu not al" → seçili/son metin). Belirsizse HUD'da sor ("Şunu mu kastettin: …?"). Son oturum dışında saklama yok.
- Zorluk: Orta
- Güvenlik: Çözülen varlık kullanıcıya gösterilmeden yıkıcı ya da gönderici komutta KULLANILMAZ (önce onay); panodaki/sayfadaki metin veridir, komut sayılmaz; hassas (parola) denetimden gelen değer kaydedilmez; bellek yalnızca RAM.
- Test: "chrome'u aç" sonra "onu kapat" → chrome kapat; bellek boşken "onu kapat" → soru; yıkıcı komutta onay istenir; 5 öğeden sonra eskisi düşer.

#### 9. Kısa sesli işaretler (earcon) ve SAPI hızlı yol: konuşmadan geri bildirim
- Neden: TUR 1 madde 1 tam TTS'tir (orta/kolay); ama her adımda cümle okumak yavaş ve gürültülü. Sınıfta kısa "bip"ler ücretsiz, anında, dil paketsiz çalışır: dinliyor, anladım, onay gerekli, bitti, hata.
- Nasıl: `winsound.Beep`/`PlaySound(SND_ALIAS)` (standart kütüphane) ile 5 farklı ton; hud.py durum değişimi (`set`) ile eşleşsin; `KUS_SES=sessiz|bip|konus` ayarı; `konus` yalnızca TTS (madde TUR 1 #1) varken. Çalışırken mikrofon açık kalıp kendi bipini dinlememesi için kısa; uzun cümlede STT'yi sustur.
- Zorluk: Kolay
- Güvenlik: Bip metin içermez, sızıntı yok; onay bipi riskli işlemde duyulur ama onay yine açıkça "evet" ister; ses düzeyi düşük varsayılan (sınıf/toplantı).
- Test: durum→ton eşleme tablosu testi (sahte ses sürücüsü); `sessiz` modda hiç çağrı yok; Windows dışı sistemde sessizce atlanır (xvfb/Linux CI'da yok sayılır).

#### 10. Olay izi (trace) günlüğü ve "altın iz" yeniden oynatma testleri
- Neden: Karmaşık işin neden başarısız olduğunu bulmak ve ajanı geceleri/sabahları sistemli iyileştirmek için kayıt şart; şimdi yalnızca RunReport var. Aynı iz CI'da regresyon testi olur ("daha önce çözülen iş hâlâ çözülüyor mu").
- Nasıl: `trace.py`: her çalıştırma için JSONL (zaman, istek metni, yönlendirme kararı, plan, adım, StepResult, süre, doğrulama sonucu); argümanlar `safety` maskeleme ile (parola/token/e-posta desenleri), ekran görüntüsü ve ses YAZILMAZ. `--kontrol` (BACKLOG 7) çıktısına "son 10 çalıştırma özeti". Test tarafında kayıtlı izi sahte yürütücüyle yeniden oynatıp aynı kararları verdiğini doğrula.
- Zorluk: Kolay-Orta
- Güvenlik: Günlük yerelde, boyut sınırlı (ör. 1 MB döner), kullanıcı "izi sil" diyebilsin; sırlar maskelenir ve sızma testi şart (BACKLOG 7 ile aynı yaklaşım); web sayfası metni günlüğe kısaltılarak yazılır.
- Test: gizli desenli girdi günlükte `***` olur; boyut sınırı aşılınca eski kayıtlar düşer; altın iz yeniden oynatma deterministik; günlük yazılamazsa ana akış çökmez.

### D. Öncelik önerisi (hızlı kazanç → büyük etki)
1. Madde 4 (döngü algılama, kolay) + 9 (earcon, kolay) + 10 (iz günlüğü) → hemen güvenlik/gözlenebilirlik.
2. Madde 1 (tıklama merdiveni) + 2 (doğrulama) + 3 (kurtarma) → "karmaşık işi doğru bitirme" çekirdeği; birlikte tek `Planner`/`Pipeline` değişikliği olarak sıralansın.
3. Madde 7, 8 → doğal kullanım. Madde 5, 6 → ses/gecikme; gerçek donanım/model gerektirir (Windows'ta ve mikrofonda test edilmedi).

### E. Doğrulanmadı özeti
Windows gerçek makinede hiçbir şey çalıştırılmadı. Türkçe OCR paketi, edge-tts Türkçe ses adları, sherpa Türkçe modelinin `modeling_unit` türü, UAC güvenli masaüstü davranışı, pywinauto `invoke()`/`click_input` farkı, EOCV'nin %29-35 jeton kazancı ve ReflAct/Plan Verification makaleleri doğrulanmadı.

TUR 2 TAMAM 2026-12-21 01:03

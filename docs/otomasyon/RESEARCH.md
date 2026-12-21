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

---

## TUR 3 (22 Aralık): uzun cümle anlama

Kod DEĞİŞTİRİLMEDİ. Satır numaraları 8eb2df4 sürümüne göredir. Araştırma 0f55b83'te başladı; bu sırada yapıcı 12d8a59 ile `understanding.misread` korumasını ekledi, küme yeni sürümde yeniden çalıştırıldı.

**Yöntem ve sınırı.** Elle yazılmış 80 uzun/dağınık/STT hatalı cümle gerçek `route()` + gerçek `Pipeline.handle_text` içinden geçirildi; yürütücü ve model SAHTEYDİ. Ek olarak 30'a yakın cümle/komut satırı ve 8 planlayıcı senaryosu denendi. "Doğru/yanlış" etiketini ben verdim ve küme bilerek zordur; oranlar gerçek kullanım oranı DEĞİLDİR. Gerçek model, mikrofon ve Windows denenmedi. "Yaptım" sonucu, sahte yürütücü her adıma "oldu" dediğinde görülen durumdur.

### A. Bulgular (çalıştırılarak doğrulandı)

Özet: 0f55b83'te 80 cümlenin 27'sini kural yolu üstlendi, 19'u yanlış ya da eksikti. Yeni `misread` korumasıyla (8eb2df4) bu 19'un yalnızca 1'i düzeldi, **18'i sürüyor**. Ayrıca 10 cümle yanlışlıkla "salt okuma" kilidine düşüyor. Yani kümenin 28'i (%35) model doğru dürüst denenmeden kaybediliyor. Asıl sorun yalnızca modelin gücü değil.

**`misread` neden yetmiyor:** `understanding.py:37-42` ancak metin içinde "ve / sonra / virgül" gibi bir BAĞLAÇ varsa ve bağlaçla ayrılan parçalardan biri fiille bitiyorsa alarm veriyor. Konuşmada bağlaç çoğu kez yok: "... kutusuna tıkla VE kedi videoları yaz" yakalanıyor, "... kutusuna tıkla kedi videoları yaz" yakalanmıyor. Ayrıca `scroll`, `click_nth` ve harita adresi hiç denetlenmiyor (`understanding.py:19,22-30`).

#### A1. "... yaz" ile biten cümlenin TAMAMI ekrana yazılıyor (en ciddi)
`router.py:252` (`(.+)\s+yaz` kalıbı), çağrı `router.py:489`. `research.suspicious` (`research.py:154`) `type_native` fiiline hiç bakmıyor, `misread` ise bağlaç arıyor. `_parts` (`router.py:206`) yalnızca virgül, "sonra", "aç/gir/git" gibi yerlerden böler; "tıkla" ve düz "ve" bölmez.

| Cümle | Beklenen | Olan |
|---|---|---|
| ekranımı izle oradan arama kutusuna tıkla kedi videoları yaz | kutuyu bul, tıkla, "kedi videoları" yaz | `type_native ekranımı izle oradan arama kutusuna tıkla kedi videoları` |
| arama kutusuna tıkla ve kedi videoları yaz | aynı | 0f55b83'te aynı hata; 12d8a59 ile DÜZELDİ (planlayıcıya gidiyor) |
| not defterini aç bugün yapılacaklar yaz sonra alt satıra geç matematik ödevi yaz | iki satır | ikinci satıra `alt satıra geç matematik ödevi` yazılır |
| videoyu duraklat sonra yorumlara in ilk yoruma cevap yaz | yorumlara in | `media pause`, sonra `type_native yorumlara in ilk yoruma cevap` |
| word'e geç selam yaz | pencereye geç, "selam" yaz | `type_native word'e geç selam` |
| hesap makinesini aç 25 çarpı 4 yap sonucu not defterine yaz | hesapla, aktar | `launch calc`, sonra `type_native 25 çarpı 4 yap sonucu not defterine` |

Kullanıcının örneğine benzeyen cümle virgülle ya da "ve" ile planlayıcıya gidiyor, bağlaçsız söylenince yazıya dönüşüyor. Seda modelinin noktalama üretip üretmediği doğrulanmadı. Gerçek yürütücüde metin yalnızca odak bir yazı kutusundaysa doğrudan yazılır; odak belirsizse onay sorulur (`native.py:336-343`, okundu).

#### A2. Bir parçayı yapıp gerisini sessizce atlama
- `router.py:389`: cümlede "kaydır" geçmesi yeterli. "sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla" -> yalnızca `scroll down`, durum "ok", mesaj "Yaptım". "aşağı doğru kaydır kaydır en alttaki iletişim linkine tıkla" da aynı.
- `router.py:326-328`: ilk iki ve son sözcüğe bakıyor, ortası yok sayılıyor. "üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç" -> `click_nth 3`. "ikinci videoyu yeni sekmede aç" -> yeni sekme bilgisi kayıp. "ilk videoyu geç ikinci videoyu aç" -> `click_nth 1` (istenenin TERSİ).
- `router.py:141` ve `460-462`: "önce haritayı aç sonra evden okula yol tarifi al" -> hedefi "önce haritayı aç sonra evden okula" olan harita adresi.
- `router.py:345`: "sağ üstteki profil resmine tıkla açılan menüden ayarlar butonuna bas" -> bütün cümle tek düğme adı oluyor; içinde "ayarlar" geçtiği için gereksiz onay da soruluyor. `suspicious` burada iki fiil görmediğinden (yalnızca "tıkla") yakalamıyor.
- `router.py:305`: "ara butonuna tıkla" -> Google'da "butonuna tıkla" araması.

#### A3. "bul / oku / çevir" sözcüğü bütün cümleyi salt okumaya kilitliyor
`router.py:215-222`, etki `pipeline.py:255` ve `pipeline.py:375`; istem de `READ_PROMPT` oluyor (`planner.py:152`). "ekrandaki arama kutusunu bul ve ona tıkla", "ekrana bak giriş yap butonunu bul tıkla", "youtube'u aç ordan barış manço dönence bul onu başlat", "ilk sonucu aç oku ve bana anlat" cümlelerinde tıklama/açma yasak. Model doğru adımı üretse bile "Salt okuma modunda bu işleme izin verilmedi" ile reddedilir. Kullanıcının "ekrandan bul, tıkla" kalıbı tam buraya düşüyor. 10/80.

#### A4. Konuşma arasındaki nefes cümleyi bölüyor, devamı düşüyor
`audio.py:110`: `rule2_min_trailing_silence=0.4`. Sherpa belgesindeki örnek değer 1,2 sn; kural, bir şey çözüldükten sonra sessizlik eşiği geçince cümleyi bitirir ([sherpa endpoint](https://k2-fsa.github.io/sherpa/ncnn/endpoint.html)). Ayrıca 20 sn kuralı uzun konuşmayı keser.
Doğrulanan sonuçlar: (a) uyandırma sözüyle başlayan cümlenin ikinci parçası `accept_text`ten `None` döner, tamamen kaybolur; (b) F9 ile kabul edilen parça ilk iş sürerken gelirse "Bir işlem sürüyor" ile atılır (`pipeline.py:166-167`), sıraya alınmaz; (c) parçalar birbirinden habersiz ayrı istekler olur. Gerçek konuşmada ne sıklıkta bölündüğü ölçülmedi (mikrofon yok); çıkarım koddan.

#### A5. Belirsiz düğme adında iş bitiyor; DONE.md'deki iddia tutmuyor
DONE.md (B), adayların gözlem olarak planlayıcıya döndüğünü ve onun daha belirgin ad seçtiğini söylüyor. Gerçekte `retryable=False` (`native.py:259`) -> `pipeline.py:466-468` "uncertain" -> `pipeline.py:687-688` hemen dönüş. Senaryo: `click_name Ara` belirsiz döndü, planlayıcı bir daha ÇAĞRILMADI, adaylar kullanıcıya da söylenmedi. "Ara" adlı hem kutu hem düğme gayet olağan: `controls.pick` Edit "ara" + Button "ara" için "ambiguous" veriyor (puan farkı 10, eşik 12; `controls.py:12,46`).

#### A6. Planlayıcı çıktısındaki küçük biçim farkı adımı sessizce yok ediyor
`commands.py:23-30`: `1. click_name Ara`, `click_name: Ara`, `click_name("Ara")`, `done.` -> hepsi `None`. `planner.py:157` uyarı vermeden atlıyor. Senaryo: model `click_name Ara` / `2) type_native kedi` / `done` yazdı; yalnızca tıklama yapıldı ve sahte kontrol "TAMAM" deyince iş "Yaptım" ile bitti. Tırnaklı `click_name "Ara"` ise tırnaklarıyla aranıyor.

#### A7. `look` "bitti" deyince kalan plan atılıyor
`pipeline.py:619-624` "done" döner, `687-688` bütün işi bitirir. Senaryo: `look / type_native ... / key enter` planında görsel model tek tıklamadan sonra done dedi; yazma ve Enter hiç çalışmadı, iş sonu kontrolü (`planner.verify`) de çağrılmadı, durum "ok".

#### A8. Uzun iş için hata bütçesi dar
`pipeline.py:755-759`: bütün istekte tek yeniden planlama hakkı var; ikinci FARKLI adımdaki hata işi bitiriyor (görsel mod açıksa bir son deneme). Ayrıca 20 adım sınırı istek başına. Kısa işte doğru, 8-10 adımlı cümlede yetersiz.

#### A9. Yalnızca eğiten sağlayıcı varsa ekran işi "Yaptım" diyebiliyor
`planner.py:142`: gizlilik doğru korunuyor (ekran gitmiyor), fakat modele "yalnızca done yaz" deniyor. Senaryo: tek adım `list_controls` çalıştı, sonuç "ok / Yaptım". Sınır KALMALI; düzeltilecek olan yanlış başarı mesajı.

#### A10. Gereksiz görünen iki onay
- `safety.py:24,189`: Enter her zaman onay ister. İstemin kendi örneği (`planner.py:70`) `key enter` öğrettiği için "yaz ve ara" her seferinde onaya takılıyor (doğrulandı). Kural gevşetilmemeli; çözüm Enter'dan kaçınmak (bkz. B6).
- `safety.py:22,50`: `ode`, `sil`, `cop` önekleri "Ödev", "Ödevler", "Silgi", "Silivri", "Copy" adlarını da riskli sayıyor (doğrulandı). Eğitim kullanımında "Ödev" sık. Bu bir güvenlik dosyası: önerim değil, kontrolcünün kararı gereken bir not.

#### A11. Koddan okundu, ÇALIŞTIRILMADI (Windows gerekir)
`native.py:585-598` ağaç sırasındaki ilk 40 ADLI öğeyi verir: adsız arama kutusu listede hiç görünmez, uzun sayfada kutu 40'ın dışında kalabilir. `controls.score` adı alt dize olarak arar; model "arama kutusu" derse adı "Ara" olan kutu bulunmaz (saf mantık doğrulandı).

### B. Öneriler (etki/emek sırasıyla)

**B1. Kapsama denetimi: kural yolu cümlenin TAMAMINI açıklamıyorsa bıraksın** (etki çok yüksek, emek küçük; `misread`i genişletir) -> A1, A2
Bir parça ancak her sözcüğü tüketildiyse kural yoluyla çalışsın. `scroll` için izinli sözcük listesi; `click_nth` için en çok 3 sözcük; tırnaksız "... yaz" gövdesinde başka eylem fiili ya da "kutusuna / kısmına / defterine" gibi hedef varsa `None`; harita ve `click_name` gövdesinde eylem fiili varsa `None`. Tek parça bile açıklanamıyorsa BÜTÜN cümle planlayıcıya.
Depo dışında bir taslakla ölçtüm: 19 yanlışın 17'si planlayıcıya geçti; bir doğru cümle de oraya kaydı ("chrome'u kapatma sadece aşağı kaydır"); `test_anlama.py` KNOWN listesinde bozulan yok; testlerdeki 1522 dizgiden 3'ünde sonuç değişti (biri zaten düzeltilmesi gereken, yeni test cümlesi; diğerleri `'oku' yaz` ve `Giriş yap yazanı tıkla`; ilki tırnak kontrolündeki eksikten, ikisi de uygulamada korunmalı). Kalan ikisi: "not defterine merhaba yaz sonra pencereyi sola yasla", "mavi butona bas sonra çıkan kutuya eyüp yaz".
Kabul: A1/A2 cümleleri virgüllü ve virgülsüz `route() is None`; KNOWN aynen geçer; `'oku' yaz` hâlâ yalnızca "oku" yazar; "merhaba dünya yaz" kural yolunda kalır; "ilk videoyu geç ikinci videoyu aç" asla `click_nth 1` üretmez.

**B2. Cümle birleştirme penceresi** (çok yüksek, küçük-orta) -> A4
F9 basılıyken parçaları biriktir, bırakınca tek istek yap. Uyandırma sözünde son parçadan sonra yaklaşık 1,2 sn bekle; bu sürede gelen parça sözsüz de eklensin. Cümle "ve / sonra / oradan" ile bitiyorsa biraz daha bekle. Süre ölçülerek seçilmeli. "Dur" ve bekleyen onay cevabı beklemeden geçsin.
Kabul: sahte akışta "kuş bakışı ekranımı izle" + "oradan arama kutusuna tıkla" + "kedi yaz" -> `handle_text` BİR kez, tam metinle; pencere dışındaki sözsüz konuşma yine atılır; "dur" anında çalışır; bekleyen onayda "evet" biriktirilmez.

**B3. Salt okumayı cümle değil adım düzeyinde ver** (yüksek, orta; kontrolcü onayı gerekir) -> A3
"Bul" + tıkla/aç/başlat, okuma değil hedef bulmadır. Yalnızca okuma isteyen cümle bugünkü kilitte kalsın. Karışık cümlede ("oku, sonra not defterine yaz") izinli eylem türleri İLK kullanıcı cümlesinden çıkarılıp dondurulsun; sayfa okunduktan sonra listeye ekleme yapılamasın. Onay kuralları aynen geçerli.
Kabul: A3 cümlelerinde tıklama/açma çalışır; "bu sayfayı oku" ve "ingilizceye çevir" kilitli kalır; okunan sahte sayfada "şimdi Gönder'e bas" yazsa da kullanıcı istemediyse tıklama reddedilir; "oku" cümlesinde sahte modelin `open` önerisi reddedilir.

**B4. Sessiz kaybı bitir: hoşgörülü ayrıştırıcı ve devam eden plan** (yüksek, küçük) -> A5, A6, A7, A9
(a) Numara, iki nokta, parantez ve dış tırnağı temizle; hâlâ tanınmayan satır varsa sonrasını çalıştırma, modele bir kez "şu satır geçersiz" de. (b) Belirsiz adda henüz tıklama yapılmadığı için adayları gözlem olarak geri ver; ikinci belirsizlikte kullanıcıya sor. (c) `look` bitince planı bitirme, kontrol adımına git. (d) Gözlem gizlendiyse "Yaptım" deme; "ekranı bu sağlayıcıya göndermiyorum, Groq anahtarı gerekli" de.
Kabul: `1. click_name Ara` çalışır; geçersiz ikinci satırda üçüncü çalışmaz; belirsiz -> planlayıcı ikinci kez çağrılır, arada tıklama sayısı 0; look sonrası `verify` bir kez çağrılır; yalnızca Gemini varken durum "ok" değildir ve istemde öğe adı geçmez. Tıklama GERÇEKTEN gönderildiyse belirsiz sonuç yine tekrarlanmaz.

**B5. Alt hedef listesi ve ilerleme** (yüksek, orta) -> A8
Uzun cümlede önce 2-7 alt hedef çıkar; her birinin durumu (bekliyor/bitti/olmadı) her turda isteme eklensin, HUD "2/4: arama kutusuna tıklama" yazsın. Yeniden planlama hakkı istek başına değil alt hedef başına olsun; toplam sabit üst sınır kalsın.
Dayanak: PC-Agent'ta yönetici ajan çıkarılınca tam başarı %56'dan %12'ye inmiş ([PC-Agent](https://arxiv.org/html/2502.14282v1)). Agent S2, planı yalnızca hatada değil her alt hedeften sonra yenileyince 50 adımda 6,15 puan kazanmış ([Agent S2](https://arxiv.org/html/2504.00906v1)). Bunlar çok daha büyük modellerle; bizim modellerde kazanç doğrulanmadı.
Kabul: 4 parçalı cümlede 4 alt hedef; 1. ve 3. hedefte birer kurtarılabilir hata iş bitirmez; bitmemiş hedef varken "Yaptım" denmez, "3/4 yapıldı, kalan: ..." denir; toplam sınır aşılmaz; olumsuz istek ("ama gönderme") yasak olarak listede kalır ve sahte modelin gönderme önerisi çalışmaz.

**B6. Numaralı öğe listesi (metin tabanlı set-of-marks)** (yüksek, orta-büyük; Windows gerekir) -> A10, A11
`list_controls` her öğeye kısa ömürlü numara versin: `[7] Edit "Ara"`; adsız kutuya `[8] Edit (adsız, üst orta)`. Edit/ComboBox ve düğmeler 40 sınırında öne alınsın. Model `click_id 7` desin; tıklamadan önce ad, tür ve pencere yeniden denetlensin. Aynı numaralar ekran görüntüsüne çizilirse görsel model piksel tahmin etmez. "Yaz ve ara" için istem Enter yerine görünen "Ara" düğmesini ya da bilinen sitede arama adresini öğretsin; Enter onayı AYNEN kalır.
Dayanak: Windows Agent Arena'da UIA işaretleri eklemek denenen üç algılama düzeninde de başarıyı artırmış (en iyisi %12,5'ten %19,5'e), ama UIA sorgusu ekrana göre saniyelerden dakikalara çıkabiliyor ([WAA](https://arxiv.org/pdf/2409.08264)). Bu yüzden tarama süresine sınır şart.
Kabul: iki "Ara" varken `click_id` doğru olana gider; pencere değişirse eski numara reddedilir; adsız Edit listede görünür; parola alanı hiç görünmez; "Gönder" numarayla seçilse de onay ister; 100 öğede Edit ilk 40'a girer.

**B7. Alt hedef çıkarımında şemalı çıktı** (orta, küçük-orta; B5 ile)
Groq belgesine göre katı JSON şeması `gpt-oss-20b/120b` ve `qwen3.8-27b` için var; akış ve araç kullanımıyla birlikte desteklenmiyor, tüm alanlar `required`, `additionalProperties:false` olmalı ([Groq](https://console.groq.com/docs/structured-outputs.md)). Bu yüzden yalnızca alt hedef çıkarımında kullan; adım satırları akışta kalsın. Eylem adları İngilizce enum, kullanıcı metni ayrı Türkçe alan: çok dilli araç çağırma çalışmasında baskın hata, parametre değerinin beklenen dilde olmaması ([Lost in Execution](https://arxiv.org/html/2601.05366v1); Türkçe denenmemiş).
Kabul: sahte 400/bozuk JSON'da bugünkü satır biçimine düşer; enum dışı eylem reddedilir; yazılacak metin harfi harfine korunur; şemalı istek yalnızca destekleyen modele gider.

**B8. Komut sözcükleriyle sınırlı STT düzeltmesi** (orta, küçük)
"yutup / youtubu / krom / entere" gibi biçimleri yalnızca açma/arama hedefi ve fiil konumunda düzelt (bu dört biçimle kurulan cümleler bugün kural yoluna girmiyor). Yazılacak metne, kişi adına, parolaya dokunma. Riskli sözcüğe ("sil", "gönder", "öde") düzeltme YAPMA. TUR 1 madde 4'teki kişisel sözlükten farkı: yerleşik ve konuma bağlı. Modelle genel düzeltmeyi önermiyorum: düşük kaynaklı bir dilde büyük model hatayı azaltırken temel Qwen3 bir veri kümesinde sonucu kötüleştirmiş ([çalışma](https://arxiv.org/html/2605.19711); Frizce, Türkçe yok).
Kabul: "yutup aç kedi videosu ara" -> YouTube araması; "yutup yaz" -> "yutup" yazılır; "sill", "gonder" riskli komuta çevrilmez.

**Sıra:** B1 -> B4 -> B2 -> B3 -> B5+B7 -> B6 -> B8. B1 tek başına yetmez: planlayıcıya giden cümle A5-A7'ye takılabilir. 80 cümle, beklenen sonuçlarıyla kalıcı test yapılmalı.

### C. Ek not ve doğrulanmayanlar
- Groq sayfası `llama-3.3-70b-versatile` için 16.08.2026, `llama-4-scout` için 17.07.2026 kapanış tarihi veriyor ([Groq](https://console.groq.com/docs/deprecations.md)); 0f55b83'te varsayılan metin ve görsel model bunlardı. Groq'un model sayfasının okunan kopyası ise llama-3.3'ü hâlâ listeliyor, yani kaynaklar çelişkili; anahtarla denenmedi. eddd4ee varsayılanları değiştirdi. Görsel model kapalıysa "ekranımı izle" hiç çalışmamış olabilir: `vision.py:79-80` hatayı sessizce yutuyor. Kullanıcının sürümünde ilk bakılacak yer burası.
- `qwen3.8-27b` modelinin görüntü kabul ettiği okuduğum sayfadan doğrulanamadı.
- Makaleler sayfa özeti düzeyinde okundu, sonuçları yeniden üretilmedi. Türkçe için uzun talimat ayrıştırma ya da STT düzeltme ölçümü bulamadım.
- Güvenlik sınırları (ödeme/gönderme/silme/indirme/ayar/hesap onayı, sır yazmama, ekranı eğiten sağlayıcıya göndermeme, içerik = veri) hiçbir öneride gevşetilmiyor.

TUR 3 TAMAM 2026-12-22

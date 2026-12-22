# Kuş Bakışı

Windows için Türkçe sesli bilgisayar denetimi. Basit komutlar yerel yönlendiriciye, karmaşık istekler planlayıcıya gider. Windows, gerçek mikrofon, canlı siteler ve gerçek modelle test edilmedi. Linux testlerinin kapsamı ve elle kontrol adımları [kabul raporunda](docs/notes/ASTRA_RAPOR.md).

## Arayüz (Skydive tarzı HUD)
Sohbet penceresi yoktur. Ekranın altında, diğer uygulamaların üstünde yüzen küçük bir logo rozeti ve altında cevap yazısı görünür:
dinlerken turkuaz ses çubukları, çalışırken dönen halkalar, onay gerekince ONAYLA/REDDET. Cevap kartı yazı bitince ~14 sn sonra kaybolur.
Yazı kutusu yalnızca logoya tıklayınca ya da bir tuşa basınca açılır. **Esc** her zaman durdurur; sağ tık + sürükle HUD'ı taşır; sağ tık çift tıklama kapatır.
Windows'ta arka plan şeffaf olacak şekilde yazıldı (`-transparentcolor`), **ama gerçek Windows'ta denenmedi**; yalnızca sanal ekranda (Xvfb) çizimi görüldü (`docs/ui/hud-durumlar.png`).
Seçenekler: `KUS_UI=panel` (Edge/Chrome uygulama penceresinde web paneli), `KUS_UI=strip` (eski küçük şerit). tkinter yoksa şeride düşer.

## Sağlık kontrolü ve iz günlüğü
- `python -m kus_bakisi --kontrol`: hangi anahtar/paket/ayar hazır, hangisi eksik (anahtar DEĞERİ yazılmaz).
- İz günlüğü `%LOCALAPPDATA%\KusBakisi\iz.jsonl`: yalnızca eylem türü ve sonucu; yazılan metin, pano ve arama içeriği kaydedilmez. Kapatmak için `KUS_IZ=0`.

## Dürüst sınırlar (neler denendi, neler denenmedi)
Denendi (otomatik testler, 1087): yönlendirici, planlayıcı, güvenlik/onay kuralları, araştırma ve prompt yazma akışı, iş sonu kontrolü, döngü algılama, iz günlüğü, HUD'ın ve web panelinin sanal ekranda açılması.
**Denenmedi:** gerçek Windows, gerçek mikrofon/ses modeli, gerçek Edge/Chrome penceresi, gerçek API anahtarlarıyla model yanıtları, canlı siteler, HUD şeffaflığı.
Basit işlerde tur sınırı 8, uzun/çok adımlı işlerde 12'dir; aynı (kaydırma/ses dışı) adım üst üste 3 kez denenirse ajan durur.

## Uzun cümleler
- Cümlenin tamamını hızlı kurallar açıklayamıyorsa bütün cümle modele gider. Aynen yazdırmak için: "yaz …" ya da "aynen yaz …".
- "Ekranıma bak / ekranı izle" deyince ekrandaki düğme ve kutu adları ilk istekle birlikte gider (yalnızca eğitimde veri kullanmayan sağlayıcıya).
- Nefes arasında bölünen cümle birleştirilir; F9 basılıyken cümle bitmiş sayılmaz. "Dur" beklemez.
- "Yaz ve ara": Enter yalnızca bilinen bir tarayıcıda, az önce yazılan ve adı birebir "Ara/Arama/Search…" olan kutuda onaysızdır; diğer her yerde (Başlat menüsü, sohbet, form) onay ister.
- Kalan risk: uyandırma sözüyle konuşurken yanındaki kişilerin araya girdiği zararsız sözler en çok 12 saniyeye kadar komuta eklenebilir. Kalabalıkta F9 kullan.
- Zor cümlede model daha çok düşünür ve "Anladım: …" satırı gösterebilir. "Bir de …", "orada …" gibi cümlelerde son 3 istek (yalnızca RAM) modele verilir; Gemini/NVIDIA'ya verilmez.
- Düzeltme: "hayır, ikinci videoyu aç demek istedim", sonra istersen "bunu öğren". Öğretme: "ders sitesi deyince eba'yı aç" (söz en çok 4 sözcük). "ne öğrendin", "ders sitesi sözünü unut". Kayıt: `%LOCALAPPDATA%\\KusBakisi\\ogrenilen.json`. Onay kuralları aynen geçerlidir.
- **Ölçüm:** `Anlama-Testi.bat` ya da `python -m kus_bakisi --anlama-testi`. Hiçbir şeye tıklamaz, ekranı okumaz; sabit cümleleri kendi anahtarınla modele sorar ve puan verir. Gerçek modelle puan henüz ölçülmedi.

## Akıllı katmanlar (hepsi birim testli; gerçek Windows'ta denenmedi)
- **Bağlam (`context.py`)**: "onu kapat", "tekrar aç", "aynısını yap". Yalnızca RAM, son 5 uygulama/adres; yazılan metin, pano, parola ve token'lı adres saklanmaz; bellek boşsa ne kastedildiğini sorar. Pencere kapatma yine onay ister.
- **İş sonu özeti (`summary.py`)**: "Yaptım: …" / "Yapamadım." / "Onay vermedin, yapmadım." Gizli veri sızdırmaz. Sesli okuma (TTS) bağlı DEĞİL; yalnızca HUD'da görünür.
- **Doğrulama (`verify.py`)**: uygulama açma ve pencere odaklama sonrası ekran durumuna bakar; iki başarısızlıktan sonra durur. Web adresi açmada doğrulama yoktur (yönlendirmeler yanlış alarm verir).
- **Hata kurtarma (`recovery.py`)**: yalnızca bekleme/kaydırma dener, hiçbir zaman tıklamaz. Parola, izin veya güvenlik (UAC) penceresi görürse durur ve "Ben dokunamam" der.
- **Kontrol seçimi (`executors/controls.py`)**: ada göre tıklarken birden çok eşleşme varsa tıklamaz, seçenekleri listeler. Sesle seçme henüz yok.
- **Uygulama profilleri (`profiles.py`)**: Not Defteri/Chrome/Gezgin için yerleşik kısayollar; `%LOCALAPPDATA%\KusBakisi\profiller\*.json` ile eklenebilir. Yalnızca tuş ve ada göre tıklama; komut çalıştırma yok; hepsi normal güvenlik hattından geçer.

## Kurulum (Windows 10/11, Python 3.11+)
```
python -m pip install -e ".[dev,windows,audio]"
copy .env.example .env      # yalnızca kullanılacak hizmetlerin ayarlarını gir
python -m kus_bakisi
```

### Ses modeli (yerel, ücretsiz)
1. Hugging Face'ten `seda-v0.2` modelini indir (repo adı: `atasoglu/seda-v0.2`; adı/sürümü kontrol et, değişmiş olabilir). Gerekli dosyalar: `encoder.int8.onnx`, `decoder.onnx`, `joiner.int8.onnx`, `tokens.txt` (+ isteğe bağlı `lm/rnnlm.int8.onnx`, `lm/2gram.fst`).
2. Klasöre koy: `%LOCALAPPDATA%\KusBakisi\models\seda-v0.2\`. Aday modeller aynı `models\` altında kendi klasöründe durur (`seda-v0.2-tiny`, `zipformer-asr-turkish-v1`).
3. Hangisi sende en iyisi: `python -m kus_bakisi.audio --bench` (12 komutu okursun, hata oranı ve süre yazar). Kazananı `.env` içine `STT_MODEL=<klasör adı>` yaz.
4. Mikrofon denemesi: `python -m kus_bakisi.audio --demo`.

### Chrome bağlantısı
- Chrome 144+ ise: Chrome'da `chrome://inspect/#remote-debugging` aç, uzaktan hata ayıklamayı etkinleştir; ilk bağlanışta çıkan "İzin ver"i onayla. Günlük profilin kullanılır.
- Olmazsa ya da eski Chrome'da: uygulama Chrome'u ayrı bir profille açar (`%LOCALAPPDATA%\KusBakisi\profile`); orada ilk seferde siteleri bir kez giriş yapman gerekir.
- Hızlı deneme: `python -m kus_bakisi.executors.chrome --demo` (hangi yolun seçildiğini `mode=` olarak yazar).

## Kullanım

F9 basılıyken konuşun. “Kuş bakışı” ile başlayan komutlar için de uyandırma yolu bulunur. Önce boş bir belgede “Dur” ve fareyi köşeye götürmeyi deneyin. Etkin iş varken gelen ikinci komut kuyruğa alınmaz.

| İstek | Beklenen davranış |
| --- | --- |
| “Google’a git” | Model çağrısı olmadan Google’ı açar. |
| “YouTube’a gir, lofi müzik ara, ikinci sonucu aç” | Video aramasını aynı sekmede yapıp ikinci video başlığını seçer. |
| “Not defterini aç, ‘Merhaba, sonra görüşürüz!’ yaz” | Düzenleyici odağını denetler. Tırnak içi tek bir metindir. |
| “Dosya gezginini aç, İndirilenler’e git” | Öndeki Gezgin penceresinde ilgili UIA öğesini arar. |
| “Ayarları aç, sisteme git” | Onayla Sistem sayfasına yönelir. |
| “Hesap makinesini aç, geçmişi göster” veya “Paint’i aç, fırçaları aç” | Uygulamanın görünür denetimlerini Türkçe ve İngilizce adla arar. |
| “Pencereyi -320 25 konumuna taşı”, “pencereyi 800 x 600 boyutlandır”, “pencereyi kapat” | Ön plandaki pencereyi hedefler. Kapatma için onay gerekir. |
| “Shift tuşunu 2 saniye basılı tut” | Shift, Ctrl, Alt veya bir yön tuşunu en fazla beş saniye tutar. |
| “Panoya kopyala Merhaba”, “panodan yapıştır” | Onaylı düz metin işlemleri. Bilinen parola yöneticileri ve kaynağı belirsiz yapıştırmalar engellenir. |
| “Şu düğmeye bas” | Görsel mod açıksa her eylem öncesi yeni görüntü ve UIA listesi alır. |
| “Sayfayı özetle”, “ekrandaki başlığı bul” | Salt okuma. Modelin yazma, tıklama ve gönderme yetkisi yoktur. |

Tırnaksız “yaz …” ifadesinden sonra cümlenin geri kalanı dikte kabul edilir. Birden fazla eylemi ayırmak için virgül, “sonra” veya “ardından” kullanın. Kullanılan matematiksel sayıların ve noktalamanın ses tanıyıcı tarafından doğru yazılması gerekir.

### Medya ve gezinme
"Sonraki/önceki video" (YouTube Shorts ve TikTok'ta ok tuşları, YouTube izleme sayfasında Shift+N/P), "duraklat", "oynat", "sesi kapat/aç", "10 saniye ileri/geri sar", "hızı 1.5 yap", "tam ekran" (sayfadaki `<video>`), "geri git", "ileri git", "yenile", "en alta/en üste git". Çıplak "durdur" işi keser; "videoyu durdur" videoyu duraklatır. Siteler: TikTok, Shorts, Reddit, Twitch, Netflix, LinkedIn, Haritalar, Drive, Takvim, Çeviri. TikTok/Shorts tuşları gerçek sitelerde DENENMEDİ; siteler tuş davranışını değiştirebilir.

### Ek yetenekler (zamanlayıcı, kayıtlı işler, hesap işlemleri)

- Pencere: "pencereyi sola/sağa yasla", "büyüt", "küçült" (Win+ok tuşları).
- Ekrandaki metne göre: "Giriş yap yazanı tıkla", "lofi başlıklı videoyu aç".
- Zamanlayıcı: "10 dakika sonra sesi kapat", "5 dakika sonra bana hatırlat: süt al", "zamanlayıcıları iptal et".
  Yalnızca video/gezinme/adres açma ve uyarı zamanlanır (en çok 12 saat, 10 adet); "Dur" hepsini iptal eder.
- Kayıtlı işler: "ders modunu kaydet: Google'a git, sesi kapat", "ders modunu çalıştır/sil", "kayıtlı işleri listele".
  Kayıtlı cümle normal hattan geçer; tüm güvenlik/onay kuralları geçerlidir. Hassas içerik kaydedilmez.
- Seçili metin: "seçili yazıyı çevir/açıkla" (salt-okuma modu).
- Hesap işlemleri: "beğen", "takip et/abone ol", "kaydet" — HER ZAMAN onay ister. Düğme adları gerçek sitelerde DOĞRULANMADI.

- Ses: "sesi artır/kıs", "sesi biraz kıs", "sesi yüzde 30 yap" (Windows ses tuşlarıyla; "yüzde" yaklaşık).
- Sekme: "yeni sekme aç", "sonraki/önceki sekme", "üçüncü sekmeye geç".
- Yakınlaştırma (sayfa): "yazıyı büyüt/küçült", "yakınlaştır yüzde 150", "yakınlaştırmayı sıfırla".
- Masaüstü: "masaüstünü göster", "tüm pencereleri küçült", "pencere değiştir".
- Instagram: "instagram bildirimleri", "instagram mesajlarım", "keşfete git" (yalnızca sayfa açar).

- YouTube: "reklamı geç", "altyazıyı aç/kapat", "sinema modu", "mini oynatıcı", "yorumlara in", "kanala git"; sayfalar: "youtube abonelikleri", "youtube geçmişi", "izleme listemi aç", "beğendiğim videoları aç", "youtube studio".
- Claude / ChatGPT: "claude'u aç", "chatgpt'yi aç", "claude projeleri aç"; "Claude'a sor: <soru>", "ChatGPT'ye sor: <soru>"; "seçili yazıyı claude'a gönder"; "bu sayfayı chatgpt'ye özetlet".
  Gönderme HER ZAMAN onay ister (metin üçüncü tarafa gider). Kart/kimlik/parola içeren metin gönderilmez. Kendi Chrome oturumunu kullanır; oturum kapalıysa "yazı kutusu bulunamadı" der. Kutu seçicileri ve YouTube düğme seçicileri gerçek sitelerde DOĞRULANMADI.

- Spotify çalma (Premium): "spotify duraklat", "spotify devam et", "spotify sonraki/önceki şarkı", "şu an ne çalıyor", "spotify'da çalışma müziği çal". Yeni izin kapsamları eklendi: token dosyasını silip yeniden giriş yapmak gerekir. Etkin bir Spotify cihazı açık olmalı. Arama uç noktası dev modunda kısıtlı olabilir (doğrulanmadı).
- Saatli hatırlatma: "14:30'da hatırlat: nöbet" (en çok 12 saat sonrası; yalnızca uyarı, tekrar yok).
- Notlar: "nota ekle: süt al", "notlarımı oku" (yerelde notlar.json; kart/kimlik/parola içeren not kaydedilmez).
- Ekran görüntüsü: "ekran görüntüsü al" (Win+PrintScreen; yerelde Resimler\Ekran Görüntüleri'ne kaydolur, hiçbir yere gönderilmez).

- Hızlı yanıtlar (modelsiz, yerelde): "saat kaç", "bugün günlerden ne", hesap ("5 çarpı 3 kaç eder", "(3+4)*2", "2 üssü 10").
- Pomodoro: "25 dakika odaklan" / "pomodoro başlat" (25 dk sonra mola uyarısı, 30. dk'da dönüş uyarısı; "Dur" iptal eder).
- Çeviri: "merhaba dünya ingilizceye çevir" (Google Çeviri'yi açar; metin Google'a gider, kart/kimlik içeren metin açılmaz).
- Arama kısayolları: "fatsa hava durumu", "namaz vakitleri", "dolar kuru", "puan durumu"; "fatsa yol tarifi" (Haritalar).
- Okul siteleri: "e-okul aç", "mebbis aç" (yalnızca sayfayı açar, giriş yapılmaz).

- YouTube Shorts kaydırma: "youtubeta which house do you choose to relax videolarını kaydır" (aramayı açar, ilk Short'a girer, 10 video 6'şar sn aralıkla kaydırır); "20 video kaydır", "10 video kaydır 4 saniyede bir". "Dur" durdurur.
- Proje belleği: "proje belleğine ekle: kuş bakışı: Chrome testi bekliyor", "aktif proje kuş bakışı", "kuş bakışı projesini göster". `%LOCALAPPDATA%\KusBakisi\projeler.json` (yerel; hassas içerik kaydedilmez).
- Claude ↔ ChatGPT iletişimi: "claude ile gpt arası iletişim kur: <konu>" veya "şu projeyi ilerlet". İki sekme açar; Claude'un yanıtını bir ARABULUCU MODEL ChatGPT'ye hitap eden yeni bir mesaja çevirir (kopyalamaz), ChatGPT'nin yanıtını da aynı şekilde Claude'a iletir; varsayılan 3 tur (en çok 6). Başlamadan HER ZAMAN onay ister; proje notları ve konu bu iki servise gider. Arabulucu yalnızca verisini eğitimde kullanmayan sağlayıcılarla çalışır (Groq/Cerebras/NVIDIA anahtarı gerekir); yoksa kısa bir şablonla iletir. Yanıtlar veri sayılır, komut olarak çalıştırılmaz; kart/kimlik/parola algılanırsa durur; "Dur" keser. Tur sonunda özet proje belleğine yazılır.
  Yanıt okuma ve kutu seçicileri (claude.ai / chatgpt.com) gerçek sitelerde DOĞRULANMADI; site arayüzü değişirse bozulabilir.

> Bunların hepsi yalnızca sahte nesnelerle test edildi; Windows/gerçek siteler okulda denenmeli.

## Sınırlar ve gizlilik

- Ekran görme: `.env`'de `GROQ_API_KEY` varsa varsayılan AÇIK (ekran görüntüsü yalnızca Groq'a gider; NVIDIA ve Gemini'ye asla). Kapatmak için `KUS_VISION=0`. Uyumlu bir görsel sağlayıcı gerekir. `GROQ_VISION_MODEL` ile hesapta kullanılabilen model seçilebilir. Mevcut model adları, ücretsiz kotalar ve hizmetlerin güncel veri politikaları doğrulanmadı.
- Görsel mod açıkken tüm monitörler görüntüye girebilir. Özel belgeleri kapatın. Kod, eğitimde kullanım işareti açık olan sağlayıcılardan görüntüyü ve sayfa içeriğini saklar. Normal kullanıcı isteği bir dış sağlayıcıya gidebilir. Parola, kart veya kimlik bilgisi söylemeyin.
- Planlayıcı basit işte en fazla 8, uzun işte 12 tur; görsel döngü en fazla sekiz gözlem kullanır. Bir istekte en fazla 20 yürütme adımı vardır. Görsel hata için en fazla iki yeniden deneme yapılır. Sonucu belirsiz onaylı işlem otomatik yinelenmez.
- Sesli onayda 15 saniye sessizlik ret sayılır. Onaydan sonra hedef yeniden kontrol edilir. Güvenlik reddi kalan adımları durdurur. “Dur” daha önce gönderilmiş bir işlem için geri alma yapamaz.
- Spotify için `SPOTIFY_CLIENT_ID` ve kayıtlı yönlendirme adresi gerekir. Varsayılan adres `http://127.0.0.1:8888/callback`. “Spotify’da tüm playlistlerimden karma playlist oluştur” isteğinde onaydan sonra yalnızca yeni özel liste oluşturulması hedeflenir. İlk kullanımda hesap izni gerekebilir. Gerçek hesapta test edilmedi.

## Test ve süre ölçümü

```bash
python -m pytest -q
python tools/check_chromium.py --executable "<Chromium ikilisinin tam yolu>"
python -m kus_bakisi.benchmark --bench
python -m kus_bakisi.benchmark --bench --voice
```

İkinci komut yerel deneme sayfalarını kullanır. Son iki komut Google’a gerçek istek gönderir. İlk bağlantı soğuk, sonraki 30 deneme sıcaktır. Ses modunda her denemede “Google’a git” denir. Sıcak medyan ve p95 ayrı yazılır. Sesin bitişi son yüksek sesli 100 ms bloğuna göre tahmin edilir. Mikrofon gürültüsü tahmini etkileyebilir. İki saniye hedefi henüz ölçülmedi.

## Kuzgun

[Arayüz ve kullanım örneği](docs/KUZGUN.md) · [Devir notu](docs/notes/DEVIR.md) · [Kabul raporu](docs/notes/ASTRA_RAPOR.md)

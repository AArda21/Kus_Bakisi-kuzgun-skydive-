# Kuş Bakışı

Windows için sesle, eller serbest bilgisayar kontrolü. Basit komutlar modelsiz ve hızlı çalışır; karmaşık işleri ücretsiz modeller adım adım planlar. Tasarım ve plan: `docs/superpowers/plans/`.

## Kurulum (Windows 10/11, Python 3.11+)
```
pip install -e .[dev,windows,audio]
copy .env.example .env      # en az bir ücretsiz anahtar doldur (Groq önerilir)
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
F9'a basılı tutup konuş ya da "kuş bakışı ..." diye başla (uyandırma sözü Türkçede doğrulanmadı; tanınmazsa F9 kullan).
- "Google'a git, kedi videoları ara, ilk sonucu aç" (modelsiz)
- "sekmeyi kapat", "aşağı kaydır", "hesap makinesini aç"
- "Dur" her an durdurur. Ödeme, gönderme, silme, ayar, indirme gibi adımlarda "evet/hayır" ister (15 sn sessizlik = hayır).
- Karmaşık cümleler ücretsiz model zincirine gider: Groq → Cerebras → NVIDIA → Gemini Flash-Lite → yerel Ollama. Gemini'ye sekme başlıkları/adresleri ve ekran görüntüsü gitmez.
- Model adları sık değişir: `GROQ_MODEL`, `CEREBRAS_MODEL`, `NVIDIA_MODEL`, `GEMINI_MODEL` ortam değişkenleriyle değiştir.

## Kuzgun AI'ye bağlama
```python
from kus_bakisi.api import KusBakisi
app = KusBakisi()
await app.start()
report = await app.handle_text("Google'a git, kedi videoları ara")
```
`confirm` verilmezse riskli adımlar çalışmaz.

## Bilinen sınırlar
Parola/kart yazılmaz. Chrome dışı uygulamalarda yalnızca açma ve kısayol tuşu var. Görüntü tabanlı canlı izleme, kayıtlı iş akışları ve ChatGPT/Claude abonelik yolu ikinci aşamada. Kodun Windows/Chrome/mikrofon kısımları Linux'ta sahte nesnelerle test edildi; gerçek makinede ilk denemede ayar gerekebilir.

## Test
`pytest` (Linux ve Windows'ta çalışır, tarayıcı/mikrofon gerektirmez).

## v0.2 eklentileri

- **Gözlem döngüsü (`read`)**: model sayfayı okuyup bir sonraki adıma karar verir (en çok 8 tur / 20 adım). Sayfa metni, eğitimde kullanan sağlayıcıya (ücretsiz Gemini) gönderilmez.
- **Spotify**: `.env`'ye `SPOTIFY_CLIENT_ID=...` yaz (developer.spotify.com/dashboard → uygulama oluştur, Redirect URI `http://127.0.0.1:8888/callback`). "Spotify'da tüm playlistlerimden karma playlist oluştur" → onay ister → ÖZEL playlist açar. İlk kullanımda tarayıcıda izin sayfası açılır. Spotify geliştirici modunda 403 verirse bunu bana bildir.
- **Fare/klavye**: `tıkla`, `çift tıkla`, `sağ tıkla`, `yaz <metin>`, `<ad> düğmesine tıkla` (UI Automation), `<ad> penceresine geç`; planlayıcı ayrıca `click_at x y`, `drag`, `wheel`, `list_controls` kullanır. Parola alanına yazmaz; riskli adlı öğeye tıklamadan önce sorar; fareyi ekran köşesine götürmek her şeyi durdurur. "yaz ..." cümlesinde virgül/"sonra" metni böler.
- Bilinen sınır: `drag` başlangıç ve bırakma noktasındaki öğe adına bakar (Çöp/Geri Dönüşüm/Sil... → onay); `mouse_move` denetlenmez; ekran dışı koordinat reddedilmez, başarısız adım olur.
- Windows'ta elle doğrulanacaklar (Chrome'da parola kutusuna `yaz` denemesi dahil — onay istemeli): UIA (`IUIA().iuia` çağrıları), SendInput ile Türkçe karakter, fare köşesi acil durdurma, READ_JS gerçek Chrome'da, Spotify girişi.
- **Ekrana bak (`look`)**: planlayıcı gerekirse ekran görüntüsü + UIA öğe listesiyle görüntü modelinden en çok 8 adım ister; her adım yine güvenlik kapısından geçer. Varsayılan KAPALI: `KUS_VISION=1` ve Groq/NVIDIA anahtarı gerekir (ekran görüntüsü eğitimde kullanan sağlayıcıya gitmez). Gerçek modelle denenmedi.

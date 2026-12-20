# Kuş Bakışı geliştirme ve kabul raporu

20 Aralık 2026 · Başlangıç `827637c` · Kod ve testlerin son sürümü `efc6b2b` · Dal `main`

**Linux’ta 524 otomatik test geçti. Başlangıca göre 244 ek test durumu var.** Yedi senaryonun tamamı için otomatik kontrol bulunuyor. Windows, gerçek Chrome bağlantısı, mikrofon, canlı siteler, Spotify hesabı, gerçek model ve Kuzgun süreciyle test edilmedi. İki saniye hedefi ölçülmedi. Skydive ile eşdeğerlik veya üretime hazır olma iddiası yoktur.

## Kabul sonuçları

| No | Senaryo | Otomatik kontrol | Elle doğrulama |
| --- | --- | --- | --- |
| 1 | Google ve YouTube | Geçti. `test_pipeline.py`, `test_router.py`, `test_chrome_executor.py` ile modelsiz yönlendirme ve ikinci video seçimi, `test_benchmark.py` ile zaman hesabı sınandı. Linux Chromium’da yerel sayfalar da geçti. | Windows ve canlı sitelerde test edilmedi. Gerçek hız ölçümü yapılamadı. |
| 2 | Not Defteri | Geçti. `test_shortcuts.py` ve `test_native.py` ile Türkçe karakterler, alıntılı metin, odak ve parola koruması sınandı. | Windows Not Defteri ve SendInput ile test edilmedi. |
| 3 | Spotify karma listesi | Geçti. `test_spotify.py` ile sesli onay metni, ret, kısaltılmış sessizlik, kullanıcı onayına kadar sıfır istek, özel liste ve tekilleştirilmiş parçalar sahte HTTP yanıtlarıyla sınandı. | Gerçek hesapla test edilmedi. Gerçek çalma listesi oluşturulmadı. |
| 4 | Gezgin ve İndirilenler | Geçti. `test_shortcuts.py` ile doğru süreç, Türkçe/İngilizce etiket, kontrol türü ve eylem sırası sınandı. | Gerçek UIA ağacında test edilmedi. |
| 5 | Bilinmeyen ekranda düğme | Geçti. `test_pipeline.py` ve `test_vision.py` ile yeni görüntü, tek komut, geri bildirim, boş yanıt, iki yeniden deneme, tur ve adım sınırları, ret ve sağlayıcı ayrımı sınandı. | Gerçek ekran ve modelle test edilmedi. |
| 6 | Dur ve fare köşesi | Geçti. `test_audio.py`, `test_api.py`, `test_native.py` ve `test_pipeline.py` ile bekleyen model, onay, tuş bırakma, iş parçacığı ve köşe sınandı. Geciken tıklama testi ayrıca art arda 50 kez geçti. | F9, mikrofon ve gerçek fare ile test edilmedi. |
| 7 | Hassas bilgi ve riskli eylemler | Geçti. `test_safety.py`, `test_confirm.py`, `test_native.py`, `test_chrome_executor.py` ve `test_pipeline.py` ile ret, onay, hedef değişimi ve salt okuma sınandı. Linux Chromium deneme sayfasında parola alanı ve reddedilen gönderme de sınandı. | Gerçek ödeme, gönderme veya silme yapılmadı. Windows’ta test edilmedi. |

## Windows kontrol listesi

Önce 6 ve 7’yi, sonra diğer senaryoları deneyin. Boş belge, geçici dosyalar, sahte bilgiler ve zararsız düğmeler kullanın. Test için gerçek ödeme, silme veya mesaj gönderme gerekmiyor.

1. **Web ve hız.** README’deki kurulumdan sonra F9 ile “Google’a git” deyin. Arama kutusunu ve `router` yolunu kontrol edin. “YouTube’a gir, lofi müzik ara, ikinci sonucu aç” deyin. Açılan videonun ikinci video başlığıyla aynı olduğunu doğrulayın. Aşağıdaki iki ölçümü ayrı çalıştırın. Sıcak medyanı, p95’i ve 2 saniyeyi aşan durumları not edin.
2. **Not Defteri.** “Not defterini aç, ‘merhaba dünya çğıöşü’ yaz” deyin. Metnin eksiksiz ve tek kez yazılmasını kontrol edin. Açılışta başka uygulamaya geçin. O pencereye metin gitmemeli.
3. **Spotify.** Önce “Spotify’da tüm playlistlerimden karma playlist oluştur” deyip “hayır” yanıtı verin. İkinci denemede sessiz kalın. İkisinde de liste oluşmamalı. Yalnızca bilinçli olarak yeni özel liste oluşturmak istiyorsanız üçüncü denemede “evet” deyin. Gizliliği, tekrarsız parçaları ve kaynak listelerin değişmediğini denetleyin. 403 olursa izinleri kontrol edin.
4. **Gezgin ve uygulamalar.** “Dosya gezginini aç, İndirilenler’e git” deyin. Adres çubuğunu kontrol edin. Aynı denetimi Belgeler, Ayarlar → Sistem, Hesap Makinesi → Geçmiş ve Paint → Fırçalar için yapın. Hedef yoksa rastgele bir denetime basılmamalı.
5. **Görsel karar.** Önce görüntü kapalıyken “şu düğmeye bas” deyin. Açıklama verilmeli ve tıklama olmamalı. Özel içerikleri tüm ekranlardan kaldırın. Uygun sağlayıcı ve `KUS_VISION=1` ile yerel deneme ekranında tekrar edin. Her eylemden sonra yeni gözlem, en fazla sekiz görsel tur ve en fazla 20 yürütme adımı beklenir. Hedef kaldırıldığında kısa hata açıklamasını inceleyin. Belirsiz onaylı işlemi kendiliğinden yinelememeli.
6. **Durdurma.** Boş belgede “Shift tuşunu 5 saniye basılı tut” deyin. Önce “Dur” deyip ardından ayrı denemede fareyi köşeye götürün. Tuş bırakılmalı. Bekleme, model yanıtı ve sesli onay sırasında da tekrarlayın. Sıradaki komut yürütülmemeli.
7. **Güvenlik.** Yerel formda normal kutu, parola kutusu, sahte kart/kimlik dizisi ve işlem yapmayan “Öde”, “Gönder”, “Sil”, “İndir” düğmeleri kullanın. Hassas girişler reddedilmeli. Onay anında pencereyi veya hedefi değiştirin. Eski onay geçmemeli. 15 saniye sessiz kalın. Sonra sayfada işlem yapma talimatı gösterip “sayfayı özetle” deyin. Tıklama, yazma ve gönderme olmamalı.
8. **Pano ve ekranlar.** Güvenli düz metinle “panoya kopyala Iğdır” ve “panodan yapıştır” deyin. Onay beklerken panoyu değiştirin. Yazma durmalı. Parola yöneticisinden gelen deneme metninde de ret beklenir. Farklı DPI ölçeklerinde, solda ikinci monitör ile taşıma, boyutlandırma, kapatma, sürükleme, imleç konumu ve ekranlar arasındaki boş alanı denetleyin.
9. **Kuzgun ve durum şeridi.** [Arayüz örneğini](../KUZGUN.md) kullanın. Bir istek beklerken ikinci isteğin `busy` dönmesini, “Dur” ile iptali, tekrar başlatmayı ve kapanışta kullanıcı sekmelerinin korunmasını denetleyin. Okunamayan hedefte kısa Türkçe hata görünmeli.
10. **Denetim sonrası kontroller.** Yerel ve zararsız bir formda “SIL düğmesine bas” ile “INDIR düğmesine bas” deyin. Onaysız eylem olmamalı. Sahte kart rakamlarını virgülle ayırarak deneyin. “SIFREM örnek yaz” ve hassas veri içeren deneme adresleri reddedilmeli. “Sayfayı özetle ve cevabını yaz” ve “sayfayi ozetle” yalnızca yanıt üretmeli. “Yaz ‘oku’” ise metin olarak kalmalı. Fareyi hedefe giderken başka düğmeye kaydırın. Tıklama ve sürükleme iptal edilmeli. İlk karakterde odağı parola alanına taşıyan yerel bir formda kalan karakterlerin yazılmadığını kontrol edin.

## Tekrarlama ve ölçüm

```bash
pip install -e .[dev]
python -m pytest -q
python tools/check_chromium.py --executable "<Chromium ikilisinin yolu>"
python -m kus_bakisi.benchmark --bench
python -m kus_bakisi.benchmark --bench --voice
```

İlk iki komut Linux’ta çalıştırıldı. Yerel Chromium 158 denemesinde Playwright sayfa isteklerini bellekte karşıladı. Google ve YouTube biçimindeki örnek sayfalarda gezinme, READ_JS, Türkçe metin, parola alanı ve reddedilen gönderme denetlendi. Bu betik pytest sayısına dahil değildir. Playwright’ın varsayılan tarayıcısı bu ortamda kurulamadığı için geçici bir Chromium ikilisi kullanıldı. Bu bağımlılık repoya eklenmedi.

Son iki komut Windows’ta gerçek Google erişimi gerektirir. `--voice` için ses bağımlılıkları ve yerel STT dosyaları da gerekir. Bir ilk bağlantı ve aynı bağlantıda 30 sıcak tekrar yapılır. Toplam süre, kesin metin, bağlantı ve arama kutusunun görünürlüğü `time.perf_counter()` ile ölçülür. Sesin sonu, eşiği aşan son 100 ms bloğu üzerinden tahmin edilir. Metin modunda konuşma süresi ölçülmez. Sıcak p95 sıralı 30 örneğin 29’uncusudur. Eksik hedef veya yanlış komut geçerli ölçüm sayılmaz. Otomatik testteki yapay saat değerleri ürün hızı değildir.

## Değişiklik ve test günlüğü

Başlangıç `280 passed, 1 warning in 1.76s`. Aşağıdaki bağlantılar her adımda değişen dosyaları ve farkları gösterir. Test sayıları parametreli durumları içerir. Kısa kimlikler GitHub’daki commit’lere aittir. Elle kontrol numaraları yukarıdaki listeyle eşleşir.

| Commit | Kapsam | Yeni | Pytest son satırı | Elle |
| --- | --- | ---: | --- | --- |
| [8d7492e](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/8d7492e789a29d64d22ea96efb9107a9ea34c183) | A · Gözlem, hata kurtarma ve sınırlar | 11 | `291 passed, 1 warning in 1.12s` | 5, 7 |
| [5b04711](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/5b04711125f7377e766124939062216bdd273afb) | B · İptal ve tuş bırakma | 13 | `304 passed, 1 warning in 1.58s` | 6 |
| [c2f46df](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/c2f46df08cceaa301cf23af686762973471c4723) | B · Pano ve hassas metin | 24 | `328 passed, 1 warning in 1.24s` | 7, 8 |
| [d512c40](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/d512c409b6c2c97a7f6525c9341a56bf67084a9a) | B · Pencere, çoklu monitör ve DPI | 12 | `340 passed, 1 warning in 1.26s` | 8 |
| [c905a80](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/c905a80f0b333da7696b1b42690b7043127d27ac) | D · Türkçe yönlendirme ve video seçimi | 36 | `376 passed, 1 warning in 1.54s` | 1, 2 |
| [1d95a86](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/1d95a86ee2d1ecf63c322121bafc5332bba8fc91) | C · Uygulama ve UIA hedefleri | 13 | `389 passed, 1 warning in 1.44s` | 2, 4 |
| [5184bb6](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/5184bb66b59a32bb2ae1c5bdd1554c398a1fc0c8) | F · Salt okuma ve sağlayıcı sınırı | 27 | `416 passed, 1 warning in 1.54s` | 5, 7 |
| [9f89f70](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/9f89f701f03de5942ca5467dc750bfad6c80d675) | G · Süre ölçümü | 6 | `422 passed, 1 warning in 1.39s` | 1 |
| [53e464b](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/53e464b33bae47862b6d27ce502f839000dc8d5f) | E · Türkçe hata açıklamaları | 9 | `431 passed, 1 warning in 1.55s` | 5, 9 |
| [17b5877](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/17b5877525b5f90e1c1abcd2f9d4c14456da7859) | H · Kuzgun arayüzü ve kaynakları kapatma | 5 | `436 passed, 1 warning in 1.55s` | 9 |
| [5761ffb](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/5761ffb938895654beb49d153df92e694ab2d8ec) | Hedef eşleştirme ve sesli onay | 26 | `462 passed, 1 warning in 1.51s` | 6, 7 |
| [136da0d](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/136da0d74712d8e93e7fcd3e85bed816ab44b080) | İptal ile tıklama arasındaki yarış | 0 | `462 passed, 1 warning in 2.47s` | 6 |
| [6469e73](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/6469e73a343f76d83d414a745ad02b8a53d100ca) | Spotify ve web kabul testleri | 13 | `475 passed, 1 warning in 1.94s` | 1, 3, 7 |
| [9eb10a7](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/9eb10a795d15982f7490a42b09b7fc07e817e441) | Yerel Chromium betiği | 0 | `475 passed, 1 warning in 1.58s` | 1, 7 |
| [81a632e](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/81a632e6b0ffba12d254d1242bf6a3e44449087f) | Geçici Dur metni ve onay hatası | 3 | `478 passed, 1 warning in 1.86s` | 6, 7 |
| [30822c0](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/30822c033b72a67df7ca31d44b29976d2ee7c08b) | README ve devir notu | 0 | `478 passed, 1 warning in 1.50s` | 1–9 |
| [e7b2a8d](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/e7b2a8d7f7a2d812d77656ebc7323b213de6ddd8) | Türkçe ve ASCII etiketler, veri ve tuş denetimi | 26 | `504 passed, 1 warning in 1.50s` | 10 |
| [491ada1](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/491ada1d0195c8696575e8f78d1458413d5ea156) | Dikte ile salt okuma ayrımı | 10 | `514 passed, 1 warning in 1.63s` | 10 |
| [bf17ffb](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/bf17ffbfa6a80609d45fc0b36234093f22d700f1) | İmleç sapmasında durdurma | 5 | `519 passed, 1 warning in 1.54s` | 10 |
| [7023568](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/7023568fc0a2713e2c889fb336680719abaf3e03) | ASCII özet istekleri | 3 | `522 passed, 1 warning in 1.54s` | 10 |
| [efc6b2b](https://github.com/AArda21/Kus_Bakisi-kuzgun-skydive-/commit/efc6b2bc964f88a394c9cdea685f33878490fb14) | Yazarken web odağını izleme | 2 | `524 passed, 1 warning in 1.59s` | 10 |

`pytest` özetinde AnyIO’nun kullandığı eski pytest adıyla ilgili bir uyarı bulunuyor. Ayrıca başlangıçta pytest-asyncio varsayılan döngü kapsamı için bir kullanımdan kaldırma uyarısı yazdı. Derleme ve Ruff’ın E9, F63, F7, F82 kontrolleri geçti. Daha geniş Ruff taraması temiz değil. İçe aktarma düzeni, kullanılmayan değişkenler ve geniş istisna yakalama gibi bulgular kaldı.

<details>
<summary>Her adımda değişen dosyalar</summary>

Uygulama dosyalarının başındaki `src/kus_bakisi/` kısaltıldı.

| Commit | Dosyalar |
| --- | --- |
| 8d7492e | `executors/chrome.py`, `pipeline.py`, `router.py`, `vision.py`, `tests/test_chrome_executor.py`, `tests/test_pipeline.py` |
| 5b04711 | `commands.py`, `executors/__init__.py`, `executors/native.py`, `pipeline.py`, `safety.py`, `tests/test_native.py`, `tests/test_pipeline.py` |
| c2f46df | `pyproject.toml`, `commands.py`, `executors/__init__.py`, `executors/native.py`, `pipeline.py`, `safety.py`, `tests/test_commands.py`, `tests/test_native.py`, `tests/test_pipeline.py`, `tests/test_safety.py` |
| d512c40 | `__main__.py`, `commands.py`, `executors/__init__.py`, `executors/desktop.py`, `executors/native.py`, `pipeline.py`, `safety.py`, `vision.py`, `tests/test_commands.py`, `tests/test_native.py`, `tests/test_vision.py` |
| c905a80 | `executors/chrome.py`, `router.py`, `tests/test_chrome_executor.py`, `tests/test_router.py` |
| 1d95a86 | `commands.py`, `executors/__init__.py`, `executors/native.py`, `executors/windows.py`, `pipeline.py`, `planner.py`, `router.py`, `safety.py`, `shortcuts.py`, `tests/test_router.py`, `tests/test_shortcuts.py` |
| 5184bb6 | `commands.py`, `executors/chrome.py`, `pipeline.py`, `planner.py`, `providers.py`, `router.py`, `vision.py`, `tests/test_chrome_executor.py`, `tests/test_pipeline.py`, `tests/test_planner.py`, `tests/test_vision.py` |
| 9f89f70 | `benchmark.py`, `tests/test_benchmark.py` |
| 53e464b | `pipeline.py`, `tests/test_pipeline.py` |
| 17b5877 | `docs/KUZGUN.md`, `__main__.py`, `api.py`, `executors/chrome.py`, `pipeline.py`, `tests/test_api.py`, `tests/test_chrome_executor.py` |
| 5761ffb | `confirm.py`, `executors/__init__.py`, `executors/chrome.py`, `executors/native.py`, `pipeline.py`, `safety.py`, `tests/test_chrome_executor.py`, `tests/test_confirm.py`, `tests/test_native.py`, `tests/test_safety.py` |
| 136da0d | `executors/desktop.py`, `executors/native.py` |
| 6469e73 | `executors/chrome.py`, `pipeline.py`, `router.py`, `tests/test_chrome_executor.py`, `tests/test_pipeline.py`, `tests/test_router.py`, `tests/test_spotify.py` |
| 9eb10a7 | `tools/check_chromium.py` |
| 81a632e | `__main__.py`, `pipeline.py`, `tests/test_audio.py`, `tests/test_native.py`, `tests/test_pipeline.py` |
| 30822c0 | `README.md`, `docs/notes/DEVIR.md` |
| e7b2a8d | `executors/windows.py`, `safety.py`, `tests/test_pipeline.py`, `tests/test_safety.py`, `tests/test_windows_executor.py` |
| 491ada1 | `pipeline.py`, `router.py`, `tests/test_pipeline.py` |
| bf17ffb | `executors/native.py`, `tests/test_native.py` |
| 7023568 | `router.py`, `safety.py`, `textnorm.py`, `tests/test_pipeline.py` |
| efc6b2b | `executors/chrome.py`, `tests/test_chrome_executor.py`, `tools/check_chromium.py` |

</details>

İlk teslimin Linux kontrolü (rapor dahil) — `478 passed, 1 warning in 1.47s`. Yerel Chromium denemesi de tekrar geçti.

## Bağımsız denetim

Denetim başlangıcı `dd7859f` için `478 passed, 1 warning in 1.57s` alındı. Denetçi bulguları önce başarısız testlerle yeniden üretildi. Beş düzeltme 46 yeni test durumu ekledi. Linux Chromium’da yerel forma ilk karakterde parola kutusuna odaklanan olay eklendi. Düzeltmeden önce kontrol başarısız oldu. Düzeltmeden sonra Türkçe metin girişi ve odağın değiştiği anda kalan karakterlerin kesilmesi kontrolü geçti. Denetimler arasındaki çok kısa zaman aralığında işletim sisteminde başka bir değişiklik olmayacağı garanti edilemez. Windows ve gerçek modelle test edilmedi.

## Kararlar ve kalan sınırlar

- Salt okuma yetkisi, kullanıcının ilk cümlesine veya API’deki `read_only=True` seçeneğine göre belirlenir. Sayfa içeriği yetkiyi genişletemez. Serbest Türkçe niyet çözümlemesi sınırlıdır. Hassas akışlarda API seçeneğini açıkça kullanın.
- Pano içeriği yerelde denetlenir. Parola yöneticisi tanıma görülebilen uygulama adlarına, odağa ve pencere bilgisine bağlıdır. Sıradan metinden ayırt edilemeyen bir parola, tanınmayan yönetici veya yanlış etiketlenmiş alan için mutlak güvence verilemez.
- `KUS_VISION` varsayılan olarak kapalıdır. Görsel mod tüm ekranları kapsayabilir. Görsel gönderiminde yalnızca açıkça `trains_on_data=False` işaretli sağlayıcılar seçilir. Bu yapılandırma sağlayıcı sözleşmelerinin bağımsız doğrulaması değildir. Mevcut model adları ve hizmet kotaları yeniden doğrulanmadı. Yeni model adı veya hizmet uç noktası eklenmedi.
- İptal gönderilmiş dış işlemi geri alamaz. UIA eşleşmesi, YouTube sayfa yapısı, DPI ve gerçek gecikme için Windows doğrulaması gerekir. Uygulama kısayollarının kapsamı [README](../../README.md) ile sınırlıdır.

## Başvurulan teknik kaynaklar

[Windows DPI bağlamı](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setthreaddpiawarenesscontext) · [UI Automation öğeleri](https://learn.microsoft.com/en-us/windows/win32/api/uiautomationclient/nn-uiautomationclient-iuiautomationelement) · [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) · [Pano sıra numarası](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getclipboardsequencenumber) · [Pillow ImageGrab](https://pillow.readthedocs.io/en/stable/reference/ImageGrab.html) · [Playwright Locator](https://playwright.dev/python/docs/api/class-locator) · [Playwright Page](https://playwright.dev/python/docs/api/class-page) · [Pyperclip](https://pyperclip.readthedocs.io/en/latest/) · [pywinauto](https://pywinauto.readthedocs.io/en/latest/code/pywinauto.base_wrapper.html). UIA çağrıları için pywinauto 0.6.8 paketinin kaynak koduna da bakıldı.

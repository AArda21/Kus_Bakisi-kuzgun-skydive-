# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> DURUM: DEVAM (kullanıcı: "anlamayı geliştir"). Son verilebilir sürüm b9933eb. Çalışma ağacı VERİLMESİN: Z1, Z2 (REVIEW 3. tur, 1).
> KULLANICI KARARI: arayüz Skydive tarzı yüzen HUD; sohbet paneli değil. Gereksiz onay istemesin.
> SABİT SINIR: ödeme/gönderme/silme/indirme/ayar/hesap onayı, "dur", sır yazmama, ekranı eğiten sağlayıcıya göndermeme gevşetilmez. safety.py değişecekse iş DURUR, kullanıcıya sorulur.
> Her iş: önce kırmızı test, sonra düzeltme. DONE.md'ye ne yapıldı, hangi test, ne denenmedi yaz. A1..C: RESEARCH.md TUR 3.

Biten: N1-N5, N7, N8, H1-H5, K1, K2, N6, L1 (kalan paylar L2'de; REVIEW 2. gece, 5). Sürüm VERİLEBİLİR (deneme, bilinen hatalarla).

Z1. **Düzeltme yalnızca açık düzeltmede.** Kabul: "hayır gelemem yaz", "hayır düğmesine bas", "hayır yazan yere tıkla", "yanlış cevapları göster", "yanlış yazılan kelimeyi düzelt", "yok olan dosyayı bul" AYNEN işlenir (önceki istek varken); tek başına "yanlış"/"yok" düzeltme sayılmaz; "... yaz" ile biten ve düğme/buton/yazan ile süren cümle kesilmez; "hayır ikinci videoyu aç", "yanlış anladın ...", "... demek istedim" çalışır.
Z2. **Öğretme yalnızca açık öğretmede.** Kabul: REVIEW Z2 cümleleri öğrenilmez, normal çalışır; öğretilen söz en çok 4 sözcük, içinde eylem fiili/"sonra" yok, cümle "yaz/ara/bul/not al" ile bitiyorsa öğretme değil; karşılık kırpılmaz. Var olan temel komut ("google aç") ezilecekse önce sorulur.
Z3. **Durdurma ve önbellek.** Kabul: yorumlanan metin dur sözüyse gerçekten `stop()` çağrılır (zamanlayıcı 0), dur anlamı öğretilemez; EKSİK ya da başarısız biten plan önbelleğe girmez; "krom" yalnızca "aç/kapat/geç" hedefiyse düzelir, dikte ve pano metni değişmez; model yoksa "bir de X ara" eski kural yoluna döner.
L2. **Sonraki tur (DUR'u engellemez).** Yalnız eğiten sağlayıcı varken ve kontrol TAMAM/EKSİK dışında cevap verince de "kontrol edemedim" densin. Kontrol yapılamadıysa ya da EKSİK'ten sonra alakasız iş yapıldıysa mesaj "Yaptım" yerine "Şunları yaptım, sonucu doğrulayamadım"; "X/Çıkış" ve ctrl+shift+w yasağa eklensin. Aç-ve-oku'da listeden sonraki tıklama en çok 2 ve "kabul/onay/abone/takip/yayınla/kapat/çıkış" adlarında onaylı; erken "evet"te HUD "tekrar söyle"; MAX_CALLS gerçek HTTP isteğini saysın.
Sonra: H (earcon), STT komut sözcüğü düzeltmesi (B8), UIA Invoke.
KULLANICIYA SORULACAK: (1) Onay sorusuna sesle cevapta F9 zorunlu olsun mu? Bugün odadaki başka biri "tamam" derse onaylanıyor. (2) "Ödev/Silgi/Silivri" adları riskli sayılıyor (safety.py); daraltılsın mı?

### Ek-1: modele gitmesi ya da tam yapılması gerekenler (N1'de testlendi; salt okuma satırı N3'te)
Kuralda kalan: ekrana bak sağ üstteki giriş düğmesine tıkla | şu an ekranda görünen mavi düğmeye bas sonra aşağı kaydır | arama kutusuna tıklayıp kedi videoları yaz | youtube'a gir arama kutusuna tıkla tarkan yaz ara ilk videoyu aç | hesap makinesini aç 25 ile 48'i çarp sonucu not defterine yaz | şuradaki arama yerine kedi yaz da ara | ya şimdi şu ekrana bi bak hani arama kutusu var ya oraya tıkla da kedi yaz
Salt okumaya kilitlenen (N3): ekranıma bak oradan ayarlar simgesini bul ve tıkla | google'a gir hava durumu yaz ara sonra ilk sonucu oku | google'da kedi ara ilk sonuca tıkla sayfayı aşağı kaydır başlığı oku | ayarları aç bluetooth'u bul ve kapat
Ek (TUR 3): sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla | word'e geç selam yaz | önce haritayı aç sonra evden okula yol tarifi al | ara butonuna tıkla | üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç
### Ek-2: aynen yazılması gerekenler
yaz yarın görüşürüz, kendine iyi bak | yaz bu akşam film izle ve dinlen | yaz ali kapıyı aç, ayşe ışığı kapat dedi | yaz önce soğanı doğra sonra tencereye ekle | yaz kitap oku, spor yap ve erken uyu | yaz toplantı saat üçte. lütfen notları oku | yaz ışığı kapat

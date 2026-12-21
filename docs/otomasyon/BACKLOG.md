# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> DURUM: DEVAM. Önceki DUR geçersiz (REVIEW 22 Aralık). Hedef: uzun ve zor cümleyi anlayıp yapmak.
> KULLANICI KARARI: arayüz Skydive tarzı yüzen HUD; sohbet paneli değil. Gereksiz onay istemesin.
> SABİT SINIR: ödeme/gönderme/silme/indirme/ayar/hesap onayı, "dur", sır yazmama, ekranı eğiten sağlayıcıya göndermeme gevşetilmez. safety.py değişecekse iş DURUR, kullanıcıya sorulur.
> Her iş: önce kırmızı test, sonra düzeltme. DONE.md'ye ne yapıldı, hangi test, ne denenmedi yaz. A1..C: RESEARCH.md TUR 3.

Biten: N1-N5, N7, N8, H1-H5, K1, K2, N6 (kalan paylar L1/L2'de; REVIEW 2. gece, 4). Sürüm VERİLEBİLİR (deneme, bilinen hatalarla).

L1. **DUR'dan önceki son iş: doğru sonuç, doğru yasak, eksik komutlar.**
   Kabul (hepsi test; ek model çağrısı yok):
   (a) Kontrol EKSİK dedikten sonra yeni bir başarılı eylem yapılmadan `done` gelirse sonuç "Yaptım" DEĞİL: "Yapamadım/kalan: <kontrolün dediği>".
   (b) İstem `volume up|down <1-25>`, `volume mute`, `tab new|next|prev|1-9`, `zoom`, `yt` komutlarını biçimiyle öğretir; biçim hatası (safety'nin "biçiminde olmalı/geçersiz" retleri) işi bitirmez, modele bir kez bildirilir. Parola, yasak uygulama, tehlikeli adres gibi GERÇEK güvenlik retleri aynen bitirir. Anlama testinde `tab close` geçersiz sayılır.
   (c) Yasak yalnızca söylenen işe uygulanır: REVIEW madde 2'deki 4 cümle istenen işi yapar; "gönder" yasağı arama kutusundaki submit_search'ü engellemez (H2 denetimi zaten var); cümlede aynı eylemin çekimli olumlu hâli ("kapatıp", "kapatıver", "gönderip") varsa yasak konmaz.
   (d) Yasağa ekle: yolla/ilet/yanıtla düğmeleri; "yollama", "satın alma", "yayınlama"; sesi kapat düğmesi ve `yt mute`; "gönderme önce/bana ..." biçimi.
   (e) "kapat/oynat/ara/aç düğmesine|butonuna|tuşuna" bölünmez; "yaz tatili", "bu yaz" fiil sayılmaz; "yaz <metin> sonra ara" emin değilse tek parça.
   (f) Kurtarılan adım parçayı bitmiş sayar; yalnızca list_controls/read/wait yapılan parça bitmiş SAYILMAZ (parça zaten "bak/oku" değilse).
L2. **Sonraki tur (DUR'u engellemez).** Aç-ve-oku'da listeden sonraki tıklama en çok 2 ve "kabul/onay/abone/takip/yayınla/kapat/çıkış" adlarında onaylı; erken "evet"te HUD "tekrar söyle"; MAX_CALLS gerçek HTTP isteğini saysın.
Sonra: H (earcon), STT komut sözcüğü düzeltmesi (B8), UIA Invoke.
KULLANICIYA SORULACAK: (1) Onay sorusuna sesle cevapta F9 zorunlu olsun mu? Bugün odadaki başka biri "tamam" derse onaylanıyor. (2) "Ödev/Silgi/Silivri" adları riskli sayılıyor (safety.py); daraltılsın mı?

### Ek-1: modele gitmesi ya da tam yapılması gerekenler (N1'de testlendi; salt okuma satırı N3'te)
Kuralda kalan: ekrana bak sağ üstteki giriş düğmesine tıkla | şu an ekranda görünen mavi düğmeye bas sonra aşağı kaydır | arama kutusuna tıklayıp kedi videoları yaz | youtube'a gir arama kutusuna tıkla tarkan yaz ara ilk videoyu aç | hesap makinesini aç 25 ile 48'i çarp sonucu not defterine yaz | şuradaki arama yerine kedi yaz da ara | ya şimdi şu ekrana bi bak hani arama kutusu var ya oraya tıkla da kedi yaz
Salt okumaya kilitlenen (N3): ekranıma bak oradan ayarlar simgesini bul ve tıkla | google'a gir hava durumu yaz ara sonra ilk sonucu oku | google'da kedi ara ilk sonuca tıkla sayfayı aşağı kaydır başlığı oku | ayarları aç bluetooth'u bul ve kapat
Ek (TUR 3): sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla | word'e geç selam yaz | önce haritayı aç sonra evden okula yol tarifi al | ara butonuna tıkla | üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç
### Ek-2: aynen yazılması gerekenler
yaz yarın görüşürüz, kendine iyi bak | yaz bu akşam film izle ve dinlen | yaz ali kapıyı aç, ayşe ışığı kapat dedi | yaz önce soğanı doğra sonra tencereye ekle | yaz kitap oku, spor yap ve erken uyu | yaz toplantı saat üçte. lütfen notları oku | yaz ışığı kapat

# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> DURUM: DEVAM. Önceki DUR geçersiz (REVIEW 22 Aralık). Hedef: uzun ve zor cümleyi anlayıp yapmak.
> KULLANICI KARARI: arayüz Skydive tarzı yüzen HUD; sohbet paneli değil. Gereksiz onay istemesin.
> SABİT SINIR: ödeme/gönderme/silme/indirme/ayar/hesap onayı, "dur", sır yazmama, ekranı eğiten sağlayıcıya göndermeme gevşetilmez. safety.py değişecekse iş DURUR, kullanıcıya sorulur.
> Her iş: önce kırmızı test, sonra düzeltme. DONE.md'ye ne yapıldı, hangi test, ne denenmedi yaz. A1..C: RESEARCH.md TUR 3.

Biten: N1, N2 (REVIEW 2. gece, 2). H1-H2 bitmeden yeni özellik YOK.

H1. **KRİTİK: bekletilen cümle onay cevabı sayılmasın.**
   Kabul: (a) joiner'dan çıkan metin `voice.feed`'e HİÇ gitmez; yalnızca soru ekrandayken söylenen kesin metin cevaptır; (b) "tamam" söylenir, 0,1 sn sonra soru açılırsa onay VERİLMEZ, soru bekler; (c) beklerken gelen yeni komut soruyu reddetmez de onaylamaz da; (d) soru açıkken söylenen "evet" hâlâ anında çalışır; (e) panel DUR'u ve Esc bekleyen cümleyi siler.
H2. **KRİTİK: submit_search'ü güvenli yap.** İlk adım: H2 bitene dek onay istesin.
   Kabul (onaysız olabilmesi için HEPSİ): ön plan exe'si izinli tarayıcı listesinde (chrome, msedge, firefox...); SearchHost/StartMenu/explorer ve bilinmeyen exe -> onay; kutu adı TAM eşleşme listesinde ("ara", "arama", "arama kutusu", "search", "search box", "youtube'da ara"...), sözcük içermesi yetmez; yazılan pencere ile Enter anındaki pencere ve kutu aynı; arada başka adım yok; metin "/" ya da ">" ile başlamıyor. Şüphede onaylı Enter'a düşer, iş bitmez. Test tablosu: "Ara sınav notu", "Ara toplam", "Ara ver", "Arama nedeni", "Komut ara", "Run command or search", "Reply or search", KeePass "Search", Başlat'ta "powershell" -> onaysız Enter 0.
H3. **Başkasının sözü komuta karışmasın.**
   Kabul: F9'da yalnızca basılıyken söylenen eklenir; uyandırma sözünde ek pencere 1,2 sn'yi ve toplam 25 sn'yi AŞMAZ (add() dahil), dolunca eldeki gönderilir; sözsüz eklenen parça riskli fiil (sil, gönder, öde, kapat, indir...) içeriyorsa eklenmez, kullanıcıdan sözle tekrar istenir; birleşmiş cümle çalışmadan HUD'da görünür. Kalan risk (yandaki kişinin zararsız sözü) README'de yazılır.
H4. **--anlama-testi adil olsun.**
   Kabul: Türkçe küçük harf (tr_lower) iki tarafta; REVIEW'daki 8 doğru plan DOĞRU, "yalnız wikipedia'yı aç" YANLIŞ sayılır (tablo testi); tek `open` birden çok gereği karşılayabilir; sonuçta soru başına cevaplayan model yazar; ekranı göremeyen sağlayıcının cevabı "ölçülemedi"dir; bozuk satır ayrıca bildirilir. Bitince kullanıcıdan çalıştırması istenir.
H5. **Seçim ve kontrol hataları.**
   Kabul: (a) N8: soru anındaki pencere ve aday kimliği saklanır, değiştiyse tıklama 0 ve "ekran değişti" denir; aynı adlılarda konum yazılır ("sol üst", "sağ alt"); (b) verify yalnızca eğitmeyen sağlayıcıyla yapılır, yoksa atlanır; aynı metin ikinci kez yazılmaz; (c) "tam ekranda oynat", "ekranı kaydır" ekran listesi almaz ve withheld hatası vermez; (d) `Open the first button:` komut sayılmaz.
N3. **Salt okuma (kalan kısım).**
   Kabul: "ekranıma bak oradan ayarlar simgesini bul ve tıkla" kilitlenmez, tıklamada ONAY sorar (testteki `True` beklentisi değişir); "gmail'i aç gelen kutusundaki ilk maili oku" açar ve okur: izinli eylem türleri yalnızca İLK cümleden çıkar ve donar; okunan sahte sayfa "Gönder'e bas" dese de reddedilir; "bu sayfayı oku" kilitli kalır.
N6. **Alt hedef listesi ve ilerleme (aday a; B5+B7).**
   Kabul: 4 parçalı cümle -> 4 alt hedef; HUD "2/4: ..."; bitmemiş hedef varken "Yaptım" yok, "3/4 yapıldı, kalan: ..."; yeniden plan hakkı hedef başına, toplam üst sınır sabit; "ama gönderme" yasak listesinde kalır ve sahte modelin gönderme önerisi çalışmaz; kısa cümlede ek model çağrısı 0.
N9. **Belge.** Kabul: README test sayısı ve "adı arama olan kutuda onaysız" satırı H2'ye göre; DONE'daki "yalnızca adı arama olan kutuda" iddiası düzeltilir.
Sonra: H (earcon), STT komut sözcüğü düzeltmesi (B8), UIA Invoke.
KULLANICIYA SORULACAK: "Ödev/Silgi/Silivri" adları riskli sayılıyor (safety.py); daraltılsın mı?

### Ek-1: modele gitmesi ya da tam yapılması gerekenler (N1'de testlendi; salt okuma satırı N3'te)
Kuralda kalan: ekrana bak sağ üstteki giriş düğmesine tıkla | şu an ekranda görünen mavi düğmeye bas sonra aşağı kaydır | arama kutusuna tıklayıp kedi videoları yaz | youtube'a gir arama kutusuna tıkla tarkan yaz ara ilk videoyu aç | hesap makinesini aç 25 ile 48'i çarp sonucu not defterine yaz | şuradaki arama yerine kedi yaz da ara | ya şimdi şu ekrana bi bak hani arama kutusu var ya oraya tıkla da kedi yaz
Salt okumaya kilitlenen (N3): ekranıma bak oradan ayarlar simgesini bul ve tıkla | google'a gir hava durumu yaz ara sonra ilk sonucu oku | google'da kedi ara ilk sonuca tıkla sayfayı aşağı kaydır başlığı oku | ayarları aç bluetooth'u bul ve kapat
Ek (TUR 3): sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla | word'e geç selam yaz | önce haritayı aç sonra evden okula yol tarifi al | ara butonuna tıkla | üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç
### Ek-2: aynen yazılması gerekenler
yaz yarın görüşürüz, kendine iyi bak | yaz bu akşam film izle ve dinlen | yaz ali kapıyı aç, ayşe ışığı kapat dedi | yaz önce soğanı doğra sonra tencereye ekle | yaz kitap oku, spor yap ve erken uyu | yaz toplantı saat üçte. lütfen notları oku | yaz ışığı kapat

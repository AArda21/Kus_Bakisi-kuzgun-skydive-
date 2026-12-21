# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> DURUM: DEVAM. Önceki DUR geçersiz (REVIEW 22 Aralık). Hedef: uzun ve zor cümleyi anlayıp yapmak.
> KULLANICI KARARI: arayüz Skydive tarzı yüzen HUD; sohbet paneli değil. Gereksiz onay istemesin.
> SABİT SINIR: ödeme/gönderme/silme/indirme/ayar/hesap onayı, "dur", sır yazmama, ekranı eğiten sağlayıcıya göndermeme gevşetilmez. safety.py değişecekse iş DURUR, kullanıcıya sorulur.
> Her iş: önce kırmızı test, sonra düzeltme. DONE.md'ye ne yapıldı, hangi test, ne denenmedi yaz. A1..C: RESEARCH.md TUR 3.

N1. **Kural yolu cümlenin tamamını açıklamıyorsa bıraksın (misread düzeltmesi; TUR 3 B1).**
   Kabul: (a) "ekranımı izle oradan arama kutusuna tıkla kedi videoları yaz" hem "ve"li, hem virgüllü, hem ikisi de yokken modele gider ve cümle ekrana YAZILMAZ; (b) Ek-1'deki "kuralda kalan" ve "ek" cümleler kural yolunda yarım çalışmaz; (c) "ilk videoyu geç ikinci videoyu aç" asla `click_nth 1` üretmez; (d) "yaz ..." ile BAŞLAYAN Ek-2 dikteleri yerelde aynen yazılır, modele gitmez, ANAHTAR YOKKEN de çalışır; (e) test_anlama ve FAST listesi aynen geçer. Ek-1/Ek-2 kalıcı parametreli test olur.
N2. **Sessiz kaybı ve yanlış "Yaptım"ı bitir (B4).**
   Kabul: (a) `2) type_native kedi`, `click_name: Ara`, `click_name "Ara"` doğru ayrıştırılır; tanınmayan satırda sonraki adım ÇALIŞMAZ, modele bir kez bildirilir; (b) belirsiz `click_name` adayları gözlem olarak döner, planlayıcı 2. kez çağrılır, arada tıklama 0; tıklama gerçekten gönderildiyse tekrar yok; (c) `look` bitince kalan iş sürer ve verify çağrılır; (d) yalnızca eğiten sağlayıcı varken ekran işi "ok" DEĞİLDİR, "Groq anahtarı gerekli" der, istemde öğe adı geçmez.
N3. **Salt okumayı cümleye değil adıma uygula (B3).**
   Kabul: "ekranıma bak oradan ayarlar simgesini bul ve tıkla" tıklar; "bu sayfayı oku", "ingilizceye çevir" kilitli kalır; izinli eylem türleri yalnızca İLK kullanıcı cümlesinden çıkar ve donar; okunan sahte sayfada "Gönder'e bas" yazsa bile kullanıcı istemediyse reddedilir; riskli adlar yine onay ister.
N4. **`python -m kus_bakisi --anlama-testi` (aday c).**
   Kabul: 30 sabit cümle, sabit UYDURMA ekran; yürütücü hiç oluşturulmaz (test: dispatch 0, ekran görüntüsü 0); puan = zorunlu adımlar sırayla var VE yasak adım yok; çıktı puan, model adı, süre, kaçan cümleler; anahtar değeri yazılmaz; 429/anahtarsızda anlaşılır mesaj, "ölçülemedi" ile "yanlış" ayrı sayılır; kota harcayacağını baştan söyler. Birim testi sahte modelle. Gerçek puanı yalnızca kullanıcı üretir.
N5. **Ekran gözlemini ilk turda ver (aday b) + öğe listesi sırası.**
   Kabul: "ekranıma bak/ekranı izle/ekrandaki" geçen cümlede list_controls ilk model çağrısından ÖNCE bir kez alınır, çağrı sayısı 1 azalır; eğiten sağlayıcıya öğe adı gitmez (işaretli test); Edit/ComboBox/Button 40 sınırında öne geçer, adsız Edit listelenir, parola alanı görünmez; tarama süresi sınırlı. İstem örneği `key enter` yerine `click_name Ara` öğretir: "yaz ve ara" senaryosunda onay sayısı 0. "Gönder" yine onay ister.
N6. **Alt hedef listesi ve ilerleme (aday a; B5+B7).**
   Kabul: 4 parçalı cümle -> 4 alt hedef; HUD "2/4: ..."; bitmemiş hedef varken "Yaptım" yok, "3/4 yapıldı, kalan: ..."; yeniden plan hakkı hedef başına, toplam üst sınır sabit; "ama gönderme" yasak listesinde kalır ve sahte modelin gönderme önerisi çalışmaz; kısa cümlede ek model çağrısı 0.
N7. **Konuşma arasındaki nefes cümleyi bölmesin (B2).**
   Kabul: sahte akışta 3 parça -> `handle_text` BİR kez, tam metin; "dur" ve onay cevabı beklemez; pencere dışındaki sözsüz konuşma atılır. Süre gerçek mikrofonda ölçülmedi diye yazılır.
N8. **Belirsiz düğmede "bir/iki" ile seçim (aday d; eski B2).**
   Kabul: N2(b) sonrası hâlâ belirsizse HUD "Hangisi? 1) .. 2) .."; "bir/iki" ya da yazı ile yalnızca o aday tıklanır; seçim risk denetiminden geçer; süre dolarsa tıklama yok. Invoke/Toggle deseni ayrı iş.
N9. **Belge düzeltmesi.** Kabul: README "sekiz tur" -> 8/12; NVIDIA'yı eğitmeyen sayan arabulucu satırı; test sayısı; vision.py "varsayılan kapalı" açıklaması ve pipeline'daki KUS_VISION=1 mesajı; DONE'daki B (belirsizlik) ve 00:59 iddiası düzeltilir.
Sonra: H (earcon), STT komut sözcüğü düzeltmesi (B8), UIA Invoke.
KULLANICIYA SORULACAK: "Ödev/Silgi/Silivri" adları riskli sayılıyor (safety.py); daraltılsın mı?

### Ek-1: modele gitmesi ya da tam yapılması gerekenler (bugün bozuk)
Kuralda kalan: ekrana bak sağ üstteki giriş düğmesine tıkla | şu an ekranda görünen mavi düğmeye bas sonra aşağı kaydır | arama kutusuna tıklayıp kedi videoları yaz | youtube'a gir arama kutusuna tıkla tarkan yaz ara ilk videoyu aç | hesap makinesini aç 25 ile 48'i çarp sonucu not defterine yaz | şuradaki arama yerine kedi yaz da ara | ya şimdi şu ekrana bi bak hani arama kutusu var ya oraya tıkla da kedi yaz
Salt okumaya kilitlenen (N3): ekranıma bak oradan ayarlar simgesini bul ve tıkla | google'a gir hava durumu yaz ara sonra ilk sonucu oku | google'da kedi ara ilk sonuca tıkla sayfayı aşağı kaydır başlığı oku | ayarları aç bluetooth'u bul ve kapat
Ek (TUR 3): sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla | word'e geç selam yaz | önce haritayı aç sonra evden okula yol tarifi al | ara butonuna tıkla | üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç
### Ek-2: aynen yazılması gerekenler
yaz yarın görüşürüz, kendine iyi bak | yaz bu akşam film izle ve dinlen | yaz ali kapıyı aç, ayşe ışığı kapat dedi | yaz önce soğanı doğra sonra tencereye ekle | yaz kitap oku, spor yap ve erken uyu | yaz toplantı saat üçte. lütfen notları oku | yaz ışığı kapat

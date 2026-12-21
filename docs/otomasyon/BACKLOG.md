# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> DURUM: DEVAM. Önceki DUR geçersiz (REVIEW 22 Aralık). Hedef: uzun ve zor cümleyi anlayıp yapmak.
> KULLANICI KARARI: arayüz Skydive tarzı yüzen HUD; sohbet paneli değil. Gereksiz onay istemesin.
> SABİT SINIR: ödeme/gönderme/silme/indirme/ayar/hesap onayı, "dur", sır yazmama, ekranı eğiten sağlayıcıya göndermeme gevşetilmez. safety.py değişecekse iş DURUR, kullanıcıya sorulur.
> Her iş: önce kırmızı test, sonra düzeltme. DONE.md'ye ne yapıldı, hangi test, ne denenmedi yaz. A1..C: RESEARCH.md TUR 3.

Biten: N1, N2, N3 (K1 hariç), N4, N5, N7, N8, H1-H5 (kalan küçük paylar K2'de; REVIEW 2. gece, 3).

K1. **ENGEL: aç-ve-oku kilidi sayfa okununca gerçekten kapansın.** Bitmeden sürüm verilmez.
   Kabul: (a) `read`, `selection` ya da `look`tan sonra yalnızca read, scroll, list_controls, look, answer, done çalışır; "Kabul et", "Onayla", "Takip et", "Yayınla", "Hesabı kapat", `click`, `click_nth`, `open` engellenir; (b) `_look` ekranı görür görmez okundu sayılır, görsel modelin `open`/tıklama önerisi salt okumada çalışmaz; (c) "birinci/ikinci" seçimi, sorunun sorulduğu andaki kilidi ve okundu bilgisini AYNEN taşır; seçimden sonra type_native/open engellenir; (d) "gmail'i aç gelen kutusundaki ilk maili oku" hâlâ çalışır: open -> list_controls -> click -> read -> answer. Dördü de test.
K2. **Küçük paylar.**
   Kabul: (a) onay cevabı için söz, soru açıldıktan en az 0,5 sn sonra başlamalı; kısmi metin hiç gelmediyse cevap SAYILMAZ, HUD "tekrar söyle" der; düğmeyle onay etkilenmez; (b) onay sorusunda F9 ya da uyandırma sözü istemek AYRI karar (aşağıda soruldu), şimdi yapılmaz; (c) type_native ile submit_search arasında pipeline'da herhangi bir adım varsa (Chrome fiilleri ve wait dahil) onay istenir; (d) README: sözsüz ekleme "12 saniyeye kadar"; yalnız uyandırma sözünden sonra gelen riskli söz de F9 ister; (e) anlama testi: gerekli ilk adımdan sonra list_controls/read ile DURAN plan "YARIM" diye ayrı sayılır, yanlış değil; haber sitesi ve Türkçe harfsiz arama kabul edilir; (f) `choice_state` None ise tıklama yok.
N6. **Alt hedef takibi, EK MODEL ÇAĞRISI OLMADAN.** Varsayım: ücretsiz kota dakikada 10, günde 100 istek olabilir (doğrulanmadı).
   Kabul:
   (a) Bölme yerelde, saf fonksiyon, model yok. Tablo testi en az 15 cümle, bağlaçlı ve bağlaçsız: "ekranımı izle oradan arama kutusuna tıkla kedi videoları yaz" -> 3 parça; "yaz ..." ve tırnaklı metin bölünmez; emin değilse TEK parça (yanlış bölmektense bölme).
   (b) Numaralı parçalar mevcut isteğin içine eklenir; özgün cümle de aynen kalır ve çelişkide geçerli olan odur. Ekran içeriği parçalara karışmaz.
   (c) Çağrı sayısı ölçülür: 5 senaryoda sahte zincirdeki çağrı sayısı N6 öncesiyle EŞİT ya da az; kısa/kural cümlesinde 0. İstek başına toplam model çağrısına (plan + kontrol + görsel) sabit üst sınır 8; dolunca "2/4 yapıldı, kalan: ..." deyip durur, 429 almadan önce.
   (d) İlerleme uydurulmaz: model aynı cevapta adımların önüne "# 2" yazar, ayrıştırıcı bunu komut saymaz. Parça, altında en az bir BAŞARILI adım varsa ve başarısız adım kalmadıysa biter. İşaret gelmezse HUD sayı göstermez, yalnızca adım adını yazar.
   (e) Var olan tek iş sonu kontrolü parça numarasıyla cevap verir ("EKSİK 3: ..."); ikinci kontrol çağrısı yok. Bitmemiş parça varken "Yaptım" denmez: "3/4 yapıldı, kalan: ...".
   (f) "ama gönderme / kapatma / kaydetme" yasak listesine girer ve YERELDE uygulanır: sahte model `click_name Gönder` yazsa adım reddedilir, onay bile sorulmaz. Yasak listesi yalnızca kısıtlar, hiçbir onayı kaldırmaz.
   (g) Yeniden planlama hakkı parça başına 1, toplam 3 ve (c) sınırı içinde; başarılı parça yeniden yapılmaz. "Dur" ve K1 kilidi aynen geçerli.
Sonra: H (earcon), STT komut sözcüğü düzeltmesi (B8), UIA Invoke.
KULLANICIYA SORULACAK: (1) Onay sorusuna sesle cevapta F9 zorunlu olsun mu? Bugün odadaki başka biri "tamam" derse onaylanıyor. (2) "Ödev/Silgi/Silivri" adları riskli sayılıyor (safety.py); daraltılsın mı?

### Ek-1: modele gitmesi ya da tam yapılması gerekenler (N1'de testlendi; salt okuma satırı N3'te)
Kuralda kalan: ekrana bak sağ üstteki giriş düğmesine tıkla | şu an ekranda görünen mavi düğmeye bas sonra aşağı kaydır | arama kutusuna tıklayıp kedi videoları yaz | youtube'a gir arama kutusuna tıkla tarkan yaz ara ilk videoyu aç | hesap makinesini aç 25 ile 48'i çarp sonucu not defterine yaz | şuradaki arama yerine kedi yaz da ara | ya şimdi şu ekrana bi bak hani arama kutusu var ya oraya tıkla da kedi yaz
Salt okumaya kilitlenen (N3): ekranıma bak oradan ayarlar simgesini bul ve tıkla | google'a gir hava durumu yaz ara sonra ilk sonucu oku | google'da kedi ara ilk sonuca tıkla sayfayı aşağı kaydır başlığı oku | ayarları aç bluetooth'u bul ve kapat
Ek (TUR 3): sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla | word'e geç selam yaz | önce haritayı aç sonra evden okula yol tarifi al | ara butonuna tıkla | üçüncü sonuçtaki telefon numarasını kopyala whatsappı aç
### Ek-2: aynen yazılması gerekenler
yaz yarın görüşürüz, kendine iyi bak | yaz bu akşam film izle ve dinlen | yaz ali kapıyı aç, ayşe ışığı kapat dedi | yaz önce soğanı doğra sonra tencereye ekle | yaz kitap oku, spor yap ve erken uyu | yaz toplantı saat üçte. lütfen notları oku | yaz ışığı kapat

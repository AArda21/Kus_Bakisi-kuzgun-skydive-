# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
Son güncelleme: 22 Aralık, 2bae1f6, 1049 test yeşil. DUR. Sürüm: VERİLEBİLİR (deneme). Gerçek model, mikrofon, Windows ve .bat denenmedi.

## Uzun cümle anlama (DUR şartı; hepsi testli olmalı)
- [x] Kullanıcının cümlesi bağlaçsız/virgülsüz de modele gider, cümle ekrana yazılmaz — test_uzun_cumle + kontrolcünün 30 yeni cümlesinde 29 (kalan 1: N3)
- [x] Kural yolu yarım iş yapmaz; dikte yerelde ve anahtarsız çalışır — 15/15 yeni dikte
- [x] Tanınmayan satır, belirsiz düğme ve look sonrası iş kaybolmaz; yalnız eğiten sağlayıcıda "Yaptım" denmez
- [x] "bul ve tıkla" çalışır; aç-ve-oku sayfa okunduktan sonra kilitlenir — seçim, look, read, answer yolları denendi
- [x] --anlama-testi işlem yapmaz ve kabul edilebilir adillikte puanlar — puan alt sınırdır, "yarım" ayrımı K2'de
- [x] "Ekranıma bak" deyince öğeler ilk turda verilir; "yaz ve ara" yalnızca tarayıcıdaki gerçek arama kutusunda onaysız — 15 kötü kutu onay istiyor
- [x] Alt hedef takibi: biten ve kalan parça söylenir, ek model çağrısı yok, işaret yoksa sayı uydurulmaz
- [x] Duraklayarak söylenen cümle tek istek olur, onay cevabı sayılmaz — uyandırma sözünde çevre sesi 12 sn'ye kadar eklenebilir; mikrofonda denenmedi
- [x] Belirsiz düğmede "birinci/ikinci" ile seçim; ekran değişirse basmaz — kilidi taşıması K1'de
- [ ] (KULLANICI ÖLÇER; DUR'u engellemez ama hükümde yazılır) Gerçek modelle anlama puanı — ÖLÇÜLMEDİ

## Genel
- [x] Yüzen HUD + canlı logo + altında cevap (hud.py) — test_hud + Xvfb görseli
- [x] Araştırma modu + proje notları + prompt yaz — testli; canlı internetle denenmedi
- [x] Güvenlik kapıları — H1, H2, K1 kapandı, safety.py değişmedi, ekran içeriği eğiten sağlayıcıya gitmiyor; bilinen açık yol yok. Gerçek Windows'ta denenmedi
- [x] Çok adımlı işi yapar ve sonunda kontrol eder — ses/sekme/yakınlaştırma istemde, biçim hatası işi bitirmiyor; gerçek modelle ölçülmedi
- [x] İş sonu özeti: adım çalışmadan "Yaptım" denmez, kontrol 429 alırsa söylenir — kalan sınırlar L2'de
- [x] README dürüst ve güncel — test sayısı ve 12 sn payı doğru; L1 bitince bilinen hatalar yeniden bakılır
- [x] Kısa Türkçe komutlar — test_anlama (~45 durum)
- [ ] (KULLANICI DENER; DUR şartı dışı) HUD Windows'ta — kullanıcı uygulamayı Windows'ta açtı; şeffaflık/sürükleme/DUR için ayrıntılı geri bildirim yok
- [ ] (KULLANICI DENER; DUR şartı dışı) Görsel modelle "şuna tıkla" — onarımdan sonra gerçek anahtarla denenmedi

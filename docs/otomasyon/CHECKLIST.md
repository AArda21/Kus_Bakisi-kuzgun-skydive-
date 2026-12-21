# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
Son güncelleme: 22 Aralık, 0dd94a0, 989 test yeşil. Sürüm: VERİLMESİN (tek engel K1).

## Uzun cümle anlama (DUR şartı; hepsi testli olmalı)
- [x] Kullanıcının cümlesi bağlaçsız/virgülsüz de modele gider, cümle ekrana yazılmaz — test_uzun_cumle + kontrolcünün 30 yeni cümlesinde 29 (kalan 1: N3)
- [x] Kural yolu yarım iş yapmaz; dikte yerelde ve anahtarsız çalışır — 15/15 yeni dikte
- [x] Tanınmayan satır, belirsiz düğme ve look sonrası iş kaybolmaz; yalnız eğiten sağlayıcıda "Yaptım" denmez
- [ ] "bul ve tıkla" çalışır (tamam); aç-ve-oku sayfa okunduktan sonra gerçekten kilitlenir (değil, K1)
- [x] --anlama-testi işlem yapmaz ve kabul edilebilir adillikte puanlar — puan alt sınırdır, "yarım" ayrımı K2'de
- [x] "Ekranıma bak" deyince öğeler ilk turda verilir; "yaz ve ara" yalnızca tarayıcıdaki gerçek arama kutusunda onaysız — 15 kötü kutu onay istiyor
- [ ] Alt hedef takibi: biten ve kalan parça doğru söylenir (N6)
- [x] Duraklayarak söylenen cümle tek istek olur, onay cevabı sayılmaz — uyandırma sözünde çevre sesi 12 sn'ye kadar eklenebilir; mikrofonda denenmedi
- [x] Belirsiz düğmede "birinci/ikinci" ile seçim; ekran değişirse basmaz — kilidi taşıması K1'de
- [ ] (KULLANICI ÖLÇER; DUR'u engellemez ama hükümde yazılır) Gerçek modelle anlama puanı — ÖLÇÜLMEDİ

## Genel
- [x] Yüzen HUD + canlı logo + altında cevap (hud.py) — test_hud + Xvfb görseli
- [x] Araştırma modu + proje notları + prompt yaz — testli; canlı internetle denenmedi
- [ ] Güvenlik kapıları — H1 ve H2 kapandı; aç-ve-oku kilidi 3 yoldan deliniyor (K1). Ekran içeriği eğiten sağlayıcıya gitmiyor
- [ ] Çok adımlı işi yapar ve sonunda kontrol eder — çift yazma düzeldi; alt hedef takibi yok (N6)
- [ ] İş sonu özeti doğru — bilinen yanlış "Yaptım"lar düzeldi; biten/kalan ayrımı N6'da
- [ ] README dürüst ve güncel — tek yanlış: sözsüz ekleme "yaklaşık 1 saniye" değil, 12 sn'ye kadar (K2)
- [x] Kısa Türkçe komutlar — test_anlama (~45 durum)
- [ ] (KULLANICI DENER; DUR şartı dışı) HUD Windows'ta — kullanıcı uygulamayı Windows'ta açtı; şeffaflık/sürükleme/DUR için ayrıntılı geri bildirim yok
- [ ] (KULLANICI DENER; DUR şartı dışı) Görsel modelle "şuna tıkla" — onarımdan sonra gerçek anahtarla denenmedi

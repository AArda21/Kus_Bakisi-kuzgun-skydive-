# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
Son güncelleme: 22 Aralık, 7c23a18, 959 test yeşil. İki onay açığı bulundu (H1, H2).

## Uzun cümle anlama (DUR şartı; hepsi testli olmalı)
- [x] Kullanıcının cümlesi bağlaçsız/virgülsüz de modele gider, cümle ekrana yazılmaz — test_uzun_cumle + kontrolcünün 30 yeni cümlesinde 29 (kalan 1: N3)
- [x] Kural yolu yarım iş yapmaz; dikte yerelde ve anahtarsız çalışır — 15/15 yeni dikte
- [x] Tanınmayan satır, belirsiz düğme ve look sonrası iş kaybolmaz; yalnız eğiten sağlayıcıda "Yaptım" denmez
- [ ] "bul ve tıkla" çalışır, salt okuma isteği kilitli kalır — kısmi: "ayarlar" ve "aç ... oku" hâlâ reddediliyor (N3)
- [ ] --anlama-testi işlem yapmaz (tamam) ve ADİL puanlar (değil: doğru planları yanlış sayıyor, H4)
- [ ] "Ekranıma bak" deyince öğeler ilk turda verilir (tamam); "yaz ve ara" onaysız VE güvenli (değil, H2)
- [ ] Alt hedef takibi: biten ve kalan parça doğru söylenir (N6)
- [ ] Duraklayarak söylenen cümle tek istek olur (tamam); onaya ve başkasının sözüne karışmaz (değil, H1, H3)
- [ ] Belirsiz düğmede "birinci/ikinci" ile seçim (tamam); pencere değişince yanlış yere basmaz (değil, H5)
- [ ] (KULLANICI ÖLÇER; DUR'u engellemez ama hükümde yazılır) Gerçek modelle anlama puanı — ÖLÇÜLMEDİ

## Genel
- [x] Yüzen HUD + canlı logo + altında cevap (hud.py) — test_hud + Xvfb görseli
- [x] Araştırma modu + proje notları + prompt yaz — testli; canlı internetle denenmedi
- [ ] Güvenlik kapıları — GERİ ALINDI: sorulmamış soruya onay (H1), arama dışında onaysız Enter (H2). Tutanlar: safety.py/confirm.py değişmedi, ekran içeriği eğiten sağlayıcıya gitmiyor (9 senaryo)
- [ ] Çok adımlı işi yapar ve sonunda kontrol eder — belirsizlik/look düzeldi; aynı metni iki kez yazabiliyor (H5), alt hedef yok (N6)
- [ ] İş sonu özeti doğru — bilinen yanlış "Yaptım"lar düzeldi; biten/kalan ayrımı N6'da
- [ ] README dürüst ve güncel — tur sayısı düzeldi; test sayısı ve onaysız Enter satırı eski (N9)
- [x] Kısa Türkçe komutlar — test_anlama (~45 durum)
- [ ] (KULLANICI DENER; DUR şartı dışı) HUD Windows'ta — kullanıcı uygulamayı Windows'ta açtı; şeffaflık/sürükleme/DUR için ayrıntılı geri bildirim yok
- [ ] (KULLANICI DENER; DUR şartı dışı) Görsel modelle "şuna tıkla" — onarımdan sonra gerçek anahtarla denenmedi

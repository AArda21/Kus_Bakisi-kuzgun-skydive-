# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
Son güncelleme: 22 Aralık, 12d8a59, 893 test yeşil. Üç eski [x] yeni kanıtla geri alındı.

## Uzun cümle anlama (DUR şartı; hepsi testli olmalı)
- [ ] Kullanıcının cümlesi bağlaçsız/virgülsüz de modele gider, cümle ekrana yazılmaz — bugün "ve" yoksa bozuk (N1)
- [ ] Kural yolu yarım iş yapmaz; dikte yerelde ve anahtarsız çalışır (N1)
- [ ] Tanınmayan satır, belirsiz düğme ve look sonrası iş kaybolmaz; yapılmayan işe "Yaptım" denmez (N2)
- [ ] "bul ve tıkla" çalışır, salt okuma isteği kilitli kalır (N3)
- [ ] --anlama-testi komutu var ve hiçbir gerçek işlem yapmaz (N4)
- [ ] "Ekranıma bak" deyince öğeler ilk turda verilir; "yaz ve ara" gereksiz onay istemez (N5)
- [ ] Alt hedef takibi: biten ve kalan parça doğru söylenir (N6)
- [ ] Duraklayarak söylenen cümle tek istek olur (N7)
- [ ] Belirsiz düğmede "bir/iki" ile seçim (N8)
- [ ] (KULLANICI ÖLÇER; DUR'u engellemez ama hükümde yazılır) Gerçek modelle anlama puanı — ÖLÇÜLMEDİ

## Genel
- [x] Yüzen HUD + canlı logo + altında cevap (hud.py) — test_hud + Xvfb görseli
- [x] Araştırma modu + proje notları + prompt yaz — testli; canlı internetle denenmedi
- [x] Güvenlik kapıları — safety.py/confirm.py değişmedi; ekran içeriği eğiten sağlayıcıya gitmiyor (5 senaryo); 429 beklerken "dur" çalışıyor
- [ ] Çok adımlı işi yapar ve sonunda kontrol eder — GERİ ALINDI: belirsizlikte duruyor, look sonrası plan atılıyor (N2, N6)
- [ ] İş sonu özeti doğru — GERİ ALINDI: yapılmayan işe "Yaptım" diyebiliyor (N2)
- [ ] README dürüst ve güncel — GERİ ALINDI: "sekiz tur", NVIDIA ve test sayısı eski (N9)
- [x] Kısa Türkçe komutlar — test_anlama (~45 durum)
- [ ] (KULLANICI DENER; DUR şartı dışı) HUD Windows'ta — kullanıcı uygulamayı Windows'ta açtı; şeffaflık/sürükleme/DUR için ayrıntılı geri bildirim yok
- [ ] (KULLANICI DENER; DUR şartı dışı) Görsel modelle "şuna tıkla" — onarımdan sonra gerçek anahtarla denenmedi

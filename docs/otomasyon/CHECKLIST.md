# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
- [x] Ekranda süzülen şık HUD + canlı logo + cevaplar altında yazı (hud.py, varsayılan) — kod + test_hud + Xvfb görseli; NOT: görselde üst kırpılma var (BACKLOG A)
- [ ] HUD Windows'ta gerçekten çalışır (şeffaflık, sürükleme, yazma, DUR) — Windows'ta hiç denenmedi
- [x] Çok adımlı isteği planlayıp yapar, sonunda kontrol eder (agent döngüsü) — plan + verify + döngü algılama + 12 tur, birim testli (807 yeşil); gerçek modelle denenmedi
- [x] Araştırma modu + proje notları + prompt yaz — research.py + testler; canlı internetle denenmedi
- [ ] Ekranı görme (görsel model) ile "şuna tıkla" düzeyinde anlama — kanıt yok
- [x] Karışık/dağınık Türkçe cümleyi anlama — tests/test_anlama.py (~45 durum) geçiyor
- [x] Güvenlik kapıları bozulmadan — 807 passed, safety.py/confirm.py değişmedi, sır taraması temiz
- [ ] README: kurulum + kullanım + sınırlar dürüstçe — güncel değil (HUD/--kontrol yok, "sekiz tur")
- [x] İş sonu tek cümle özet (HUD) — summary.py + test_summary, 815 yeşil; sesli okuma bağlı değil

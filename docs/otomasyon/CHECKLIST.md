# Skydive seviyesi kontrol listesi (kontrolcü günceller, [x] = kabul, yalnızca KANITLI)
- [ ] Ekranda süzülen şık panel + canlı logo + cevaplar altında yazı (ui.py) — kod var, bağlı değil, görsel kanıt yok (REVIEW 2026-12-21)
- [ ] Panel Windows'ta gerçekten çalışır (şeffaflık, sürükleme, yazma kutusu, DUR) — Windows'ta denenmedi
- [x] Çok adımlı isteği planlayıp yapar, sonunda kontrol eder (agent döngüsü) — pipeline._plan + verify, testli (744 yeşil); gerçek model/PC ile denenmedi, yalnızca birim testi düzeyinde kabul
- [x] Araştırma modu + proje notları + prompt yaz — research.py + testler; panoya yazma onaylı; canlı internetle denenmedi
- [ ] Ekranı görme (görsel model) ile "şuna tıkla" düzeyinde anlama — bu turda kanıt yok
- [ ] Karışık/dağınık Türkçe cümleyi anlama (ölçülebilir: tests/test_anlama.py) — dosya yok
- [x] Güvenlik kapıları bozulmadan (tüm testler yeşil) — 744 passed, safety.py değişmedi, sır taraması temiz
- [ ] README: kurulum + kullanım + sınırlar dürüstçe

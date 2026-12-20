# REVIEW (kontrolcü yazar; en yeni hüküm en üstte)

## 2026-12-21 — Hüküm: DÜZELT (arka uç KABUL, arayüz KABUL DEĞİL)

İncelenen: son 8 commit (PC v2 6be86b5 dahil), çalışma ağacı, takipsiz `src/kus_bakisi/ui.py`.
Kanıt: `python3 -m pytest -q` → 744 passed (benim çalıştırdığım). tkinter + xvfb mevcut; ui.py yalnızca `wrap_lines` ile import denendi, pencere hiç açılmadı.

KABUL (PC v2 arka uç, commit 6be86b5):
- Güvenlik kapıları zayıflamamış: `safety.py` bu commitlerde değişmedi; `clipboard_set` hâlâ onay istiyor ve `secret_reason` ile reddediyor; prompt akışı panoya yazmayı `_step` (onay kapısı) üzerinden yapıyor; yapıştırmayı kullanıcıya bırakıyor. "Dur" (`_stop`) araştırma akışında kontrol ediliyor.
- Sır commit edilmemiş: tarama temiz, yalnızca `.env.example` izleniyor.
- Doğrulama (`Planner.verify`) kanıt yoksa EKSİK diyor, tek tur sınırlı (`verified`), testi var.
- `docs/PC_YENILIKLER.md` dürüst: "gerçek PC/Chrome/anahtarla denenmedi" yazıyor. Bu yüzden CHECKLIST'te "gerçekten çalışır" maddeleri [x] OLAMAZ.

DÜZELT (somut maddeler):
1. `ui.py` takipsiz (git'te yok), hiç testi yok, `__main__.py` hâlâ eski `StatusStrip` kullanıyor: yani kullanıcı yeni arayüzü göremez. Bağlanmadan "arayüz bitti" sayılmaz.
2. ui.py'de ONAY yolu yok: `confirm` durumu yalnızca yazı gösteriyor; evet/hayır düğmesi ya da yazıyla "evet" yanıtı `VoiceConfirm`'a ulaşmıyor. Yazı kutusundan gelen "evet" onay mı yoksa yeni komut mu olur belirsiz. Onay akışı bağlanmadan ui güvenli değil.
3. ui.py hataları: kapat (✕) `root.destroy()` yapıyor ama çalışan işi durdurmuyor; `<Double-Button-1>` ölü kod (`if False`); `hint` metni kutuya gerçek metin olarak girip `submit`'te filtreleniyor (kırılgan); `cv.place` + `Entry` üstüne sürükleme yalnızca canvas'ta; `-alpha` dışında şeffaflık/tıklanamaz kaplama yok. `typing`/`answers` büyümesi sınırsız değil ama `answers` listesi hiç kırpılmıyor.
4. Logo "kuşa benziyor mu" kanıtsız: hiçbir ekran görüntüsü alınmadı. xvfb + `import` ile PNG alıp bakmak gerekiyor (yapıcı yapmadı).
5. `Planner.verify` sınıfa dosya sonunda monkey-patch ile ekleniyor (`Planner.verify = _verify`); sınıf içine taşınmalı (okunabilirlik, tip denetimi).
6. DONE.md boş: yapıcı bitirdiklerini yazmıyor; tek kaynak commit mesajları kalıyor.
7. "Dağınık cümleyi anlama" iddiası ölçülmüyor: `tests/test_anlama.py` yok, tek örnek `test_research.py` içinde. Ölçülmeden CHECKLIST'te [x] yok.

Kaynak koda dokunmadım. RESEARCH.md boş (araştırmacı henüz yazmamış), BACKLOG'u mevcut plan + Skydive türü sesli kontrol beklentilerinden kendim böldüm; araştırma gelince yeniden sırala.

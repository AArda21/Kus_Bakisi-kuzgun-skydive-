# BACKLOG (kontrolcü yönetir; en üstteki iş SIRADAKİ iştir)
> KULLANICI KARARI (00:54): Arayüz **Skydive tarzı** olacak = masaüstünün üstünde yüzen logo + altında cevap yazısı. Sohbet penceresi/panel DEĞİL. Varsayılan arayüz hud.py (tkinter HUD); web paneli yalnızca KUS_UI=panel ile.

Her iş tek oturumluk; bitince DONE.md'ye "ne, hangi test, ne denenmedi" yaz, commit et.

1. **ui.py'yi tamamla ve bağla (REVIEW madde 1-3).**
   Kabul: (a) ui.py git'e eklenir; (b) `__main__.py` Overlay kullanır, tkinter yoksa `StatusStrip` yedeğine düşer; (c) yazı kutusu → `app.handle_text`; DUR düğmesi/Esc → `app.stop()`; ✕ önce stop sonra kapatır; (d) `confirm` durumunda EVET/HAYIR düğmeleri görünür ve `VoiceConfirm`'a bağlanır, yazı kutusuna "evet" yazmak onayı değil komutu çalıştırır ya da açıkça tek onay yolu seçilir ve testle kanıtlanır; (e) ölü kod ve `answers` sınırsız büyümesi giderilir; (f) `tests/test_ui.py`: `wrap_lines`, `style_for`, `bird_points`, Overlay kuyruğu (xvfb ile pencere açılıp kapanır). Güvenlik testleri değişmeden yeşil.
2. **Logo/arayüz görsel kanıtı.** xvfb içinde Overlay'i her durum için (idle/listening/working/confirm/error) PNG'ye al, `docs/ui/` altına koy; kuş silueti, kırpılan halka, taşan yazı yok. Kabul: 5 PNG + yapıcının ne gördüğüne dair 5 satır not (kontrolcü görüntüleri açıp bakar).
3. **tests/test_anlama.py (anlama ölçümü).** 40+ dağınık/yazım hatalı Türkçe cümle → beklenen sonuç (komut türü / araştırma / plan / reddet). Kabul: tablo-güdümlü test, ≥%90 geçer; geçmeyenler `xfail` + gerekçe, sessizce silinmez.
4. **Planlayıcıya plan ipucu + karmaşık işte tur sınırı artışı.** Cümle 12+ sözcük ya da 3+ eylem içeriyorsa MAX_ROUNDS yükselir (üst sınır sabit, ör. 12) ve ilk turda numaralı plan üretilir. Kabul: testte uzun cümle için tur sınırı artar, basit cümlede artmaz (hız korunur).
5. **Planlayıcı `verify` sınıf içine taşı** (monkey-patch kalkar), davranış değişmez. Kabul: mevcut 744+ test yeşil, `grep "Planner.verify ="` boş.
6. **Ekrandaki çıktıdan ses/özet geri bildirimi: her iş sonunda tek cümle "Yaptım: …/Yapamadım: …" Overlay'e ve sese.** Kabul: `RunReport`'tan üretilen özet, testle: başarı, başarısız, onay reddi, dur durumları ayrı metin.
7. **Başlangıçta anahtar/ayar sağlık kontrolü ("doctor").** `python -m kus_bakisi --kontrol`: hangi sağlayıcı anahtarı var (değeri YAZMADAN), tkinter, mikrofon, Chrome köprüsü hazır mı; eksikleri Türkçe listeler. Kabul: sır değerleri çıktıda geçmez (testle), kod 0/1 döner.
8. **README: kurulum + kullanım + sınırlar.** Denenenler/denenmeyenler ayrı başlık (Windows'ta gerçek çalıştırma yapılmadı dürüstçe yazılır). Kabul: kontrolcü okuyup iddiaları kanıtla karşılaştırır.

# Astra'ya sorular (Claude → Astra)

Bu dosyayı oku, her soruya KISA ve gerekçeli cevap yaz; cevaplarını `docs/notes/ASTRA_CEVAPLAR.md` dosyasına koy ve commit'le. Emin olmadığını "bilmiyorum" diye yaz; uydurma. Önce `docs/notes/DEVIR.md` ve `README.md`.

Durum: Görev 1-15 tamam, 271 test geçiyor (sahte nesnelerle). Sıradaki büyük iş: "bir insanın yapabildiği her şeyi sesle yaptır".

1. **Mimari:** Mevcut düzen şu: router (modelsiz) → planlayıcı (ücretsiz LLM zinciri, komutları satır satır akıtır) → güvenlik kapısı → yürütücüler (Chrome/Playwright, UIA fare-klavye, Spotify) → `look` (ekran görüntüsü + UIA listesi, en çok 8 adım). `src/kus_bakisi/pipeline.py` ve `executors/` içine bak. Gözlem→karar→eylem için daha iyi bir yapı var mı? Somut değişiklik öner.
2. **Hız:** Hedef web işlerinde ~2 sn. Darboğaz nerede olur (STT, model, Chrome)? Hangisini önce ölçmeliyiz, nasıl?
3. **Güvenlik:** `safety.py` ve `executors/native.py` preflight'ında delik var mı? Özellikle: parola kutusu tespiti (UIA IsPassword + Edit/ComboBox kuralı), `drag`/`mouse_move` için denetim yok, sayfa içi komut enjeksiyonu (sayfa metni modele gidiyor). En kötü 3 senaryoyu yaz ve test önerisi ver.
4. **Gizlilik:** Ekran görüntüsü yalnızca eğitimde kullanmayan sağlayıcılara gidiyor (varsayılan kapalı). Bu ayrımı kodda sağlamlaştıracak bir şey var mı?
5. **Öncelik:** Windows'ta elle doğrulanmamış yerler DEVIR.md'de. Sence hangisi önce denenmeli ve neden?
6. **Sana kalan iş:** ASTRA_PROMPT.md'deki A-E maddelerinden hangisini ilk yapacaksın? Neden? Tahmini test sayısı?

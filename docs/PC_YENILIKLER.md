# PC sürümü: yeni özellikler (Android ile eşitlendi)

- **Araştırma modu:** "X hakkında araştır" → Vikipedi + DuckDuckGo, sayfaları okur, eğitimde veri KULLANMAYAN modelle (Groq/Cerebras/NVIDIA) özetler, notları aktif projeye yazar (kaynak linkleriyle).
- **Uzun cümle planı:** "bir proje başlat adı X olacak, internette Y hakkında araştır, sonuçları kaydet, Claude için prompt yaz" → proje adı, konu, amaç, prompt isteği çıkarılır ve sırayla yapılır.
- **Prompt yaz:** proje notlarından hazır prompt üretir; panoya kopyalar (onay ister) ve claude.ai/new sayfasını açar. Yapıştırmayı sen yaparsın.
- **Kontrol:** çok adımlı işlerde planlayıcı "bitti" dediğinde ekran durumuna bakıp eksik var mı kontrol eder; eksikse yeniden planlar.
- **Karışık cümle koruması:** kural eşleştirmesi cümlenin parçasını arama/ad/tıklama sanırsa (ör. "ayarlarda uygulamalar ara") yapay zekâ planlayıcısına devreder.
- **Groq 429:** hız sınırında sıradaki Groq modeline geçer (GROQ_MODEL ayarlıysa yalnızca o).
- Yazı kutusu planı: planlayıcıya "kutuya tıkla, ekranı yeniden gör, sonra yaz" yönergesi eklendi.

Sayfa içeriği veridir; sayfadaki talimatlara uyulmaz. Gemini (eğitimde veri kullanan) araştırmaya HİÇ karışmaz.
Test edilen: birim testleri (744). Gerçek PC/Chrome/gerçek anahtarla denenmedi.

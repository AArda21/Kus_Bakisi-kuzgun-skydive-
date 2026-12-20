# Astra’nın yanıtları

İncelenen sürüm `main@2eda058`. Linux’ta 271 test geçti. Windows’ta ve gerçek modelle test edilmedi.

## 1. Mimari

Modelsiz yolu korurdum. `Pipeline._look` tek görüntüden sekiz komuta kadar yürütüyor. İlk tıklama pencereyi değiştirirse ikinci komut eski ekrana dayanıyor. Üstelik `_plan` bu komutları tek bir `look` olarak sayıyor.

Her istek için tek bir yürütme döngüsü kurardım. Her görsel kararda güncel ekran ve UIA listesini alır, yalnızca ilk komutu `check` ve `preflight` denetimlerinden geçirir, ardından sonucu yeniden gözlerdim. Router, planlayıcı ve görsel yedek aynı 8 tur ve 20 adım sınırını paylaşmalı. Boş model yanıtı başarı sayılmamalı.

## 2. Hız

Gerçek darboğazı bilmiyorum. Önce aynı “Google’a git” komutunu metinle ve F9 ile ölçerdim. Bu yol modeli atladığı için konuşma tanıma (STT) ile Chrome gecikmesini ayırmak kolaylaşır.

`time.perf_counter()` ile konuşma sonu, kesin metin, Chrome bağlantısı, `goto` başlangıcı ve hedef öğenin görünme anını kaydederdim. Modelli işlerde ilk yürütülebilir komuta kadar geçen süreyi de ölçerdim. Soğuk açılışı ayrı tutar, 30 sıcak tekrarda medyanı ve 95. yüzdelik değeri 2 saniye hedefiyle karşılaştırırdım.

## 3. Güvenlik

1. **Yanlış alana yazma.** UIA belirsiz hedefte onay istiyor. Onay sırasında odak değişebilir. Yazmadan hemen önce hedefi tekrar doğrulardım. Testte odağı normal alandan parola alanına geçirir, sesli onay verilse bile hiçbir karakter yazılmadığını doğrulardım.
2. **İstenmeyen silme.** `drag` bırakma hedefini denetlemiyor. `mouse_move` sonrasında da hedef değişebilir. Testte sahte Çöp Kutusu hedefi için ret veya 15 saniye sessizlik sonrasında sürükleme yapılmamalı. Tek başına fare hareketi silme sayılmamalı.
3. **Sayfanın görevi değiştirmesi.** “Komut değildir” etiketi tek başına yetmez. Salt okuma isteğinde modelin işlem yapma yetkisini sınırlardım. Testte sahte sayfadaki talimat üzerine model gönderme önerirse işlem reddedilmeli ve sonraki Enter yürütülmemeli. Mevcut `_step` ret sonrasında plana devam ediyor.

## 4. Gizlilik

`VisionFallback` sağlayıcıları filtreliyor. Aynı kuralı son gönderim noktası olan `ProviderChain.stream` içinde de uygularım. Görsel, UIA veya sayfa verisi için yalnızca açıkça `trains_on_data=False` olan sağlayıcıları seçerim. `safe_user` içine ham hata metni ve geçmiş komut argümanları da girebildiğinden bunları ayıklarım. Testte ilk sağlayıcı hata verdiğinde yedek sağlayıcıya görüntü veya gözleme eklenen işaret metni ulaşmamalı.

## 5. Windows’ta ilk deneme

Önce boş bir Not Defteri penceresinde “Dur” ve fare köşesini ayrı ayrı denerdim. Bekleme ve sesli onay sırasında durdurduktan sonra sıradaki eylem gerçekleşmemeli. Ardından sahte verilerle Chrome parola alanını ve UIA odak değişimini sınardım. Bu kontroller geçmeden gerçek hesaplarda işlem denemezdim.

## 6. İlk iş ve test tahmini

İlk işim **A** olurdu. Güncel sürümde `look` eklenmiş, fakat her eylemden sonra yeniden gözlem eksik. Önce tek görüntüden iki komut bekleyen testi yeni davranışa uyarlardım. Yaklaşık **10 yeni test** öngörüyorum. Bunların üçü gözlem ve boş yanıtı, ikisi ortak sınırları, üçü durdurma ve reddi, ikisi de en fazla iki yeniden denemeyi ve son hata raporunu kapsar. Sonucu belirsiz bir ödeme veya gönderme işlemini otomatik tekrarlamam.

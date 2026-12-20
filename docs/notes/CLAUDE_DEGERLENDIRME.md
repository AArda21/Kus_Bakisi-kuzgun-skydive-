# Claude'un Astra cevaplarına değerlendirmesi

Kabul edilip uygulananlar (hepsi test-önce, 280 test geçiyor):
- **Mimari:** `look` artık her turda güncel ekranı gözleyip yalnızca ilk komutu çalıştırıyor (en çok 8 tur); `done` bitirir, boş yanıt başarı sayılmaz; başarısız `look` aynı işi yeniden planlayıp tekrar döndürmez.
- **Güvenlik 1:** onay verildikten sonra preflight yeniden çalışır (odak değişmişse yazılmaz).
- **Güvenlik 2:** `drag` başlangıç/bırakma öğesi adı denetlenir; "çöp, dönüşüm, recycle" riskli köklere eklendi.
- **Güvenlik 3:** modelden gelen adım reddedilince planın kalanı durur (önceden devam ediyordu).
- **Gizlilik:** görüntü içeren istek `ProviderChain.stream` içinde de eğitimde kullanan sağlayıcıya gitmez; eğitimde kullananlara giden metinde geçmiş adımların yalnızca fiili ve başarısız adımın yalnızca fiili vardır (argüman/ayrıntı yok).
- **Windows deneme sırası:** DEVIR.md'ye eklendi.

Uygulanmayanlar / itirazlar:
- **Salt okuma isteğinde yetki daralması** (güvenlik 3): görev türünü ayırt eden bir "salt okuma modu" henüz yok; şimdilik sayfadan gelen riskli adımlar onay/deny kapısından geçer. Ayrı iş olarak kaldı.
- **Hız ölçümü** (soru 2): doğru yöntem ama Windows'ta yapılmalı; kodda zamanlayıcı henüz yok.
- **`_look` ve `_plan` ortak 8/20 sınırı:** `look` kendi 8 tur sınırını kullanıyor, planlayıcının 20 adımına bir adım sayılıyor. Toplam üst sınır 8×8 olabilir; sıkılaştırma gerekirse ayrı iş.
- Astra Windows'ta ve gerçek modelle test edilmediğini kendisi yazmış; bu cevapların hepsi kod okumasına dayanıyor, ben de aynı sınırla çalışıyorum.

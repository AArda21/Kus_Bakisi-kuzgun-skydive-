# Astra/Codex için görev promptu
Önce docs/notes/DEVIR.md ve README.md'yi oku. `pip install -e .[dev]` sonra `python -m pytest -q` (266 test geçmeli).

HEDEF: Ekrana bakıp karar veren "gözlem → karar → eylem" döngüsü: ekran görüntüsü + UIA öğe listesi → model → tek komut → safety.check + dispatcher.preflight → çalıştır → sonucu gör; iş bitene kadar (en çok 8 tur/20 adım). Kullanıcı bir insanın bilgisayarda yapabildiği her şeyi sesle yaptırabilmeli.

YAPILACAKLAR: A) vision.py + pipeline.py gözlem döngüsü (hata olursa en çok 2 yeniden deneme, sonra "yapamadım, şunu gördüm"). B) native.py: tuş basılı tutma, pano, pencere taşı/boyutlandır/kapat, çoklu monitör ve DPI. C) UIA ile Not Defteri/Dosya Gezgini/Ayarlar hızlı yolları. D) router.py'a daha çok Türkçe eş anlamlı ve çok adımlı cümle. E) Başarısız adımda kısa Türkçe hata raporu.

KURALLAR: docs/notes/DEVIR.md'deki 8 değişmez kural bozulmaz. Windows'ta doğrulayamadığını "çalışıyor" diye yazma; "test edilmedi" yaz ve DEVIR.md'ye ekle. Uydurma model adı/API ayrıntısı yok; resmi dokümandan doğrula. Her adımdan sonra pytest sonucunu bildir.

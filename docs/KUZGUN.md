# Kuzgun’dan Kuş Bakışı’nı çağırma

Kuzgun konuşmayı zaten metne dönüştürüyorsa aynı süreçte bir `KusBakisi` örneği oluşturun. Bu arayüz kendi mikrofonunu açmaz. Bir örneğin tüm asenkron çağrılarını aynı olay döngüsünde yapın. Windows kurulumu için README’ye bakın.

```python
import asyncio
from kus_bakisi.api import KusBakisi


async def main():
    async with KusBakisi() as app:
        report = await app.handle_text("Google'a git")
        print(report.status, report.message)
        report = await app.handle_text("Sayfayı özetle", read_only=True)
        print(report.message)


if __name__ == "__main__":
    asyncio.run(main())
```

## Çağrı sözleşmesi

- `KusBakisi(settings=None, on_event=None)` ayarları varsayılan olarak ortamdan yükler. `on_event(state, text)` eşzamanlı ve kısa sürmeli. Durumlar `working`, `confirm` ve `idle` olabilir. Pencere ve ekran metinlerini günlük dosyasına yazmayın.
- `await app.start()` Chrome bağlantısını dener ve arka plandaki pencere izleyicisini başlatır. İlk bağlantı kurulamazsa web komutunda tekrar denenir. Ardışık çağrılar ikinci izleyici başlatmaz.
- `await app.handle_text(text, confirm=None, *, read_only=False)` kesinleşmiş tek bir cümle alır. `read_only=True` işlem yetkisini daraltır. Varsayılan değer, “özetle”, “oku” ve “bul” için otomatik korumayı kaldırmaz. Aynı anda ikinci işlem istenirse sıraya alınmadan `busy` döner.
- `app.stop()` eşzamanlıdır. Kuzgun’un ses iş parçacığından da çağrılabilir. İptal, gönderilmiş bir isteği geri almaz. Sonucu belirsiz işlemi yeniden göndermeden önce kullanıcı kontrol etmelidir.
- `await app.close()` bekleyen işi iptal eder, izleyiciyi ve Playwright bağlantısını bırakır. Mevcut sekmelere kapatma komutu göndermez. Yeniden kullanmak için `start()` çağırın. `async with` başlatma ve kapatmayı üstlenir.

## Sesli onay

İkinci bir ses akışı başlatmayın. Kuzgun’un kesinleşen metin olaylarında aşağıdaki örneği aynı olay döngüsünde kullanın. Ses alımını durdurmadan görevleri yürütün. “Dur” ve bekleyen onay cevaplarını uyandırma sözcüğü gerektirmeden bu işleve iletin. `on_event` ile onay gerekçesini gösterin veya seslendirin.

```python
from kus_bakisi.confirm import VoiceConfirm
from kus_bakisi.router import is_stop_word

voice = VoiceConfirm(timeout=15)
pending = set()


async def run_command(app, text):
    report = await app.handle_text(text, confirm=voice)
    print(report.status, report.message)


def on_final_text(app, text):
    if is_stop_word(text):
        app.stop()
        voice.feed(text)
    elif not voice.feed(text):
        task = asyncio.create_task(run_command(app, text))
        pending.add(task)
        task.add_done_callback(pending.discard)
```

`confirm(reason: str)` asenkron olarak yalnızca açık kullanıcı onayında `True` döndürmeli. Geri çağrı yoksa veya 15 saniyede cevap gelmezse işlem yapılmaz. Hedef değişirse eski onay geçersizdir.

## Sonuç

`RunReport.status` uygulama kararları için kullanılır. `message` Türkçe kullanıcı mesajıdır. `source` alanı `router`, `planner` veya `none` döner. `stopped` iptal bilgisidir. `steps` içindeki `(Command, StepResult)` çiftleri yerel inceleme içindir ve özel metin içerebilir. Bunları eğitim sağlayıcısına veya kayda aktarmayın.

| Durum | Anlamı |
| --- | --- |
| `ok` | Yürütücü veya model tamamlandığını bildirdi. Dış hizmetin kesin sonucunu garanti etmez. |
| `failed` | Adım başarısız, sınır aşıldı veya sonuç belirsiz. |
| `denied` | Güvenlik denetimi ya da salt okuma kuralı engelledi. |
| `declined` | Onay verilmedi veya süre doldu. |
| `stopped` | Kullanıcı veya acil durdurma işlemi kesti. |
| `busy` | Önceki komut hâlâ sürüyor. |
| `noop` | Ses gürültüsü veya anlamlandırılamayan kısa girdi. |

Gerçek Kuzgun, Windows, mikrofon ve Chrome ile test edilmedi.

# Kuş Bakışı

Windows için sesle eller serbest bilgisayar kontrolü. Tasarım ve plan: `docs/superpowers/plans/`.

## Kurulum (Windows)
```
pip install -e .[dev,windows,audio]
playwright install chromium   # yalnızca ayrı profil yolu için gerekmez; Chrome kendi kopyası kullanılır
copy .env.example .env        # anahtarları doldur
python -m kus_bakisi
```

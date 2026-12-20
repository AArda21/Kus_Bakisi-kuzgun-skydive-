# Kuş Bakışı Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Windows'ta, konuşmayla Chrome'u ve masaüstünü eller serbest kontrol eden "Kuş Bakışı" uygulamasının ilk sürümü (basit komutlar modelsiz, karmaşık işler ücretsiz modelle satır satır).

**Architecture:** Komut-öncelikli hat: ses → yerel Türkçe STT → `router` (modelsiz, eş anlamlılı, çok adımlı) → tanınmazsa `planner` (ücretsiz LLM zinciri, adımları satır satır yazar) → `safety` kapısı → `executor` (Chrome CDP + Windows). Ekran durumu (sekmeler, pencereler) yerelde güncel tutulur. Her şey `Pipeline.handle_text()` etrafında döner; Kuzgun AI aynı metodu çağırarak entegre olur.

**Tech Stack:** Python 3.11+, asyncio, httpx (SSE akışı), playwright (CDP bağlantısı), pywinauto + pyautogui (Windows), sherpa-onnx + sounddevice (STT), keyboard (bas-konuş), tkinter (şerit), pytest + pytest-asyncio.

**Spec:** Kuş Bakışı: tasarım (https://claude.ai/artifact/WMGq9hKyzXGJPftrDifv98)

## Global Constraints

- Uygulama adı "Kuş Bakışı", depo/klasör adı `kus-bakisi`, paket adı `kus_bakisi`.
- Python 3.11+, Windows 10/11 hedef; test ve geliştirme Linux'ta sahte (fake) nesnelerle çalışır, Windows'a özel importlar fonksiyon içinde yapılır.
- Yalnızca ücretsiz hizmetler: Groq → Cerebras/NVIDIA NIM → Gemini Flash-Lite → yerel Ollama sırası; 429'da bir sonrakine geç.
- Ücretsiz Gemini'ye hassas veri ve ekran görüntüsü asla gitmez (`trains_on_data=True` işaretli sağlayıcıya görüntü gönderilmez).
- API anahtarları yalnızca ortam değişkeni / `.env`; koda ve depoya yazılmaz.
- Parola, kart ve kimlik numarası hiçbir alana yazılmaz; `type` parola alanında reddedilir.
- Ödeme, gönderme, silme, ayar değiştirme, dosya indirme: sesli onay (evet/hayır) olmadan çalışmaz.
- "Dur" komutu çalışan adımları her an durdurur.
- STT yerel (sherpa-onnx akışlı Türkçe Zipformer); ses buluta gitmez. Model seçimi Task 9'daki ölçümle yapılır: aday sırası `seda-v0.2` (66M) → `seda-v0.2-tiny` (4.5M, yavaş CPU için) → `oayk/zipformer-asr-turkish-v1` (20M). Whisper/Bitig gibi büyük modeller akışlı değil ve GPU ister, canlı hatta kullanılmaz.
- Chrome: 144+ ise resmi auto-connect (`DevToolsActivePort`), değilse ayrı profil (`--user-data-dir=%LOCALAPPDATA%\KusBakisi\profile`, port 9222). Günlük profil varsayılan.
- Karmaşık-işler katmanı (ChatGPT/Claude abonelik yolu), kayıtlı iş akışları, görüntü tabanlı canlı izleme bu planın dışında (aşama 2).

## Review Focus

1. Gürültü / boş / yarım transkript ("", "hmm", "ııı"): hiçbir adım çalışmamalı, hata vermemeli.
2. Türkçe büyük-küçük harf: "GOOGLE'A GİT", "Aç", "İlk SONUCU aç" aynı sonucu vermeli (İ/ı sorunu).
3. Tüm sağlayıcılar 429/zaman aşımı verirse: şeritte açık mesaj, çökme yok, modelsiz komutlar çalışmaya devam eder.
4. Modelin çöp/bilinmeyen satır üretmesi ("Tabii! İşte adımlar:", bilinmeyen fiil): atlanır, çalıştırılmaz; riskli tıklama onaya düşer.
5. Chrome kapanır/bağlantı kopar ya da "Dur" konuşma ortasında gelir: bir kez yeniden bağlanır, olmazsa net mesaj; kalan adımlar çalışmaz.

---

## Çalıştırma yöntemi (dengeli: native = 1x, en çok ~1.2x)

Kullanıcı kararı: tam subagent-driven pahalı; hedef maliyet native'in en çok 1.2 katı.

- Tüm görevleri tek oturumda ben yazarım (native). Görev başına uygulayıcı subagent **yok**.
- Bağımsız inceleme yalnızca hata maliyeti yüksek 3 noktada, taze bir subagent ile: (1) Task 3 sonrası güvenlik kapısı, (2) Task 8 sonrası hat (Dur/onay/yeniden planlama), (3) Task 11 sonrası tüm dal. Başka inceleme yok.
- Her incelemeye yalnızca ilgili görevin Interfaces bölümü, Review Focus satırları ve `git diff` verilir (tüm sohbet/plan değil), ucuz modelle (sonnet), tek tur; bulgular sadece düzeltilir, ikinci inceleme turu yok.
- Bütçe kuralı: inceleme sayısı 3'ü geçmez; bir inceleme ilgili görevlerin yazım maliyetinin yarısını aşacak kadar büyüyorsa (çok büyük diff) diff bölünmez, o inceleme atlanır ve kullanıcıya söylenir.
- Gerçek maliyeti ölçemem; 1.2x bu kurallarla hedeflenen bir tavan, garanti değil.

## Dosya Yapısı

```
kus-bakisi/
  pyproject.toml, README.md, .env.example
  src/kus_bakisi/
    __init__.py
    config.py        # Settings (ortam değişkenleri)
    commands.py      # Command, parse_line, format_command, komut dili
    textnorm.py      # tr_lower, normalize
    router.py        # modelsiz çok adımlı eşleştirme
    safety.py        # Decision, check
    providers.py     # LLM sağlayıcıları + zincir
    planner.py       # Planner, PlanCache
    state.py         # ScreenState, StateWatcher
    executors/
      __init__.py    # Dispatcher
      chrome.py      # ChromeExecutor
      windows.py     # WindowsExecutor
    pipeline.py      # Pipeline, RunReport
    audio.py         # Transcriber, WakeGate, PushToTalk
    strip.py         # StatusStrip (tkinter)
    vision.py        # VisionFallback (varsayılan kapalı)
    api.py           # KusBakisi (Kuzgun entegrasyonu)
    __main__.py      # python -m kus_bakisi
  tests/             # her modül için test_*.py
```

## Komut dili (tüm görevler bunu kullanır)

Satır başına bir komut: `<fiil> <argüman>`. Geçerli fiiller ve anlamları:

| Fiil | Argüman | Anlam |
|---|---|---|
| `open` | URL | Adresi aç (yeni sekme) |
| `search` | metin | Google'da ara |
| `click` | görünen metin | Sayfada metne tıkla |
| `click_nth` | sayı | Arama sonucu n. bağlantıya tıkla |
| `type` | metin | Odaktaki alana yaz |
| `key` | kısayol (`ctrl+t`) | Tuş kombinasyonu |
| `launch` | uygulama adı | Windows uygulaması aç |
| `switch_tab` | metin | Başlığında/URL'sinde metin geçen sekmeye geç |
| `close_tab` | - | Aktif sekmeyi kapat |
| `scroll` | `up` / `down` | Kaydır |
| `wait` | saniye (en çok 5) | Bekle |
| `done` | - | Bitti |

---

### Task 1: İskelet, ayarlar ve komut dili

**Files:**
- Create: `pyproject.toml`, `README.md`, `.env.example`, `src/kus_bakisi/__init__.py`, `src/kus_bakisi/config.py`, `src/kus_bakisi/commands.py`
- Test: `tests/test_commands.py`, `tests/test_config.py`

**Interfaces:**
- Produces: `Command(verb: str, arg: str = "")` (frozen dataclass); `VERBS: frozenset[str]`; `parse_line(line: str) -> Command | None`; `format_command(c: Command) -> str`; `Settings` (dataclass) ve `load_settings(env: Mapping[str, str] | None = None) -> Settings` — alanlar: `groq_key, cerebras_key, nvidia_key, gemini_key: str | None`, `wake_words: tuple[str, ...]` (varsayılan `("kuş bakışı", "kuşbakışı")`), `push_to_talk_key: str = "f9"`, `chrome_port: int = 9222`, `ollama_model: str | None`.

- [ ] **Step 1: Write the failing tests** — `tests/test_commands.py`:
  - `test_parse_open`: `parse_line("open https://google.com") == Command("open", "https://google.com")`
  - `test_parse_no_arg`: `parse_line("close_tab") == Command("close_tab", "")`
  - `test_parse_garbage_returns_none`: `parse_line("Tabii! İşte adımlar:")`, `parse_line("fly_away now")`, `parse_line("")`, `parse_line("```")` hepsi `None`
  - `test_parse_strips_bullets_and_backticks`: `parse_line("- `search kedi videoları`") == Command("search", "kedi videoları")`
  - `test_wait_capped`: `parse_line("wait 99") == Command("wait", "5")`; `parse_line("wait abc") is None`
  - `test_roundtrip`: `parse_line(format_command(c)) == c` her fiil için.
  `tests/test_config.py`: `load_settings({"GROQ_API_KEY": "x"}).groq_key == "x"`; eksik anahtar `None`; `wake_words` varsayılanı.
- [ ] **Step 2: Run** `pytest tests/test_commands.py tests/test_config.py -v` → FAIL (modül yok).
- [ ] **Step 3: Implement** `pyproject.toml` (src düzeni, bağımlılıklar yukarıdaki yığın, `[project.optional-dependencies] dev = ["pytest", "pytest-asyncio"]`, `asyncio_mode = "auto"`), `commands.py`, `config.py`. `parse_line` baştaki `-`, `*`, backtick ve boşlukları atar, fiil `VERBS` içinde değilse `None` döner, `wait` argümanını 0–5 aralığına sıkıştırır.
- [ ] **Step 4: Run** aynı komut → PASS.
- [ ] **Step 5: Commit** `git init` (ilk seferde) ardından `git add -A && git commit -m "iskelet, ayarlar, komut dili"`.

### Task 2: Türkçe normalizasyon ve modelsiz yönlendirici

**Files:**
- Create: `src/kus_bakisi/textnorm.py`, `src/kus_bakisi/router.py`
- Test: `tests/test_textnorm.py`, `tests/test_router.py`

**Interfaces:**
- Consumes: `Command` (Task 1).
- Produces: `tr_lower(s: str) -> str` (önce `İ→i`, `I→ı`, sonra lower); `normalize(s: str) -> str` (küçük harf, tırnaklı ekleri atar: `google'a`→`google`, noktalama temizler, boşluk sadeleştirir); `route(text: str) -> list[Command] | None` — cümledeki **her** parça anlaşılırsa komut listesi, bir parça bile anlaşılmazsa `None` (cümle planlayıcıya gider); `is_stop_word(text: str) -> bool` ("dur", "dur dur", "iptal", "bırak").

- [ ] **Step 1: Write the failing tests** — `test_textnorm.py`: `tr_lower("GİT") == "git"`, `tr_lower("IŞIK") == "ışık"`, `normalize("Google'a git!") == "google git"`. `test_router.py`:
  - `route("Google'a git") == [Command("open", "https://www.google.com")]`; "Google'a gir", "google aç", "GOOGLE'A GİT" aynı sonuç (Review Focus 2).
  - `route("Google'a git, kedi videoları ara, ilk sonucu aç") == [open google, Command("search","kedi videoları"), Command("click_nth","1")]`
  - `route("youtube'a git sonra müzik ara")`: arama YouTube sonuç adresine gider (`open https://www.youtube.com/results?search_query=müzik`), çünkü son açılan site youtube.
  - `route("sekmeyi kapat") == [Command("close_tab")]`, `route("aşağı kaydır") == [Command("scroll","down")]`, `route("hesap makinesini aç") == [Command("launch","calc")]`
  - `route("")`, `route("hmm")`, `route("ııı")` → `None` (Review Focus 1); bilinmeyen site `route("blabla.xyz'ye git")` → `None`; `is_stop_word("DUR!") is True`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Sabit tablolar `SITES: dict[str, str]` (google, youtube, github, gmail, chatgpt, claude, twitter/x, instagram, whatsapp web, wikipedia…), `OPEN_VERBS = {"git","gir","aç","ac","gidelim","girelim"}`, `APPS: dict[str,str]` (hesap makinesi→calc, not defteri→notepad, dosya gezgini→explorer, chrome→chrome). Cümleyi `,`, `;`, ` sonra `, ` ardından `, ` ve sonra ` ile böl; her parça için kural sırası: durdurma → "ilk/ikinci/üçüncü sonucu aç" → "<site> {OPEN_VERBS}" → "<metin> ara" → kapat/kaydır → uygulama. Aranacak metin 1+ kelime olmalı.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `git commit -am "Türkçe normalizasyon ve yönlendirici"` (yeni dosyalar için önce `git add`).

### Task 3: Güvenlik kapısı

**Files:**
- Create: `src/kus_bakisi/safety.py`
- Test: `tests/test_safety.py`

**Interfaces:**
- Consumes: `Command`.
- Produces: `Decision(action: Literal["allow","confirm","deny"], reason: str = "")`; `check(cmd: Command) -> Decision`.

- [ ] **Step 1: Write the failing tests** (`test_safety.py`):
  - `check(Command("open","https://google.com")).action == "allow"`
  - `click` metni "Satın al", "Ödeme yap", "Gönder", "Sil", "Hesabı sil", "Ayarlar", "İndir" içerdiğinde `"confirm"` (büyük/küçük harf ve Türkçe İ fark etmez).
  - `open` URL'si `.exe`, `.msi`, `.zip` ile bitiyorsa `"confirm"` (indirme); `chrome://settings` → `"confirm"`.
  - `key` `ctrl+shift+delete`, `alt+f4` → `"confirm"`; `key ctrl+t` → `"allow"`.
  - `type` argümanı kart numarası biçiminde (13–19 haneli) ya da "parola/şifre" ile başlıyorsa `"deny"` (Review Focus 4).
  - `launch` `cmd`, `powershell`, `regedit` → `"deny"`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `check` kural tabloları (Türkçe anahtar kelime kümeleri `textnorm.normalize` ile karşılaştırılır).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "güvenlik kapısı"`.

### Task 4: LLM sağlayıcı zinciri ve planlayıcı

**Files:**
- Create: `src/kus_bakisi/providers.py`, `src/kus_bakisi/planner.py`, `src/kus_bakisi/state.py` (yalnızca `ScreenState`/`TabInfo` veri sınıfları; izleyici Task 7'de)
- Test: `tests/test_providers.py`, `tests/test_planner.py`

**Interfaces:**
- Consumes: `Command`, `parse_line`, `Settings`, `normalize`.
- Produces:
  - `TabInfo(title: str, url: str, active: bool)`, `ScreenState(tabs: list[TabInfo], windows: list[str])` ve `ScreenState.summary() -> str` (kısa metin, en çok 15 sekme).
  - `class Provider(Protocol)`: `name: str`, `trains_on_data: bool`, `def stream(self, system: str, user: str) -> AsyncIterator[str]`.
  - `OpenAICompatProvider(name, base_url, api_key, model, trains_on_data=False)`; SSE akışı, 429 → `RateLimited`, zaman aşımı 8 sn → `ProviderError`.
  - `ProviderChain(providers: list[Provider])`; `stream(...)` ilk parça gelmeden hata/429 olursa sıradakine geçer; hepsi başarısızsa `AllProvidersFailed`. `build_chain(settings: Settings) -> ProviderChain` (anahtarı olanlar, Groq → Cerebras → NIM → Gemini Flash-Lite [`trains_on_data=True`] → Ollama).
  - `Planner(chain, cache: PlanCache)`; `async def plan(text: str, state: ScreenState, failure: str | None = None) -> AsyncIterator[Command]` — akıştaki her tam satırı bulunca hemen `Command` verir; çöp satırlar atlanır.
  - `PlanCache(path: Path, max_items: int = 100)`: `get(key: str) -> list[Command] | None`, `put(key, cmds)`; anahtar = `normalize(text)` + aktif sekme alan adı; JSON dosyasında saklanır.

- [ ] **Step 1: Write the failing tests:**
  - `test_chain_falls_over_on_429`: ilk sahte sağlayıcı `RateLimited` fırlatır, ikinci "open https://a.com\n" akıtır → sonuç ikincisinden gelir.
  - `test_chain_all_fail`: hepsi hata → `AllProvidersFailed` (Review Focus 3).
  - `test_no_switch_after_first_chunk`: ilk parçadan sonra hata → hata dışarı çıkar (yarım plan karışmaz).
  - `test_planner_streams_commands_as_lines_complete`: sahte akış parçaları `["open https://you", "tube.com\nsea", "rch müzik\n"]` → iki `Command` sırayla gelir; ilki, ikinci parça bitmeden verilmiş olmalı.
  - `test_planner_skips_garbage`: akış "Tabii! İşte adımlar:\nfly x\nopen https://a.com\n" → yalnızca `open` komutu (Review Focus 4).
  - `test_cache_hit_skips_provider`: aynı cümle ikinci kez sağlayıcıyı çağırmaz.
  - `test_cache_not_written_on_failure`.
  - `test_build_chain_skips_missing_keys`.
- [ ] **Step 2: Run** `pytest tests/test_providers.py tests/test_planner.py -v` → FAIL.
- [ ] **Step 3: Implement.** Sistem istemi (`planner.SYSTEM_PROMPT`): yukarıdaki komut dili tablosunu, "yalnızca komut satırları yaz, açıklama yazma, bitince `done`" kuralını ve Türkçe örnekleri içerir. Kullanıcı mesajı = cümle + `state.summary()` + (varsa) `failure`. Taban adresler: Groq `https://api.groq.com/openai/v1`, Cerebras `https://api.cerebras.ai/v1`, NIM `https://integrate.api.nvidia.com/v1`, Gemini `https://generativelanguage.googleapis.com/v1beta/openai`, Ollama `http://localhost:11434/v1`; model adları `config.py` içinde sabit, ortam değişkeniyle değiştirilebilir (modeller sık değişir, README'de belirt).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "sağlayıcı zinciri ve planlayıcı"`.

### Task 5: Chrome yürütücüsü

**Files:**
- Create: `src/kus_bakisi/executors/__init__.py` (yalnızca `StepResult`, `Executor` protokolü), `src/kus_bakisi/executors/chrome.py`
- Test: `tests/test_chrome_executor.py`

**Interfaces:**
- Consumes: `Command`, `Settings`.
- Produces: `StepResult(ok: bool, detail: str = "")`; `ChromeExecutor(settings, page_factory=None)`:
  - `async def connect() -> None` — sırayla: (1) `chrome_version() >= 144` ve `%LOCALAPPDATA%\Google\Chrome\User Data\DevToolsActivePort` okunabiliyorsa o `ws://` adresine `playwright.chromium.connect_over_cdp`; (2) olmazsa `http://127.0.0.1:{port}` dene; (3) olmazsa Chrome'u `--remote-debugging-port` + ayrı `--user-data-dir` ile başlat ve bağlan. Kullanılan yol `self.mode: Literal["auto","port","separate"]`.
  - `async def run(cmd: Command) -> StepResult` — `open, search, click, click_nth, type, switch_tab, close_tab, scroll` fiilleri.
  - `async def tabs() -> list[TabInfo]`.
  - Bağlantı koptuysa `run` bir kez `connect()` ile yeniden dener, sonra `StepResult(False, "Chrome'a bağlanılamadı")` (Review Focus 5).
  - `chrome_version() -> int | None` (Windows kayıt defteri `HKCU\Software\Google\Chrome\BLBeacon` `version`; Windows dışında `None`).

- [ ] **Step 1: Write the failing tests** (sahte `Page`/`Context` ile, tarayıcı gerekmez):
  - `search` → `page.goto("https://www.google.com/search?q=kedi%20videolar%C4%B1")`.
  - `click_nth 2` → arama sonucu seçici listesinde 2. öğeye `click`; öğe yoksa `StepResult(False, ...)`.
  - `click` metni bulunamazsa `ok=False`, `detail` metni içerir; birden çok eşleşmede görünür olan ilk seçilir.
  - `type` parola alanındayken (`input[type=password]` odakta) `ok=False`, hiçbir şey yazılmaz.
  - `switch_tab "github"` URL/başlığı eşleşen sekmeyi öne getirir.
  - Bağlantı kopması: sahte sayfa `TargetClosedError` fırlatır → bir kez `connect()` çağrılır; yine olmazsa `ok=False`.
  - `chrome_version()` Linux'ta `None`; `connect()` `mode` seçimi: sürüm 144 + `DevToolsActivePort` var → `"auto"`; sürüm `None` → `"separate"`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** Playwright CDP (`connect_over_cdp`); aktif sayfa = son odaklanan sekme; her `run` 6 sn zaman aşımı. Playwright importu fonksiyon içinde.
- [ ] **Step 4: Run** → PASS (Linux, sahte nesnelerle).
- [ ] **Step 5: Manuel doğrulama (okul PC'si, Windows).** `python -m kus_bakisi.executors.chrome --demo` (modülün `__main__` bloğu: bağlan, `open https://www.google.com`, `search kedi`, `click_nth 1` çalıştırır). Beklenen: Chrome'da Google açılır, arama yapılır, ilk sonuç açılır; Chrome 144+ ise `chrome://inspect/#remote-debugging` açıkken tek seferlik "Allow" sorusu çıkar. Konsol `mode=` değerini yazar; sonucu geri bildir. Auto-connect çalışmazsa `mode="separate"` yolu kabul edilir ve bu not README'ye eklenir.
- [ ] **Step 6: Commit** `git add -A && git commit -m "Chrome yürütücüsü"`.

### Task 6: Windows yürütücüsü ve dağıtıcı

**Files:**
- Create: `src/kus_bakisi/executors/windows.py`; Modify: `src/kus_bakisi/executors/__init__.py`
- Test: `tests/test_dispatcher.py`, `tests/test_windows_executor.py`

**Interfaces:**
- Consumes: `Command`, `StepResult`, `ChromeExecutor`.
- Produces: `WindowsExecutor(launcher=None, keys=None)`: `async run(cmd) -> StepResult` — `launch` (izinli uygulama tablosu: `calc, notepad, explorer, chrome`; tabloda yoksa Başlat menüsü adıyla değil `ok=False`), `key` (`pyautogui.hotkey`, `"ctrl+t"` biçimi), `wait`; `async windows() -> list[str]` (açık pencere başlıkları, pywinauto/`ctypes` EnumWindows). `Dispatcher(chrome, windows)`: `run(cmd)` — `open/search/click/click_nth/type/switch_tab/close_tab/scroll` → Chrome; `launch/key/wait` → Windows; `done` → `StepResult(True)`.

- [ ] **Step 1: Write the failing tests:** sahte yürütücülerle dağıtıcı doğru yere yönlendirir; `launch calc` sahte launcher'a `"calc"` verir; `launch powershell` → `ok=False` (tabloda yok); `key ctrl+t` sahte `keys.hotkey("ctrl","t")`; `wait 2` gerçekten bekler (sahte saat).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (`pyautogui`, `pywinauto` importları fonksiyon içinde).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Manuel doğrulama (Windows):** `python -m kus_bakisi.executors.windows --demo` → hesap makinesi açılır, `ctrl+t` Chrome'da yeni sekme açar (Chrome öndeyken).
- [ ] **Step 6: Commit** `git add -A && git commit -m "Windows yürütücüsü ve dağıtıcı"`.

### Task 7: Ekran durumu izleyicisi

**Files:**
- Modify: `src/kus_bakisi/state.py`
- Test: `tests/test_state.py`

**Interfaces:**
- Consumes: `ChromeExecutor.tabs()`, `WindowsExecutor.windows()`, `ScreenState`.
- Produces: `StateWatcher(tabs_source, windows_source, interval: float = 1.0)`: `async start()`, `async stop()`, `snapshot() -> ScreenState` (son bilinen durum, anında döner, ağ/IO beklemez); kaynak hata verirse önceki durum korunur.

- [ ] **Step 1: Write the failing tests:** sahte kaynaklar değişince `snapshot()` bir `interval` içinde güncellenir; kaynak istisna atınca `snapshot()` eski değeri döner ve döngü ölmez; `stop()` sonrası kaynak çağrılmaz; `snapshot()` kaynak yavaşken bile anında döner.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** arka plan `asyncio.Task` döngüsü.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "ekran durumu izleyicisi"`.

### Task 8: Hat (Pipeline) ve Kuzgun API'si

**Files:**
- Create: `src/kus_bakisi/pipeline.py`, `src/kus_bakisi/api.py`
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `route, is_stop_word, check, Planner, Dispatcher, StateWatcher, StepResult`.
- Produces:
  - `RunReport(steps: list[tuple[Command, StepResult]], source: Literal["router","planner","none"], stopped: bool, message: str)`.
  - `Pipeline(router=route, planner, dispatcher, watcher, on_event: Callable[[str, str], None])` — `async handle_text(text: str, confirm: Callable[[str], Awaitable[bool]]) -> RunReport`; `stop()` (bayrağı kurar, her adımdan önce ve `wait` sırasında kontrol edilir).
  - `api.KusBakisi(settings=None)`: `async start()`, `async handle_text(text, confirm=None) -> RunReport`, `stop()`, `async close()` — Kuzgun AI'nin çağıracağı tek yüzey.
- Akış: boş/gürültü → `source="none"`, adım yok; `is_stop_word` → `stop()`; `route` dolu → komutlar sırayla; `None` → `planner.plan` akışı, **her komut geldiği an** çalışır; her komut `check` kapısından geçer (`confirm` → `await confirm(reason)`, `deny` → atla ve mesajla bildir); adım başarısızsa ve kaynak planlayıcıysa **bir** kez `failure` ile yeniden planla; `AllProvidersFailed` → `message="Model şu an yok, yalnızca basit komutlar çalışır"`.

- [ ] **Step 1: Write the failing tests** (sahte planlayıcı/dağıtıcı/izleyici):
  - basit cümle modeli hiç çağırmaz (`planner.calls == 0`).
  - karmaşık cümlede ilk komut, planlayıcı akışı bitmeden çalışır (sıra kaydı).
  - `confirm` riskli `click "Satın al"` için çağrılır; `False` dönerse adım çalışmaz.
  - `deny` karar: adım atlanır, rapor mesajında nedeni var.
  - "Dur": çalışan 3 adımlı plan 1. adımdan sonra `stop()` ile kalanları çalıştırmaz, `stopped=True` (Review Focus 5).
  - boş / "hmm" → hiçbir şey çalışmaz, istisna yok (Review Focus 1).
  - `AllProvidersFailed` → çökme yok, mesaj var; sonraki basit komut yine çalışır (Review Focus 3).
  - başarısız adım → tek yeniden planlama, ikinci başarısızlıkta durur.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** `api.KusBakisi` gerçek bileşenleri `load_settings` + `build_chain` ile kurar.
- [ ] **Step 4: Run** `pytest -v` (tüm testler) → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "hat ve Kuzgun API'si"`.

### Task 9: Ses girişi (STT, uyandırma sözü, bas-konuş)

**Files:**
- Create: `src/kus_bakisi/audio.py`
- Test: `tests/test_audio.py`

**Interfaces:**
- Produces: `strip_wake_word(text: str, words: tuple[str, ...]) -> str | None` (cümle uyandırma sözüyle başlıyorsa kalanı, yoksa `None`; `tr_lower` ile); `Transcriber(model_dir: Path)`: `async stream(audio: AsyncIterator[bytes]) -> AsyncIterator[tuple[str, bool]]` (metin, son_mu); `PushToTalk(key: str)`: `async held() -> AsyncIterator[bool]`; `async listen(settings, on_text: Callable[[str], Awaitable[None]])` — F9 basılı tutulduğunda **veya** uyandırma sözü duyulduğunda son metni `on_text`'e verir.

- [ ] **Step 1: Write the failing tests** (yalnızca saf mantık; mikrofon/model yok): `strip_wake_word("Kuş Bakışı Google'a git", words) == "Google'a git"`; "KUŞ BAKIŞI" büyük harf aynı; `strip_wake_word("bugün hava güzel", words) is None`; yalnızca uyandırma sözü → `""`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `sherpa_onnx.OnlineRecognizer.from_transducer` (model klasörü `config`'te `STT_MODEL_DIR`, aday adı `STT_MODEL`), `sounddevice` 16 kHz mono; kısmi metin gelince şeride yazdırılır, `is_final` gelince hatta verilir. Kod/ayar notları: seda-v0.2 için kart değerleri `modified_beam_search`, `lm_scale=0.6`, `lodr_scale=-0.5`, parça 0.64 s ile başla (0.32 s daha hızlı tepki, biraz daha çok hata; 1.28 s en doğru ama geç); dosyalar `encoder.int8.onnx, decoder.onnx, joiner.int8.onnx, tokens.txt, lm/rnnlm.int8.onnx, lm/2gram.fst`. Komut gibi kısa (<1 sn) konuşmada son kelimeler kaybolabilir (aday kartlarından birinde bildirildi): konuşma bitince 0.66 sn sessizlik dolgusu (`tail padding`) gönder. Çıktı küçük harfli, noktalamasız Türkçe olduğundan `router` ile uyumludur. `README.md`'ye model indirme adımı ve model adlarını okulda doğrulama notu eklenir (Hugging Face repo adları/sürümleri değişmiş olabilir; seda-v0.2'nin tam repo adı burada doğrulanmadı).
- [ ] **Step 3b: Ölçüm betiği** `python -m kus_bakisi.audio --bench`: kullanıcı 12 örnek komutu (ör. "Google'a git", "kedi videoları ara", "ilk sonucu aç", "sekmeyi kapat", "dur") mikrofona okur; betik her aday model için kelime hata oranını ve "konuşma bitti → son metin" gecikmesini (ms) yazdırır. En düşük hatalı ve gecikmesi ≤ 300 ms olan model `.env`'e `STT_MODEL` olarak yazılır. Gerekçe: aday kartlarındaki doğruluk değerleri yazarların kendi ölçümü, okunmuş/yayın sesiyle ve farklı normalleştiricilerle yapılmış, birbirleriyle ve senin mikrofonunla karşılaştırılamaz.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Manuel doğrulama (Windows):** `python -m kus_bakisi.audio --demo` — F9'a basılı tutup "Google'a git" de; konsolda önce kısmi, sonra son metin görünür. Uyandırma sözü "kuş bakışı" tanınmıyorsa (Türkçe özel sözcük, kaynaklarda doğrulanmadı) bas-konuş birincil yol kalır; sonucu bildir.
- [ ] **Step 6: Commit** `git add -A && git commit -m "ses girişi"`.

### Task 10: Durum şeridi, giriş noktası ve ilk uçtan uca çalıştırma

**Files:**
- Create: `src/kus_bakisi/strip.py`, `src/kus_bakisi/__main__.py`; Modify: `README.md`
- Test: `tests/test_strip.py`

**Interfaces:**
- Consumes: `KusBakisi`, `listen`, `StatusStrip`.
- Produces: `StatusStrip()`: `set(state: Literal["idle","listening","working","confirm","error"], text: str = "")` (iş parçacığı güvenli, kuyruk ile tkinter ana döngüsüne iletilir); `format_strip(state, text) -> str` saf fonksiyon (ör. `"🎙 dinliyor: google'a g…"`). Küçük, her zaman üstte, tıklanamaz pencere. `__main__`: ayarları yükler, `KusBakisi.start()`, `listen(...)` → `handle_text`; onay istenince şeritte soru + sesli "evet/hayır" (`confirm` bunu bekler, 8 sn sonra `False`).

- [ ] **Step 1: Write the failing tests:** `format_strip("working", "Google açılıyor")` beklenen metni verir; bilinmeyen durum `ValueError`; çok uzun metin 80 karaktere kısaltılır.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** şerit ve `__main__`; README'ye kurulum (`pip install -e .[dev]`), `.env` anahtarları (Groq, Gemini; ücretsiz), Chrome 144+ için `chrome://inspect/#remote-debugging` adımı, bilinen sınırlar.
- [ ] **Step 4: Run** `pytest -v` → tümü PASS.
- [ ] **Step 5: Manuel uçtan uca (Windows, okul PC'si):** `python -m kus_bakisi`; F9 basılı tutarak sırayla: (a) "Google'a git" (b) "Google'a git, kedi videoları ara, ilk sonucu aç" (c) "Dur" (d) modelli bir cümle: "GitHub'a git ve ilk deponun adını bana göster". Beklenen: (a)(b) modelsiz, (a) için komut sonrası ~1–2 sn içinde sayfa açılır; (d) planlayıcıdan satır satır gelir. Her denemede ilk kelimeden sayfanın açılmasına kadar geçen süreyi yaz; hedef basit komutta ≤ 2 sn, ilk denemede 4–5 sn kabul.
- [ ] **Step 6: Commit** `git add -A && git commit -m "durum şeridi ve giriş noktası"`.

### Task 11: Görüntü yedeği (varsayılan kapalı)

**Files:**
- Create: `src/kus_bakisi/vision.py`; Modify: `src/kus_bakisi/pipeline.py`
- Test: `tests/test_vision.py`

**Interfaces:**
- Consumes: `ProviderChain`, `Provider.trains_on_data`.
- Produces: `VisionFallback(chain, enabled: bool = False)`: `async suggest(task: str, screenshot_png: bytes) -> list[Command]`; yalnızca `trains_on_data=False` sağlayıcılara gönderir; uygun sağlayıcı yoksa veya `enabled=False` ise `[]` döner ve görüntü hiçbir yere gönderilmez. Hat, bir adım iki denemede de başarısız olursa ve yedek açıksa çağırır.

- [ ] **Step 1: Write the failing tests:** `enabled=False` → sağlayıcı hiç çağrılmaz; yalnızca `trains_on_data=True` sağlayıcı varsa `[]`; uygun sağlayıcıda dönen satırlar `Command` olur; `.env`'de `KUS_VISION=1` olmadan hat bu yolu kullanmaz.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (ekran görüntüsü `pyautogui.screenshot()`, PNG baytları; içerik OpenAI uyumlu `image_url` data URI).
- [ ] **Step 4: Run** `pytest -v` → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "görüntü yedeği (kapalı)"`.

---

## Kendi İncelemem

- **Kapsam:** akış 6 adımı → Task 2/4/3/6/5; durum şeridi ve Dur → Task 10/8; model zinciri + 429 + önbellek → Task 4; ekran durumu → Task 7; STT/uyandırma/bas-konuş → Task 9; Chrome 144+/ayrı profil → Task 5; ekran görüntüsü yalnızca son çare → Task 11; Kuzgun entegrasyonu → `api.KusBakisi` (Task 8). Aşama 2 maddeleri bilerek dışarıda.
- **Tür tutarlılığı:** `Command`, `StepResult`, `ScreenState/TabInfo`, `Provider`, `Decision`, `RunReport` adları görevler arasında aynı.
- **Doğrulanmamış varsayımlar (okulda gerçek çalıştırmada netleşir):** Chrome 144+ auto-connect'in `DevToolsActivePort` ile bağlanması (Task 5 Step 5), "kuş bakışı" sözünün STT'de tanınması (Task 9 Step 5), seda-v0.1 model dosyası adı/sürümü, ücretsiz model adları ve günlük limitleri.

---

## Ek görevler (kullanıcı isteği, 2026-12-20): gelişmiş karmaşık işler

Karar: kullanıcı üç ekin birlikte yapılmasını istedi ("ikisi de" + fare/klavye + "çok gelişmiş"). Spotify uç noktaları 2026-12-20'de resmi dokümandan doğrulandı: `GET /me/playlists`, `GET /playlists/{id}/items` (alan `items.items[].item`; eskiden `track`), `POST /me/playlists`, `POST /playlists/{id}/items`; Şubat 2026'dan beri Geliştirici Modu → "Personal" katmanı, sahibi Premium olmalı, tek Client ID, en çok 5 kullanıcı.

### Task 12: Gözlem döngüsü (`read`)
**Files:** Modify `commands.py` (`read` fiili), `executors/__init__.py` (`StepResult.observation`, `StepResult.abort`), `executors/chrome.py` (`read`, `format_observation`), `planner.py` (history, `read` kuralı, `read` içeren plan önbelleğe alınmaz), `pipeline.py` (döngü: en çok 8 tur, 20 adım). Tests: `test_commands.py`, `test_chrome_executor.py`, `test_planner.py`, `test_pipeline.py`.
**Interfaces:** `Planner.plan(text, state, failure=None, history: list[tuple[Command,str]] | None = None)`; gözlem yalnızca `user` metnine girer, `safe_user`a girmez (eğitimde kullanan sağlayıcıya gitmez).

### Task 13: Spotify aracı (`spotify`)
**Files:** Create `spotify.py` (PKCE giriş, `SpotifyClient`, `merge_uris`, `SpotifyExecutor`); Modify `commands.py`, `safety.py` (`spotify merge` onay ister), `router.py` ("tüm playlistlerimden karma playlist" modelsiz), `executors/__init__.py` (Dispatcher), `config.py` (`SPOTIFY_CLIENT_ID`, `SPOTIFY_PORT`), `api.py`. Tests: `test_spotify.py`.
**Interfaces:** `SpotifyClient.playlists()`, `.playlist_track_uris(id) -> list[str] | None`, `.create_playlist(name, description) -> str`, `.add_items(id, uris)`, `.merge_playlists(name=None, shuffle=True) -> MergeResult`; `merge_uris(lists, shuffle, rng) -> list[str]` (tekrarsız, ilk görülen sıra, üst sınır 10000).

### Task 14: Fare ve klavye (`executors/native.py`)
**Files:** Create `executors/native.py` (`NativeExecutor`, `ElementInfo`, `move_duration`, `WindowsBackend`); Modify `commands.py` (`mouse_move, click_at, double_click, right_click, type_native, click_name, focus_window, list_controls`), `safety.py`, `router.py`, `executors/__init__.py` (`Dispatcher.preflight`), `pipeline.py` (preflight + abort), `vision.py` (`click_at` önerisi), `api.py`. Tests: `test_native.py`.
**Interfaces:** `Backend` protokolü: `move`, `click`, `write`, `screen_size`, `element_at`, `focused_element`, `find_control`, `focus_window`, `list_controls`; `Dispatcher.preflight(cmd) -> Decision` (parola alanı → deny, alan okunamadıysa → confirm, imlecin altındaki riskli öğe → confirm).
